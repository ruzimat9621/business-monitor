import tempfile, unittest, json, pathlib, os
from unittest.mock import patch
import monitor

class TestMonitor(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=pathlib.Path(self.temp.name)
        self.cfg=self.base/"config.json";self.cfg.write_text(json.dumps({"projects":[{"name":"Store","sales_channels":["Uzum"],"checks":[{"name":"API","url":"https://example.com"}]}]}))
        self.d=patch.object(monitor,"DB",self.base/"test.sqlite");self.d.start();self.addCleanup(self.d.stop)
        self.c=patch.object(monitor,"CONFIG",self.cfg);self.c.start();self.addCleanup(self.c.stop)
    def test_import(self):
        raw="project,channel,date,orders,revenue_uzs\nStore,Uzum,"+monitor.dt.datetime.now(monitor.TZ).date().isoformat()+",3,450000"
        self.assertEqual(monitor.import_sales(raw),1)
        monitor.import_sales(raw)
        self.assertEqual(len(monitor.status()["metrics"]),2)
    def test_reject(self):
        with self.assertRaises(ValueError):monitor.import_sales("project,channel,date,orders,revenue_uzs\nStore,unknown,2026-12-01,2,100")
    def test_transition(self):
        with patch.object(monitor,"telegram_configured",return_value=True), patch.object(monitor,"telegram",return_value=True) as tg:
            monitor.record("Store","API","error","bad")
            monitor.record("Store","API","error","bad")
            monitor.record("Store","API","ok","good")
            self.assertEqual(tg.call_count,2)
    def test_retry_failed_alert(self):
        with patch.object(monitor,"telegram_configured",return_value=True), patch.object(monitor,"telegram",side_effect=[False,True,True]) as tg:
            monitor.record("Store","API","error","bad")
            self.assertEqual(monitor.status()["alerts_pending"],1)
            monitor.record("Store","API","error","bad again")
            self.assertEqual(tg.call_args_list[0],tg.call_args_list[1])
            self.assertEqual(monitor.status()["alerts_pending"],0)
            monitor.record("Store","API","error","bad again")
            monitor.record("Store","API","ok","good")
            monitor.record("Store","API","ok","good")
            self.assertEqual(tg.call_count,3)
            self.assertTrue(tg.call_args_list[2].args[0].startswith("✅ Tiklandi"))
    def test_pending_outage_before_recovery(self):
        with patch.object(monitor,"telegram_configured",return_value=True), patch.object(monitor,"telegram",side_effect=[False,False,True,True]) as tg:
            monitor.record("Store","API","error","bad")
            monitor.record("Store","API","ok","good")
            self.assertEqual(monitor.status()["alerts_pending"],2)
            monitor.record("Store","API","ok","good")
            self.assertEqual(tg.call_args_list[0],tg.call_args_list[2])
            self.assertTrue(tg.call_args_list[3].args[0].startswith("✅ Tiklandi"))
            self.assertEqual(monitor.status()["alerts_pending"],0)
    def test_check(self):
        with patch.object(monitor,"request",return_value=(200,b"ok")):
            monitor.check_once()
        self.assertEqual(monitor.status()["checks"][0]["status"],"ok")
    def test_no_token_leak(self):
        with patch.object(monitor,"request",side_effect=RuntimeError("private token")):
            monitor.check_once()
        self.assertNotIn("private token",json.dumps(monitor.status()))
if __name__=="__main__":unittest.main()
