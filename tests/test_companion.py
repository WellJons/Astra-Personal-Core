import unittest
from unittest.mock import patch
from urllib.parse import urlparse,parse_qs,unquote
from personal_core.companion import music_search_link,elapsed_ticks,idle_snapshot,initiative_hint

class CompanionTest(unittest.TestCase):
    def test_links(self):
        for service,host in (("yandex","music.yandex.ru"),("vk","vk.com"),("spotify","open.spotify.com")):
            r=music_search_link(service,"Моя песня & #?")
            u=urlparse(r["url"])
            self.assertEqual(u.scheme,"https")
            self.assertEqual(u.netloc,host)
            self.assertFalse(r["opens_browser"])
            self.assertFalse(r["starts_playback"])
            if service=="spotify": self.assertEqual(unquote(u.path),"/search/Моя песня & #?")
            else: self.assertEqual(next(iter(parse_qs(u.query).values())),["Моя песня & #?"])
    def test_invalid(self):
        for service,query in (("x","song"),("vk",""),("spotify","a\n"),("yandex","a"*201)):
            with self.assertRaises(ValueError): music_search_link(service,query)
    def test_ticks(self):
        self.assertEqual(elapsed_ticks(6000,1000),5)
        self.assertEqual(elapsed_ticks(1000,0xffffffff-999),2)
    def test_unsupported(self):
        with patch("personal_core.companion.sys.platform","linux"):
            self.assertEqual(idle_snapshot()["status"],"unsupported")
    def test_hint(self):
        for mode in ("focus","break","project"):
            r=initiative_hint(mode)
            self.assertEqual(r["persona"],"preserve_native")
            self.assertFalse(r["sends_message"])
            self.assertFalse(r["executes"])
        with self.assertRaises(ValueError): initiative_hint("unknown")

if __name__=="__main__": unittest.main()
