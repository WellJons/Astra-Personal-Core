import ctypes
import os
import subprocess
import sys
import time
import unittest
from ctypes import wintypes
from personal_core.desktop_windows import window_inventory,rect_dict

def row(i,title,exe,**extra):
    return {"hwnd":str(i),"pid":i,"title":title,"exe":exe,"foreground":False,"visible_flag":True,
            "minimized":False,"maximized":False,"cloaked":False,"bounds":None,"bounds_source":None,"window_dpi":96,**extra}

class DesktopWindowsTest(unittest.TestCase):
    def packet(self,rows,partial=False,limited=False):
        return lambda:{"rows":rows,"partial":partial,"limited":limited,"failed_windows":int(partial)}
    def test_filter_and_minimized(self):
        rows=[row(1,"Browser","chrome.exe"),row(2,"Яндекс Музыка","YandexMusic.exe",minimized=True),
              row(3,"Hidden","app.exe",visible_flag=False),row(4,"Editor","editor.exe",foreground=True),
              row(5,"Other desktop","other.exe",visible_flag=False,cloaked=True)]
        r=window_inventory("яндекс музыка",platform="win32",reader=self.packet(rows))
        self.assertEqual([x["hwnd"] for x in r["windows"]],["2"])
        self.assertTrue(r["windows"][0]["minimized"])
        self.assertIsNone(r["windows"][0]["bounds"])
        self.assertFalse(r["captures_screen"])
        r=window_inventory(platform="win32",reader=self.packet(rows))
        self.assertEqual(r["windows"][0]["hwnd"],"4")
        self.assertNotIn("3",[x["hwnd"] for x in r["windows"]])
        self.assertIn("5",[x["hwnd"] for x in r["windows"]])
        self.assertEqual(window_inventory(include_hidden=True,platform="win32",reader=self.packet(rows))["matched_count"],5)
    def test_ime_windows_excluded_even_when_hidden_requested(self):
        rows=[row(1,"Яндекс Музыка","music.exe",minimized=True),
              row(2,"Default IME","music.exe",visible_flag=False),
              row(3,"MSCTFIME UI","music.exe",visible_flag=False),
              row(4,"Helper","music.exe",window_class="IME")]
        r=window_inventory("music",include_hidden=True,platform="win32",reader=self.packet(rows))
        self.assertEqual([x["hwnd"] for x in r["windows"]],["1"])
        self.assertEqual(r["service_windows_excluded"],3)
    def test_page_and_partial(self):
        rows=[row(i,"App","app.exe") for i in range(25)]
        r=window_inventory("app",platform="win32",reader=self.packet(rows,partial=True))
        self.assertEqual(r["status"],"partial")
        self.assertEqual(len(r["windows"]),20)
        self.assertEqual(r["next_offset"],20)
        self.assertEqual(len(window_inventory("app",20,platform="win32",reader=self.packet(rows))["windows"]),5)
        self.assertEqual(window_inventory(platform="linux")["status"],"unsupported")
        with self.assertRaises(ValueError):window_inventory(offset=-1)
    def test_negative_monitor_origin(self):
        self.assertEqual(rect_dict(wintypes.RECT(-1920,0,-10,1080))["left"],-1920)
        self.assertIsNone(rect_dict(wintypes.RECT(0,0,0,0)))
    @unittest.skipUnless(sys.platform=="win32","Windows API")
    def test_real_api(self):
        r=window_inventory(platform="win32")
        self.assertIn(r["status"],("ok","partial"))
        for w in r["windows"]:
            self.assertTrue(w["hwnd"].isdigit())
            if w["minimized"]:self.assertIsNone(w["bounds"])
