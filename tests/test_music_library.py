import unittest,tempfile
from pathlib import Path
from personal_core.store import Store
from personal_core.music_library import MusicLibrary

class LibraryTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"music.db";self.lib=MusicLibrary(Store(self.path))
    def test_persistence_and_duplicates(self):
        a=self.lib.add("Трек","Исполнитель","Любимое")
        b=self.lib.add("трек","ИСПОЛНИТЕЛЬ","любимое")
        self.assertEqual(a["id"],b["id"]);self.assertEqual(b["status"],"existing")
        self.lib.add("Трек","Исполнитель","Работа")
        r=MusicLibrary(Store(self.path)).find("исполнитель","любимое",service="spotify")
        self.assertEqual(len(r["tracks"]),1)
        self.assertTrue(r["tracks"][0]["search_url"].startswith("https://open.spotify.com/search/"))
        self.assertFalse(r["starts_playback"])
    def test_pagination_and_remove(self):
        for i in range(12):self.lib.add("Track "+str(i))
        r=self.lib.find();self.assertEqual(len(r["tracks"]),10);self.assertEqual(r["next_offset"],10)
        self.assertEqual(len(self.lib.find(offset=10)["tracks"]),2)
        ident=r["tracks"][0]["id"];self.assertTrue(self.lib.remove(ident)["removed"])
        self.assertFalse(self.lib.remove(ident)["removed"])
    def test_playlists_and_move(self):
        a=self.lib.add("Track","Artist","Focus")["id"]
        b=self.lib.add("Track","Artist","Other")["id"]
        self.lib.add("Second","","focus")
        self.assertEqual({p["name"].casefold():p["tracks"] for p in self.lib.playlists()["playlists"]},{"focus":2,"other":1})
        self.assertEqual(self.lib.move(a,"OTHER")["status"],"destination_exists")
        self.assertEqual(len(self.lib.find()["tracks"]),3)
        self.assertTrue(self.lib.move(b,"New")["moved"])
        self.assertEqual(self.lib.find(playlist="New")["tracks"][0]["id"],b)
        self.assertEqual(self.lib.move(b,"new")["status"],"unchanged")
    def test_bad_arguments(self):
        for title in ("","x\nsecret","x"*141):
            with self.assertRaises(ValueError):self.lib.add(title)
        with self.assertRaises(ValueError):self.lib.find(service="other")
        with self.assertRaises(ValueError):self.lib.remove(True)
