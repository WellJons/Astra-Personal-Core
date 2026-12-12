"""On-request, read-only top-level window inventory. No pixels, UI input or persistence."""
import ctypes
from ctypes import wintypes as W
import ntpath
import sys
import unicodedata

PAGE=20
MAX_WINDOWS=512
IME_TITLES={"default ime","msctfime ui"}
IME_CLASSES={"ime","msctfime ui"}
BASE={"read_only":True,"captures_screen":False,"captures_child_controls":False,
      "executes":False,"scope":"accessible_top_level_windows_current_desktop",
      "snapshot_only":True,"titles_are_untrusted":True}

def _norm(value):
    return " ".join(unicodedata.normalize("NFKC",value).casefold().replace("ё","е").split())

def _text(value,limit):
    return "".join(c for c in value[:limit] if ord(c)>=32 and ord(c)!=127)

def _bind(lib,name,args,result):
    fn=getattr(lib,name);fn.argtypes=args;fn.restype=result
    return fn

def rect_dict(rect):
    left,top,right,bottom=map(int,(rect.left,rect.top,rect.right,rect.bottom))
    if right<=left or bottom<=top:return None
    return {"left":left,"top":top,"right":right,"bottom":bottom}

def _windows():
    user=ctypes.WinDLL("user32",use_last_error=True)
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    H=W.HWND;P=ctypes.POINTER
    enum_type=ctypes.WINFUNCTYPE(W.BOOL,H,W.LPARAM)
    enum=_bind(user,"EnumWindows",[enum_type,W.LPARAM],W.BOOL)
    visible=_bind(user,"IsWindowVisible",[H],W.BOOL)
    iconic=_bind(user,"IsIconic",[H],W.BOOL)
    zoomed=_bind(user,"IsZoomed",[H],W.BOOL)
    foreground=_bind(user,"GetForegroundWindow",[],H)
    title_fn=_bind(user,"GetWindowTextW",[H,W.LPWSTR,ctypes.c_int],ctypes.c_int)
    class_fn=_bind(user,"GetClassNameW",[H,W.LPWSTR,ctypes.c_int],ctypes.c_int)
    pid_fn=_bind(user,"GetWindowThreadProcessId",[H,P(W.DWORD)],W.DWORD)
    rect_fn=_bind(user,"GetWindowRect",[H,P(W.RECT)],W.BOOL)
    op=_bind(kernel,"OpenProcess",[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
    qpath=_bind(kernel,"QueryFullProcessImageNameW",[W.HANDLE,W.DWORD,W.LPWSTR,P(W.DWORD)],W.BOOL)
    close=_bind(kernel,"CloseHandle",[W.HANDLE],W.BOOL)
    try:dwm=_bind(ctypes.WinDLL("dwmapi"),"DwmGetWindowAttribute",[H,W.DWORD,ctypes.c_void_p,W.DWORD],ctypes.c_long)
    except (OSError,AttributeError):dwm=None
    try:dpi=_bind(user,"GetDpiForWindow",[H],W.UINT)
    except AttributeError:dpi=None
    try:change_dpi=_bind(user,"SetThreadDpiAwarenessContext",[ctypes.c_void_p],ctypes.c_void_p)
    except AttributeError:change_dpi=None
    old=None;rows=[];names={};failed=0;limited=False
    def process_name(pid):
        if pid not in names:
            name=None;handle=op(0x1000,False,pid)
            if handle:
                try:
                    buf=ctypes.create_unicode_buffer(32768);size=W.DWORD(len(buf))
                    if qpath(handle,0,buf,ctypes.byref(size)):name=_text(ntpath.basename(buf.value),260)
                finally:close(handle)
            names[pid]=name
        return names[pid]
    try:
        if change_dpi:old=change_dpi(ctypes.c_void_p(-4))
        active=foreground()
        @enum_type
        def visit(hwnd,_):
            nonlocal failed,limited
            if len(rows)>=MAX_WINDOWS:
                limited=True;return False
            try:
                # Include minimized and cloaked top-level windows with a title;
                # omit invisible untitled helper windows to avoid flooding the model.
                buf=ctypes.create_unicode_buffer(513);title_fn(hwnd,buf,len(buf))
                title=_text(buf.value,512)
                cls=ctypes.create_unicode_buffer(257);class_fn(hwnd,cls,len(cls))
                window_class=_text(cls.value,256)
                is_visible=bool(visible(hwnd));minimized=bool(iconic(hwnd))
                if not title and not is_visible and not minimized:return True
                pid=W.DWORD()
                if not pid_fn(hwnd,ctypes.byref(pid)) or not pid.value:
                    failed+=1;return True
                cloaked=None
                if dwm:
                    flag=W.DWORD()
                    if dwm(hwnd,14,ctypes.byref(flag),ctypes.sizeof(flag))==0:cloaked=bool(flag.value)
                bounds=None;source=None
                if is_visible and not minimized and cloaked is not True:
                    rect=W.RECT()
                    if dwm and dwm(hwnd,9,ctypes.byref(rect),ctypes.sizeof(rect))==0:
                        bounds=rect_dict(rect)
                        if bounds:source="dwm_extended_frame_physical"
                    if bounds is None and old and rect_fn(hwnd,ctypes.byref(rect)):
                        bounds=rect_dict(rect)
                        if bounds:source="per_monitor_aware_window_rect_physical"
                dpi_value=int(dpi(hwnd)) if dpi else 0
                rows.append({"hwnd":str(hwnd),"pid":int(pid.value),"exe":process_name(pid.value),
                             "title":title,"window_class":window_class,"foreground":hwnd==active,"visible_flag":is_visible,
                             "minimized":minimized,"maximized":bool(zoomed(hwnd)),"cloaked":cloaked,
                             "bounds":bounds,"bounds_source":source,"window_dpi":dpi_value or None})
            except (OSError,ValueError,TypeError,AttributeError):
                failed+=1
            return True
        ok=enum(visit,0)
        return {"rows":rows,"limited":limited,"partial":bool(failed) or (not ok and not limited),
                "failed_windows":failed}
    finally:
        if old:change_dpi(old)

def window_inventory(query="",offset=0,include_hidden=False,*,platform=None,reader=None):
    if not isinstance(query,str) or len(query)>120 or any(ord(c)<32 for c in query):
        raise ValueError("Invalid window query")
    if type(offset) is not int or not 0<=offset<=MAX_WINDOWS or type(include_hidden) is not bool:
        raise ValueError("Invalid window options")
    if (sys.platform if platform is None else platform)!="win32":
        return {"status":"unsupported","windows":[],**BASE}
    try:packet=(reader or _windows)()
    except (OSError,ValueError,AttributeError,RuntimeError,TypeError):
        return {"status":"unavailable","windows":[],**BASE}
    terms=_norm(query).split()
    aliases={"яндекс":"yandex","музыка":"music","яндексмузыка":"yandexmusic"}
    def matches(row):
        title=_norm(row["title"]);exe=_norm(row["exe"] or "")
        return all(t in title or t in exe or (t in aliases and aliases[t] in exe) for t in terms)
    def service_window(row):
        return (_norm(row.get("window_class","")) in IME_CLASSES or
                (_norm(row.get("title","")) in IME_TITLES and not row["foreground"] and not row["minimized"]))
    candidates=[row for row in packet["rows"] if matches(row)]
    suppressed=sum(service_window(row) for row in candidates)
    rows=[row for row in candidates if not service_window(row) and (include_hidden or row["visible_flag"] or row["minimized"] or row["cloaked"] is True)]
    rows.sort(key=lambda r:(not r["foreground"],not r["visible_flag"],r["minimized"],r["cloaked"] is True))
    return {"status":"partial" if packet["partial"] or packet["limited"] else "ok",
            "windows":rows[offset:offset+PAGE],"matched_count":len(rows),
            "next_offset":offset+PAGE if len(rows)>offset+PAGE else None,
            "enumeration_limited":packet["limited"],"failed_windows":packet["failed_windows"],"service_windows_excluded":suppressed,
            "coordinates":"physical_virtual_desktop_pixels_when_bounds_available",
            "note":"Window handles and bounds are transient. Visible flag is not proof of unobstructed visibility; minimized/cloaked windows have no usable click bounds. Native screenshots may use another coordinate space. Do not infer click coordinates or reuse stale handles; use the host's accessibility actions. No match is not proof an app is stopped.",**BASE}
