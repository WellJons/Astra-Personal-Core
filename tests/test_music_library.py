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
    def test_cross_field_search_and_pick(self):
        from unittest.mock import patch
        a=self.lib.add("Moon Song","Artist","Focus")["id"]
        b=self.lib.add("Other Song","Artist","Focus")["id"]
        self.lib.add("Moon Song","Artist","Rest")
        found=self.lib.find("artist moon","Focus")
        self.assertEqual(found["total_matches"],1)
        self.assertEqual(found["tracks"][0]["id"],a)
        self.assertEqual(self.lib.find("artist song","Focus")["total_matches"],2)
        self.assertEqual(self.lib.pick(playlist="Focus",exclude_id=a)["track"]["id"],b)
        self.assertEqual(self.lib.pick(query="missing")["status"],"no_match")
        for i in range(12):self.lib.add("Extra "+str(i),playlist="Focus")
        with patch("personal_core.music_library.secrets.choice",side_effect=lambda rows:rows[-1]) as choose:
            result=self.lib.pick(playlist="Focus")
        self.assertEqual(result["candidate_count"],14)
        self.assertEqual(len(choose.call_args.args[0]),14)
        self.assertFalse(result["starts_playback"])

    def test_rename_playlist_no_merge(self):
        a=self.lib.add("Song","Artist","Focus")["id"]
        b=self.lib.add("Other","Artist","Rest")["id"]
        self.assertEqual(self.lib.rename_playlist("focus","REST")["status"],"destination_exists")
        self.assertEqual(self.lib.rename_playlist("missing","New")["status"],"not_found")
        self.assertTrue(self.lib.rename_playlist("FOCUS","New")["renamed"])
        self.assertEqual(self.lib.find(playlist="new")["tracks"][0]["id"],a)
        self.assertEqual(self.lib.find(playlist="rest")["tracks"][0]["id"],b)
        self.assertEqual(self.lib.rename_playlist("New","New")["status"],"unchanged")

    def test_exact_saved_track(self):
        ident=self.lib.add("Track","Artist","Focus")["id"]
        self.assertEqual(self.lib.get(ident,"spotify")["title"],"Track")
        self.assertIsNone(self.lib.get(ident+1))
        with self.assertRaises(ValueError):self.lib.get(True)

    def test_bad_arguments(self):
        for title in ("","x\nsecret","x"*141):
            with self.assertRaises(ValueError):self.lib.add(title)
        with self.assertRaises(ValueError):self.lib.find(service="other")
        with self.assertRaises(ValueError):self.lib.remove(True)
