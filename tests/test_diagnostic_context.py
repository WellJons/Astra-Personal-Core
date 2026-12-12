import unittest
from unittest.mock import patch
from personal_core.diagnostic_context import diagnostic_context

class DiagnosticContextTest(unittest.TestCase):
    def test_combines_existing_components(self):
        with patch("personal_core.diagnostic_context.search_published",return_value={"matches":[{"id":7,"outcome_signal":"failed_before"}]}) as search:
            result=diagnostic_context("republish",'{"source":"pass","local_stream":"pass","republish":"fail"}',"work","republish")
        search.assert_called_once_with("work","republish")
        self.assertEqual(result["assessment"]["failed"],["republish"])
        self.assertEqual(result["history"]["matches"][0]["outcome_signal"],"failed_before")
        self.assertFalse(result["root_cause_confirmed"])
        self.assertFalse(result["executes"])
        self.assertEqual(result["schema"]["topic"],"republish")
    def test_no_history_without_query(self):
        with patch("personal_core.diagnostic_context.search_published") as search:
            result=diagnostic_context("vpn")
        search.assert_not_called()
        self.assertEqual(result["history"]["status"],"not_requested")
        self.assertEqual(result["assessment"]["status"],"incomplete")
    def test_partial_and_invalid(self):
        with patch("personal_core.diagnostic_context.search_published",side_effect=RuntimeError):
            result=diagnostic_context("smtp",lesson_query="smtp")
        self.assertEqual(result["history"]["status"],"unavailable")
        self.assertEqual(result["guide"]["status"],"ok")
        for topic,obs,scope in (("x","{}","work"),("vpn",'{"dns":true}',"work"),("smtp","{}","personal")):
            with self.assertRaises(ValueError):
                diagnostic_context(topic,obs,scope)
