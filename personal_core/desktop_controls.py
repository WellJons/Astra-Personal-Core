"""Bounded read-only UI Automation helper using the Windows built-in PowerShell runtime."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from .desktop_windows import _windows,window_inventory

BASE={"read_only":True,"executes":False,"captures_screen":False,"reads_control_values":False,
      "names_are_untrusted":True,"coordinates":"physical_screen_pixels_reported_by_uia"}
KINDS=("Button","Edit","ComboBox","CheckBox","RadioButton","MenuItem","TabItem","Hyperlink","ListItem","TreeItem","Slider","SplitButton","ToggleButton","ToolBar")
# Fixed source only. All caller parameters are serialized as data through stdin.
SCRIPT=r'''
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
try {
    Add-Type -AssemblyName UIAutomationClient
    Add-Type -AssemblyName UIAutomationTypes
    $req=ConvertFrom-Json -InputObject ([Console]::In.ReadToEnd())
    $root=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]([Int64]$req.hwnd))
    if ($null -eq $root -or $root.Current.ProcessId -ne [int]$req.pid) {
        @{status='stale_window';controls=@()} | ConvertTo-Json -Compress -Depth 6
        exit 0
    }
    $clock=[Diagnostics.Stopwatch]::StartNew()
    function Short([string]$s,[int]$n) {
        $s=$s -replace '[\x00-\x1f\x7f]',''
        if ($s.Length -gt $n) { return $s.Substring(0,$n) }; return $s
    }
    function RelativeRegion($rect,$rootRect) {
        if($rect.IsEmpty -or $rootRect.IsEmpty -or $rootRect.Width -le 0 -or $rootRect.Height -le 0 -or $rect.Width -le 0 -or $rect.Height -le 0){return $null}
        $x=$rect.Left+$rect.Width/2;$y=$rect.Top+$rect.Height/2
        if($x -lt $rootRect.Left -or $x -ge $rootRect.Right -or $y -lt $rootRect.Top -or $y -ge $rootRect.Bottom){return $null}
        $rel=($y-$rootRect.Top)/$rootRect.Height
        if($rel -lt (1.0/3)){return 'top'}
        if($rel -lt (2.0/3)){return 'middle'}
        return 'bottom'
    }
    function Scan($walker,[string]$view,[int]$deadline) {
    $rootRect=$root.Current.BoundingRectangle
    $q=[System.Collections.Generic.Queue[object]]::new()
    $q.Enqueue(@{element=$root;depth=0;parent=''})
    $result=[System.Collections.Generic.List[object]]::new()
    $visited=0;$faults=0;$edges=0;$limited=$false
    while ($q.Count -gt 0 -and $visited -lt 240 -and $clock.ElapsedMilliseconds -lt $deadline -and $result.Count -lt 30) {
        $item=$q.Dequeue();$el=$item.element;$visited++
        try {
            $cur=$el.Current
            if ($cur.IsPassword) { continue }
            $kind=$cur.ControlType.ProgrammaticName -replace '^ControlType\.',''
            $name=Short $cur.Name 160
            $id=Short $cur.AutomationId 120
            if ($item.depth -gt 0 -and $req.kinds -contains $kind -and ($req.include_offscreen -or -not $cur.IsOffscreen)) {
                $hay=("$name $id $($item.parent)").ToLowerInvariant().Replace('ё','е')
                $matches=$true
                foreach($term in $req.terms) { if (-not $hay.Contains([string]$term)) {$matches=$false;break} }
                if ($matches) {
                    $rect=$cur.BoundingRectangle;$bounds=$null;$region=$null
                    if (-not $rect.IsEmpty -and $rect.Width -gt 0 -and $rect.Height -gt 0 -and -not $cur.IsOffscreen) {
                        $bounds=@{left=$rect.Left;top=$rect.Top;right=$rect.Right;bottom=$rect.Bottom}
                        $region=RelativeRegion $rect $rootRect
                    }
                    $patterns=@()
                    foreach ($p in @([System.Windows.Automation.InvokePattern]::Pattern,[System.Windows.Automation.SelectionItemPattern]::Pattern,[System.Windows.Automation.TogglePattern]::Pattern,[System.Windows.Automation.ExpandCollapsePattern]::Pattern,[System.Windows.Automation.ValuePattern]::Pattern)) {
                        $obj=$null
                        if ($el.TryGetCurrentPattern($p,[ref]$obj)) { $patterns+=($p.ProgrammaticName -replace 'PatternIdentifiers.Pattern','') }
                    }
                    $result.Add(@{name=$name;automation_id=$id;kind=$kind;parent=$item.parent;depth=$item.depth;enabled=$cur.IsEnabled;offscreen=$cur.IsOffscreen;bounds=$bounds;region=$region;patterns=$patterns})
                }
            }
            if ($item.depth -ge 10) {$limited=$true;continue}
            $child=$walker.GetFirstChild($el);$parent=$item.parent
            if ($kind -in @('Window','Pane','Group','ToolBar','Menu','MenuBar','Tab','List') -and $name) {$parent=$name}
            while ($null -ne $child -and $edges -lt 480 -and $clock.ElapsedMilliseconds -lt $deadline) {
                $q.Enqueue(@{element=$child;depth=($item.depth+1);parent=$parent});$edges++
                $child=$walker.GetNextSibling($child)
            }
            if ($null -ne $child) {$limited=$true}
        } catch { $faults++ }
    }
    if ($q.Count -gt 0) {$limited=$true}
    return @{status=$(if($limited -or $faults){'partial'}else{'ok'});controls=@($result.ToArray());visited=$visited;failed=$faults;limited=$limited;view=$view}
    }
    $first=Scan ([System.Windows.Automation.TreeWalker]::ControlViewWalker) 'control' 1400
    $scan=$first
    $views=@('control')
    if ($first.controls.Count -eq 0 -and $clock.ElapsedMilliseconds -lt 3200) {
        $scan=Scan ([System.Windows.Automation.TreeWalker]::RawViewWalker) 'raw' 3200
        $views+= 'raw'
        $scan.control_view_visited=$first.visited
        $scan.control_view_failed=$first.failed
    }
    $scan.views_tried=$views
    $scan | ConvertTo-Json -Compress -Depth 8
} catch {
    @{status='unavailable';controls=@()} | ConvertTo-Json -Compress -Depth 6
}
'''
def _norm(value):
    return " ".join(unicodedata.normalize("NFKC",value).casefold().replace("ё","е").split())

def _read(req):
    # No PATH lookup, no profiles, no execution policy override, no caller-supplied code.
    exe=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    if not exe.is_file():return {"status":"helper_unavailable","controls":[]}
    encoded=base64.b64encode(SCRIPT.encode("utf-16-le")).decode("ascii")
    try:
        proc=subprocess.run([str(exe),"-NoLogo","-NoProfile","-NonInteractive","-Mta","-EncodedCommand",encoded],
                            input=json.dumps(req,ensure_ascii=True).encode("ascii"),capture_output=True,
                            timeout=6,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),shell=False)
    except subprocess.TimeoutExpired:return {"status":"provider_timeout","controls":[]}
    if proc.returncode or len(proc.stdout)>150000:return {"status":"unavailable","controls":[]}
    try:return json.loads(proc.stdout.decode("utf-8-sig"))
    except (ValueError,UnicodeError):return {"status":"unavailable","controls":[]}

def inspect_controls(hwnd,pid,query="",kind="",include_offscreen=False,*,platform=None,reader=None,inventory=None):
    if not isinstance(hwnd,str) or not re.fullmatch(r"[1-9][0-9]{0,18}",hwnd) or int(hwnd)>2**63-1:
        raise ValueError("Invalid HWND")
    if type(pid) is not int or not 1<=pid<=2**32-1:raise ValueError("Invalid PID")
    if not isinstance(query,str) or len(query)>120 or any(ord(c)<32 for c in query) or kind not in ("",*KINDS) or type(include_offscreen) is not bool:
        raise ValueError("Invalid control filter")
    if (sys.platform if platform is None else platform)!="win32":return {"status":"unsupported","controls":[],**BASE}
    # Revalidate target via current window inventory; use exact handle/PID, not a title guess.
    try:packet=(inventory or _windows)()
    except (OSError,ValueError,RuntimeError,AttributeError):return {"status":"window_unavailable","controls":[],**BASE}
    found=next((x for x in packet["rows"] if x["hwnd"]==hwnd and x["pid"]==pid),None)
    if not found:return {"status":"stale_window","controls":[],**BASE}
    if found.get("minimized") or found.get("cloaked") is True or not found.get("visible_flag"):
        return {"status":"window_not_ready","controls":[],**BASE}
    req={"hwnd":hwnd,"pid":pid,"terms":_norm(query).split(),"kinds":[kind] if kind else list(KINDS),"include_offscreen":include_offscreen}
    try:result=(reader or _read)(req)
    except (OSError,ValueError,RuntimeError,TypeError):return {"status":"unavailable","controls":[],**BASE}
    if not isinstance(result,dict) or not isinstance(result.get("controls"),list):
        return {"status":"unavailable","controls":[],**BASE}
    if not result["controls"] and result.get("status") in ("ok","partial","provider_timeout","unavailable","helper_unavailable"):
        result={**result,"native_fallback_recommended":True,"repeat_same_scan":False,
                "fallback_reason":"no_matching_controls_from_plugin_provider",
                "next_step":"Use the host's native UIA finder for this exact window once; do not repeat empty plugin scans with different filters."}
    return {**result,"controls":result["controls"][:30],"hwnd":hwnd,"pid":pid,**BASE,
            "note":"UIA provider snapshot only. Names may be sensitive or duplicated. Match name, type, parent and automation ID; use a fresh native accessibility action. No action performed; partial/timeout is not proof a control is absent."}

def inspect_application(app_query,control_query="",kind="",*,platform=None,inventory=None,reader=None):
    if not isinstance(app_query,str) or not app_query.strip():raise ValueError("Provide the requested app name")
    if (sys.platform if platform is None else platform)!="win32":return {"status":"unsupported","controls":[],**BASE}
    try:packet=(inventory or _windows)()
    except (OSError,ValueError,RuntimeError,AttributeError):return {"status":"window_unavailable","controls":[],**BASE}
    windows=window_inventory(app_query,platform="win32",reader=lambda:packet)
    if windows["status"] not in ("ok","partial"):return {**windows,"controls":[],**BASE}
    candidates=windows["windows"]
    if windows["matched_count"]!=1 or windows["status"]=="partial":
        return {"status":"choose_window" if candidates else "window_not_found","windows":candidates,
                "inventory_status":windows["status"],"controls":[],**BASE}
    selected=candidates[0]
    if selected["minimized"] or selected.get("cloaked") is True or not selected["visible_flag"]:
        return {"status":"window_not_ready","window":selected,"controls":[],
                "next_step":"Restore the selected window using the native host action when requested, then inspect once.","native_restore_required":True,**BASE}
    return {"window":selected,**inspect_controls(selected["hwnd"],selected["pid"],control_query,kind,
            platform="win32",reader=reader,inventory=lambda:packet)}
