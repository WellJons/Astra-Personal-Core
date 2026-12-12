import unittest
from unittest.mock import patch
from personal_core.diagnostic_router import route,route_context,TERMS
from personal_core.guides import GUIDE_NAMES,guide
from personal_core.evidence import STAGES,OPTIONAL,assess

class RouterTest(unittest.TestCase):
    def test_catalog_alignment(self):
        self.assertEqual(set(GUIDE_NAMES),set(STAGES))
        self.assertEqual(set(STAGES),set(OPTIONAL))
        self.assertEqual(set(TERMS),set(STAGES))
        for topic in STAGES:
            self.assertTrue(guide(topic)["checks"])
            self.assertFalse(assess(topic,{})["root_cause_confirmed"])
    def test_bilingual(self):
        for text,topic in (("обрыв L2TP","vpn"),("DNS SERVFAIL","dns"),("архив не открывается","https"),("Wi-Fi RSSI","wifi"),("программа зависла","windows_app"),("синхронизация времени","clock"),("РТСП","rtsp")):
            self.assertEqual(route(text)["topic"],topic)
    def test_ambiguity_and_unknown(self):
        self.assertEqual(route("VPN DNS")["status"],"ambiguous")
        self.assertIsNone(route("VPN DNS")["topic"])
        self.assertEqual(route("проблема с компьютером")["status"],"unknown")
        self.assertEqual(route("notdns")["status"],"unknown")
        for value in ("",None,"x"*1001):
            with self.assertRaises(ValueError): route(value)
    def test_context_only_for_single(self):
        with patch("personal_core.diagnostic_router.diagnostic_context",return_value={"status":"ok"}) as context:
            self.assertNotIn("context",route_context("VPN DNS"))
            self.assertNotIn("context",route_context("ошибка"))
            context.assert_not_called()
            self.assertEqual(route_context("SMTP",lesson_query="smtp")["context"]["status"],"ok")
            context.assert_called_once_with("smtp","{}","work","smtp")
    def test_new_stages(self):
        self.assertEqual(assess("https",{"dns":"pass","tcp":"pass","tls":"pass","http":"pass","manifest":"fail"})["failed"],["manifest"])
        self.assertEqual(assess("clock",{"clock":"pass","source":"fail"})["failed"],["source"])
