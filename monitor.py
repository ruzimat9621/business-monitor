"""Read-only business monitor. Credentials and actual business config are private."""
import base64, csv, datetime as dt, hmac, html, io, json, os, re, sqlite3, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Tashkent")
DB = Path(os.getenv("BUSINESS_DB", "data/monitor.sqlite"))
CONFIG = Path(os.getenv("BUSINESS_CONFIG", "config.json"))
LOCK = threading.Lock()
ALERT_LOCK = threading.Lock()

def now():
    return dt.datetime.now(TZ).isoformat(timespec="seconds")

def config():
    return json.loads(CONFIG.read_text()) if CONFIG.exists() else {"projects": [], "interval_seconds": 900}

def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE IF NOT EXISTS checks (project TEXT, name TEXT, status TEXT, detail TEXT, checked TEXT, PRIMARY KEY(project,name))")
    conn.execute("CREATE TABLE IF NOT EXISTS metrics (project TEXT, channel TEXT, day TEXT, metric TEXT, value REAL, currency TEXT NOT NULL DEFAULT '', PRIMARY KEY(project,channel,day,metric,currency))")
    conn.execute("CREATE TABLE IF NOT EXISTS alert_outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, name TEXT NOT NULL, message TEXT NOT NULL)")
    return conn

def request(url, data=None, headers=None):
    u = urlparse(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password:
        raise ValueError("HTTPS URL required")
    with urlopen(Request(url, data=data, headers=headers or {}, method="POST" if data is not None else "GET"), timeout=15) as r:
        return r.status, r.read(2_000_000)

def telegram(message):
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return False
    try:
        _, body = request("https://api.telegram.org/bot"+token+"/sendMessage", urlencode({"chat_id":chat,"text":message}).encode())
        return json.loads(body).get("ok") is True
    except Exception:
        return False

def telegram_configured():
    return bool(os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID"))

def flush_alerts(project, name):
    """Keep pending transitions until Telegram confirms delivery, in order."""
    if not telegram_configured():
        return
    with ALERT_LOCK:
        while True:
            with db() as conn:
                pending = conn.execute("SELECT id,message FROM alert_outbox WHERE project=? AND name=? ORDER BY id LIMIT 1", (project,name)).fetchone()
            if pending is None or not telegram(pending["message"]):
                return
            with db() as conn:
                conn.execute("DELETE FROM alert_outbox WHERE id=?", (pending["id"],))

def record(project, name, status, detail, notify=True):
    with db() as conn:
        old = conn.execute("SELECT status FROM checks WHERE project=? AND name=?", (project,name)).fetchone()
        checked = now()
        conn.execute("INSERT OR REPLACE INTO checks VALUES (?,?,?,?,?)", (project,name,status,detail,checked))
        if notify and telegram_configured() and ((status=="error" and (not old or old["status"]!="error")) or (status=="ok" and old and old["status"]=="error")):
            message = ("⚠️ Muammo" if status=="error" else "✅ Tiklandi")+f": {project} / {name}\n{detail}\n{checked}"
            conn.execute("INSERT INTO alert_outbox(project,name,message) VALUES (?,?,?)", (project,name,message))
    flush_alerts(project,name)

def metric(project, channel, day, key, value, currency=""):
    with db() as conn:
        conn.execute("INSERT OR REPLACE INTO metrics VALUES (?,?,?,?,?,?)", (project,channel,day,key,float(value),currency))

def graph(path, params):
    token=os.getenv("META_ACCESS_TOKEN")
    if not token: raise ValueError("Meta token missing")
    version=os.getenv("META_API_VERSION","v27.0")
    if not re.fullmatch(r"v\d+\.\d+",version) or not re.fullmatch(r"(?:act_)?\d+(?:/insights|/media)?",path): raise ValueError("Invalid Graph configuration")
    _, body=request(f"https://graph.facebook.com/{version}/{path}?"+urlencode(params),headers={"Authorization":"Bearer "+token})
    result=json.loads(body)
    if "error" in result: raise ValueError("Meta API error")
    return result

def check_once():
    if not LOCK.acquire(blocking=False): return
    try:
        day=dt.datetime.now(TZ).date().isoformat()
        for p in config().get("projects",[]):
            name=p["name"]
            for c in p.get("checks",[]):
                try:
                    start=time.monotonic()
                    code, body=request(c["url"])
                    if code!=200 or (c.get("contains") and c["contains"].encode() not in body): raise ValueError()
                    record(name,c["name"],"ok",f"HTTP {code} · {round((time.monotonic()-start)*1000)} ms")
                except Exception as e:
                    record(name,c["name"],"error",f"Tekshiruv muvaffaqiyatsiz ({type(e).__name__})")
            if p.get("instagram_id"):
                try:
                    d=graph(p["instagram_id"],{"fields":"followers_count,media_count"})
                    for key in ("followers_count","media_count"): metric(name,"Instagram",day,key,d[key])
                    record(name,"Instagram API","ok","Obunachi va postlar yangilandi")
                    media=graph(p["instagram_id"]+"/media",{"fields":"timestamp,media_product_type","limit":100})
                    items=media.get("data",[])
                    if len(items)<100 or (items and dt.datetime.fromisoformat(items[-1]["timestamp"]).astimezone(TZ).date().isoformat()<day):
                        reels=sum(1 for m in items if m.get("media_product_type")=="REELS" and dt.datetime.fromisoformat(m["timestamp"]).astimezone(TZ).date().isoformat()==day)
                        metric(name,"Instagram",day,"reels_today",reels)
                        target=p.get("daily_reels_target")
                        if target is not None and dt.datetime.now(TZ).hour>=int(p.get("reels_deadline_hour",21)):
                            record(name,"Reels rejasi","ok" if reels>=target else "error",f"Bugun {reels}/{target} Reels")
                    else: record(name,"Reels rejasi","unknown","Media ro‘yxati to‘liq emas",False)
                except Exception: record(name,"Instagram API","error","Token yoki API ruxsatini tekshiring")
            if p.get("telegram_token_env"):
                try:
                    token=os.environ[p["telegram_token_env"]]
                    _,body=request("https://api.telegram.org/bot"+token+"/getMe")
                    if not json.loads(body).get("ok"):raise ValueError()
                    record(name,"Telegram bot","ok","Bot API javob berdi")
                except Exception:record(name,"Telegram bot","error","Bot API javob bermadi")
            if p.get("ad_account_id"):
                try:
                    d=graph("act_"+p["ad_account_id"].removeprefix("act_")+"/insights",{"fields":"spend,impressions,clicks,account_currency","date_preset":"today","level":"account"})
                    rows=d.get("data",[])
                    if len(rows)!=1: record(name,"Meta Ads API","unknown","Bugungi hisob ma’lumoti yo‘q",False)
                    else:
                        row=rows[0]
                        for key in ("spend","impressions","clicks"): metric(name,"Meta Ads",day,key,row[key],row["account_currency"] if key=="spend" else "")
                        record(name,"Meta Ads API","ok","Reklama statistikasi yangilandi")
                except Exception: record(name,"Meta Ads API","error","Token yoki API ruxsatini tekshiring")
    finally: LOCK.release()

def import_sales(raw):
    """Import aggregate daily numbers only: no names, phone numbers or order IDs."""
    rows=list(csv.DictReader(io.StringIO(raw)))
    projects={p["name"]:set(p.get("sales_channels",[])) for p in config().get("projects",[])}
    if not rows or len(rows)>10000: raise ValueError("CSV size")
    values=[]
    for row in rows:
        project,channel,day=row["project"],row["channel"],row["date"]
        if channel not in projects.get(project,set()): raise ValueError("Unknown project/channel")
        if dt.date.fromisoformat(day)>dt.datetime.now(TZ).date(): raise ValueError("Future date")
        orders=int(row["orders"]); revenue=int(row["revenue_uzs"])
        if not (0<=orders<=10**8 and 0<=revenue<=10**15): raise ValueError("Invalid number")
        values.extend([(project,channel,day,"orders",orders,""),(project,channel,day,"revenue",revenue,"UZS")])
    with db() as conn: conn.executemany("INSERT OR REPLACE INTO metrics VALUES (?,?,?,?,?,?)",values)
    return len(rows)

def status():
    with db() as conn:
        checks=[dict(r) for r in conn.execute("SELECT * FROM checks ORDER BY project,name")]
        metrics=[dict(r) for r in conn.execute("SELECT * FROM metrics WHERE day>=? ORDER BY day DESC,project,channel,metric",( (dt.datetime.now(TZ).date()-dt.timedelta(days=30)).isoformat(),))]
        pending = conn.execute("SELECT COUNT(*) FROM alert_outbox").fetchone()[0]
    return {"projects":[{"name":p["name"],"channels":p.get("sales_channels",[])} for p in config().get("projects",[])],"checks":checks,"metrics":metrics,"telegram_configured":telegram_configured(),"alerts_pending":pending,"generated":now()}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def authorized(self):
        password=os.getenv("DASHBOARD_PASSWORD","")
        expected="Basic "+base64.b64encode(("admin:"+password).encode()).decode()
        if password and hmac.compare_digest(self.headers.get("Authorization",""),expected): return True
        self.send_response(401);self.send_header("WWW-Authenticate",'Basic realm="Business Monitor"');self.end_headers();return False
    def send(self,code,body,content_type):
        self.send_response(code);self.send_header("Content-Type",content_type);self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.send_header("X-Frame-Options","DENY");self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'");self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if not self.authorized():return
        if self.path=="/": self.send(200,Path(__file__).with_name("index.html").read_bytes(),"text/html; charset=utf-8")
        elif self.path=="/app.js": self.send(200,Path(__file__).with_name("app.js").read_bytes(),"application/javascript")
        elif self.path=="/api/status": self.send(200,json.dumps(status(),ensure_ascii=False).encode(),"application/json")
        else:self.send(404,b"Not found","text/plain")
    def do_POST(self):
        if not self.authorized():return
        if self.headers.get("X-Monitor-Request")!="1" or self.headers.get("Sec-Fetch-Site")=="cross-site":
            self.send(403,b"Forbidden","text/plain");return
        if self.path=="/api/check":
            threading.Thread(target=check_once,daemon=True).start();self.send(202,b"Checking","text/plain")
        elif self.path=="/api/import":
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=1_000_000:raise ValueError()
                n=import_sales(self.rfile.read(size).decode("utf-8-sig"))
                self.send(200,f"{n} qator saqlandi".encode(),"text/plain; charset=utf-8")
            except Exception:self.send(400,b"Invalid CSV; verify project, channel, date, orders, revenue_uzs","text/plain")
        else:self.send(404,b"Not found","text/plain")

def main():
    if len(os.getenv("DASHBOARD_PASSWORD",""))<16:raise SystemExit("Set DASHBOARD_PASSWORD (16+ chars)")
    def loop():
        while True:
            try:check_once()
            except Exception:pass
            time.sleep(max(300,int(config().get("interval_seconds",900))))
    threading.Thread(target=loop,daemon=True).start()
    ThreadingHTTPServer((os.getenv("BIND_HOST","127.0.0.1"),int(os.getenv("PORT","8080"))),Handler).serve_forever()

if __name__=="__main__":main()
