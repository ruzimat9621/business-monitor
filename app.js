const $=s=>document.querySelector(s), esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let data; const fmt=n=>new Intl.NumberFormat("uz-UZ").format(n);
const labels={orders:"Buyurtmalar",revenue:"Savdo",followers_count:"Obunachilar",media_count:"Postlar",reels_today:"Bugungi Reels",spend:"Reklama sarfi",impressions:"Ko‘rsatilgan",clicks:"Bosishlar"};
function render(){
  const p=$("#project").value;const checks=data.checks.filter(c=>!p||c.project===p),metrics=data.metrics.filter(m=>!p||m.project===p);
  const card=(label,value,detail)=>'<div class="card"><div class="label">'+esc(label)+'</div><span class="big">'+esc(value)+'</span><div class="label">'+esc(detail)+'</div></div>';
  $("#summary").innerHTML=card("Loyihalar",p?1:data.projects.length,"Nazoratda")+card("Ishlayapti",checks.filter(c=>c.status==="ok").length,"Tasdiqlangan")+card("Muammolar",checks.filter(c=>c.status==="error").length,"Tekshiruv xatolari")+card("Telegram",data.telegram_configured?"Sozlangan":"Ulanmagan",data.alerts_pending?data.alerts_pending+" ta xabar yuborilmagan":"Ogohlantirishlar");
  $("#checks").innerHTML=checks.map(c=>'<div class="row"><div><strong>'+esc(c.project)+" / "+esc(c.name)+'</strong><div class="label">'+esc(c.checked)+'</div></div><div class="'+esc(c.status)+'">'+esc(c.status==="ok"?"✓ Ishlayapti":c.status==="error"?"⚠ Muammo":"? Ma’lumot yo‘q")+" · "+esc(c.detail)+'</div></div>').join("")||"<p>Hali tekshiruv natijasi yo‘q. Loyiha konfiguratsiyasi kerak.</p>";
  $("#metrics").innerHTML=metrics.map(m=>'<tr><td>'+esc(m.day)+'</td><td>'+esc(m.project+" / "+m.channel)+'</td><td>'+esc(labels[m.metric]||m.metric)+'</td><td>'+esc(fmt(m.value)+" "+m.currency)+'</td></tr>').join("")||'<tr><td colspan="4">Hali ma’lumot yo‘q — nol deb hisoblanmaydi.</td></tr>';
}
async function load(){try{const r=await fetch("/api/status",{cache:"no-store"});if(!r.ok)throw Error();data=await r.json();const selected=$("#project").value;$("#project").innerHTML='<option value="">Hammasi</option>'+data.projects.map(p=>'<option>'+esc(p.name)+'</option>').join("");$("#project").value=selected;render();$("#notice").textContent="Yangilandi: "+data.generated;}catch{$("#notice").textContent="Ma’lumotni olishda xato."}}
$("#project").onchange=render;
$("#refresh").onclick=async()=>{const r=await fetch("/api/check",{method:"POST",headers:{"X-Monitor-Request":"1"}});$("#notice").textContent=r.ok?"Tekshirilmoqda…":"Tekshirishda xato";setTimeout(load,2000)};
$("#import").onclick=async()=>{const f=$("#file").files[0];if(!f){$("#notice").textContent="CSV faylni tanlang.";return;}const r=await fetch("/api/import",{method:"POST",headers:{"X-Monitor-Request":"1"},body:await f.text()});$("#notice").textContent=await r.text();if(r.ok)setTimeout(load,1500)};
load();setInterval(load,30000);
