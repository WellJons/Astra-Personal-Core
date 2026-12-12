"""Explicit targeted Unicode ValuePattern entry in a focused non-password Edit control."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from .desktop_windows import _windows

BASE={"submits":False,"global_keyboard_input":False,"clipboard_used":False,"verified":False}
SCRIPT=r'''
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
$attempted=$false
try {
    Add-Type -AssemblyName UIAutomationClient
    Add-Type -AssemblyName UIAutomationTypes
    $req=ConvertFrom-Json -InputObject ([Console]::In.ReadToEnd())
    $root=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]([Int64]$req.hwnd))
    if ($null -eq $root -or $root.Current.ProcessId -ne [int]$req.pid) {
        @{status='stale_window';attempted=$false}|ConvertTo-Json -Compress;exit 0
    }
    $el=[System.Windows.Automation.AutomationElement]::FocusedElement
    if ($null -eq $el) {@{status='no_focus';attempted=$false}|ConvertTo-Json -Compress;exit 0}
    $cur=$el.Current
    if ($cur.IsPassword -or $cur.ControlType -ne [System.Windows.Automation.ControlType]::Edit -or
        -not $cur.IsEnabled -or $cur.IsOffscreen -or -not $cur.HasKeyboardFocus -or
        -not [string]::Equals($cur.Name,[string]$req.name,[StringComparison]::Ordinal)) {
        @{status='focused_field_mismatch';attempted=$false}|ConvertTo-Json -Compress;exit 0
    }
    $walker=[System.Windows.Automation.TreeWalker]::RawViewWalker
    $node=$el;$belongs=$false
    for ($i=0;$i -lt 50 -and $null -ne $node;$i++) {
        if ([System.Windows.Automation.Automation]::Compare($node,$root)) {$belongs=$true;break}
        if ($node.Current.IsPassword) {break}
        $node=$walker.GetParent($node)
    }
    if (-not $belongs) {@{status='focus_outside_window';attempted=$false}|ConvertTo-Json -Compress;exit 0}
    $pattern=$null
    if (-not $el.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$pattern) -or $pattern.Current.IsReadOnly) {
        @{status='value_pattern_unavailable';attempted=$false}|ConvertTo-Json -Compress;exit 0
    }
    # Recheck focus immediately before mutation; SetValue targets the element itself.
    if (-not [System.Windows.Automation.Automation]::Compare($el,[System.Windows.Automation.AutomationElement]::FocusedElement) -or $el.Current.IsPassword) {
        @{status='focus_changed';attempted=$false}|ConvertTo-Json -Compress;exit 0
    }
    $attempted=$true
    $pattern.SetValue([string]$req.text)
    $equal=[string]::Equals($pattern.Current.Value,[string]$req.text,[StringComparison]::Ordinal)
    @{status=$(if($equal){'verified'}else{'value_mismatch'});attempted=$true;verified=$equal}|ConvertTo-Json -Compress
} catch {
    @{status=$(if($attempted){'outcome_unknown'}else{'unavailable'});attempted=$attempted;verified=$false}|ConvertTo-Json -Compress
}
'''
def _write(req):
    exe=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    if not exe.is_file():return {"status":"helper_unavailable","attempted":False}
    encoded=base64.b64encode(SCRIPT.encode("utf-16-le")).decode("ascii")
    try:
        result=subprocess.run([str(exe),"-NoLogo","-NoProfile","-NonInteractive","-Mta","-EncodedCommand",encoded],
                              input=json.dumps(req,ensure_ascii=True).encode("ascii"),capture_output=True,
                              timeout=6,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),shell=False)
        if result.returncode or len(result.stdout)>4096:return {"status":"outcome_unknown","attempted":None}
        return json.loads(result.stdout.decode("utf-8-sig"))
    except (subprocess.TimeoutExpired,OSError,ValueError,UnicodeError):
        return {"status":"outcome_unknown","attempted":None}

def set_focused_text(hwnd,pid,field_name,text,confirmed=False,*,platform=None,inventory=None,writer=None):
    if confirmed is not True:return {**BASE,"status":"explicit_request_required","attempted":False}
    if not isinstance(hwnd,str) or not re.fullmatch(r"[1-9][0-9]{0,18}",hwnd) or int(hwnd)>2**63-1 or type(pid) is not int or not 1<=pid<=2**31-1:
        raise ValueError("Invalid window identity")
    if not isinstance(field_name,str) or not field_name.strip() or len(field_name)>160 or any(ord(c)<32 for c in field_name):
        raise ValueError("Exact field name required")
    if not isinstance(text,str) or len(text)>500 or any(ord(c)<32 or ord(c)==127 for c in text):
        raise ValueError("Only one line of literal text")
    if (sys.platform if platform is None else platform)!="win32":return {**BASE,"status":"unsupported","attempted":False}
    packet=(inventory or _windows)()
    selected=next((x for x in packet["rows"] if x["hwnd"]==hwnd and x["pid"]==pid),None)
    if not selected or not selected.get("foreground") or selected.get("minimized") or selected.get("cloaked") is True:
        return {**BASE,"status":"target_not_foreground","attempted":False}
    result=(writer or _write)({"hwnd":hwnd,"pid":pid,"name":field_name,"text":text})
    if not isinstance(result,dict):return {**BASE,"status":"outcome_unknown","attempted":None}
    verified=result.get("status")=="verified" and result.get("verified") is True and result.get("attempted") is True
    # Never echo text, old value, or arbitrary helper output.
    return {**BASE,"status":result.get("status","outcome_unknown"),"attempted":result.get("attempted"),"verified":verified,
            "retry_automatically":False,"note":"No Enter or submit action sent. The application may react to a changed field; verify UI before further actions. Do not retry an uncertain write."}
