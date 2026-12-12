"""Small explicitly authorized UIA sequences within one foreground window."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from .desktop_windows import _windows

MAX_STEPS=10
BASE={"global_keyboard_input":False,"clipboard_used":False,"automatic_retry":False,"rollback":False}
TYPES={"Button","Hyperlink","Edit","TabItem","MenuItem","ListItem","Text"}
REGIONS={"top","middle","bottom"}
STEP_STATUS={"invoke":"invoked_unverified","wait_for":"observed","set_text":"verified","expect_value":"verified"}
SCRIPT=r'''
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
$results=[System.Collections.Generic.List[object]]::new()
$attempted=$false
$index=0
try {
    Add-Type -AssemblyName UIAutomationClient
    Add-Type -AssemblyName UIAutomationTypes
    Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public static class PCForeground { [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); }'
    $req=ConvertFrom-Json -InputObject ([Console]::In.ReadToEnd())
    $handle=[IntPtr]([Int64]$req.hwnd)
    $clock=[Diagnostics.Stopwatch]::StartNew()
    function Finish([string]$status) {
        @{status=$status;steps=@($results.ToArray());failed_index=$(if($status -eq 'completed'){$null}else{$index});attempted_current=$attempted}|ConvertTo-Json -Compress -Depth 6
    }
    function InScope($element,$root,[string]$ancestorName) {
        $walker=[System.Windows.Automation.TreeWalker]::RawViewWalker
        $node=$element;$ancestorMatched=[string]::IsNullOrEmpty($ancestorName)
        for($j=0;$j -lt 50 -and $null -ne $node;$j++){
            if($node.Current.IsPassword){return $false}
            if($j -gt 0 -and $node.Current.Name -ceq $ancestorName){$ancestorMatched=$true}
            if([System.Windows.Automation.Automation]::Compare($node,$root)){return $ancestorMatched}
            $node=$walker.GetParent($node)
        }
        return $false
    }
    function InRegion($element,$root,[string]$region) {
        if ([string]::IsNullOrEmpty($region)){return $true}
        $r=$root.Current.BoundingRectangle;$e=$element.Current.BoundingRectangle
        if($r.IsEmpty -or $e.IsEmpty -or $r.Width -le 0 -or $r.Height -le 0 -or $e.Width -le 0 -or $e.Height -le 0){return $false}
        $x=$e.Left+$e.Width/2;$y=$e.Top+$e.Height/2
        if($x -lt $r.Left -or $x -ge $r.Right -or $y -lt $r.Top -or $y -ge $r.Bottom){return $false}
        $rel=($y-$r.Top)/$r.Height
        $actual=if($rel -lt (1.0/3)){'top'}elseif($rel -lt (2.0/3)){'middle'}else{'bottom'}
        return ($actual -ceq $region)
    }
    function ExpectedValue($element,[string]$value) {
        $p=$null
        if(-not $element.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$p)){return 'value_pattern_unavailable'}
        if([string]::Equals($p.Current.Value,$value,[StringComparison]::Ordinal)){return 'verified'}
        return 'value_mismatch'
    }
    foreach($step in $req.steps) {
        $attempted=$false
        $deadline=[Math]::Min(8000,$clock.ElapsedMilliseconds + 1200)
        $element=$null
        $valueStatus='element_not_found'
        do {
            if([PCForeground]::GetForegroundWindow() -ne $handle){Finish 'target_not_foreground';exit 0}
            $root=[System.Windows.Automation.AutomationElement]::FromHandle($handle)
            if($null -eq $root -or $root.Current.ProcessId -ne [int]$req.pid){Finish 'stale_window';exit 0}
            $condition=[System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty,[string]$step.name)
            $all=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$condition)
            if($all.Count -gt 100){Finish 'ambiguous_element';exit 0}
            $matches=[System.Collections.Generic.List[object]]::new()
            foreach($candidate in $all){
                $c=$candidate.Current
                if(($c.ControlType.ProgrammaticName -replace '^ControlType\.','') -cne $step.kind -or $c.IsPassword -or $c.IsOffscreen -or -not $c.IsEnabled){continue}
                if($step.automation_id -and $c.AutomationId -cne $step.automation_id){continue}
                if((InScope $candidate $root ([string]$step.parent_name)) -and (InRegion $candidate $root ([string]$step.region))){$matches.Add($candidate)}
            }
            if($matches.Count -gt 1){Finish 'ambiguous_element';exit 0}
            if($matches.Count -eq 1){
                if($step.action -eq 'expect_value'){
                    $valueStatus=ExpectedValue $matches[0] ([string]$step.text)
                    if($valueStatus -eq 'value_pattern_unavailable'){Finish $valueStatus;exit 0}
                    if($valueStatus -eq 'verified'){$element=$matches[0];break}
                } else {$element=$matches[0];break}
            }
            if($step.action -notin @('wait_for','expect_value')){break}
            Start-Sleep -Milliseconds 120
        } while($clock.ElapsedMilliseconds -lt $deadline)
        if($null -eq $element){Finish $valueStatus;exit 0}
        if($clock.ElapsedMilliseconds -gt 8000){Finish 'time_budget';exit 0}
        if([PCForeground]::GetForegroundWindow() -ne $handle -or -not (InScope $element $root ([string]$step.parent_name)) -or -not (InRegion $element $root ([string]$step.region))){Finish 'target_changed';exit 0}
        $cur=$element.Current
        if($cur.IsPassword -or $cur.IsOffscreen -or -not $cur.IsEnabled -or $cur.Name -cne $step.name -or
            ($cur.ControlType.ProgrammaticName -replace '^ControlType\.','') -cne $step.kind -or
            ($step.automation_id -and $cur.AutomationId -cne $step.automation_id)){Finish 'element_changed';exit 0}
        if($step.action -eq 'wait_for'){
            $results.Add(@{index=$index;action=$step.action;status='observed'})
        } elseif($step.action -eq 'expect_value'){
            $check=ExpectedValue $element ([string]$step.text)
            if($check -ne 'verified'){Finish $check;exit 0}
            $results.Add(@{index=$index;action=$step.action;status='verified'})
        } elseif($step.action -eq 'set_text'){
            $pattern=$null
            if(-not $element.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$pattern) -or $pattern.Current.IsReadOnly){Finish 'value_pattern_unavailable';exit 0}
            $attempted=$true
            $pattern.SetValue([string]$step.text)
            if(-not [string]::Equals($pattern.Current.Value,[string]$step.text,[StringComparison]::Ordinal)){Finish 'value_mismatch';exit 0}
            $results.Add(@{index=$index;action=$step.action;status='verified'})
        } elseif($step.action -eq 'invoke'){
            $pattern=$null
            if(-not $element.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern,[ref]$pattern)){Finish 'invoke_pattern_unavailable';exit 0}
            $attempted=$true
            $pattern.Invoke()
            $results.Add(@{index=$index;action=$step.action;status='invoked_unverified'})
        } else {Finish 'invalid_step';exit 0}
        $index++
        $attempted=$false
    }
    Finish 'completed'
} catch {
    Finish $(if($attempted){'outcome_unknown'}else{'unavailable'})
}
'''
def parse_steps(value):
    if not isinstance(value,str) or len(value)>12000:raise ValueError("Invalid steps")
    steps=json.loads(value)
    if not isinstance(steps,list) or not 1<=len(steps)<=MAX_STEPS:raise ValueError("Expected 1-10 steps")
    for step in steps:
        if not isinstance(step,dict) or set(step)-{"action","kind","name","automation_id","parent_name","region","text"}:raise ValueError("Invalid step")
        action=step.get("action");kind=step.get("kind")
        if action not in STEP_STATUS or kind not in TYPES:raise ValueError("Unsupported action or kind")
        for key in ("name","automation_id","parent_name"):
            v=step.get(key,"")
            if not isinstance(v,str) or len(v)>160 or any(ord(c)<32 or ord(c)==127 for c in v) or (key=="name" and not v.strip()):
                raise ValueError("Exact element name required")
        if not isinstance(step.get("region",""),str) or step.get("region","") not in ("",*REGIONS):raise ValueError("Invalid relative region")
        if action in ("set_text","expect_value"):
            v=step.get("text")
            if kind!="Edit" or not isinstance(v,str) or len(v)>500 or any(ord(c)<32 or ord(c)==127 for c in v):raise ValueError("Invalid literal Edit text")
        elif "text" in step:raise ValueError("Unexpected text")
        if action=="invoke" and kind not in ("Button","Hyperlink","MenuItem","TabItem","ListItem"):raise ValueError("Unsupported invoke kind")
    return steps

def _execute(req):
    exe=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    if not exe.is_file():return {"status":"helper_unavailable","steps":[],"attempted_current":False}
    encoded=base64.b64encode(SCRIPT.encode("utf-16-le")).decode("ascii")
    try:
        p=subprocess.run([str(exe),"-NoLogo","-NoProfile","-NonInteractive","-Mta","-EncodedCommand",encoded],
                         input=json.dumps(req,ensure_ascii=True).encode("ascii"),capture_output=True,timeout=12,
                         creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),shell=False)
        if p.returncode or len(p.stdout)>16384:raise ValueError("Invalid helper response")
        return json.loads(p.stdout.decode("utf-8-sig"))
    except (subprocess.TimeoutExpired,OSError,ValueError,UnicodeError):
        return {"status":"outcome_unknown","steps":[],"attempted_current":None}

def run_batch(hwnd,pid,steps_json,confirmed=False,*,allow_text=False,platform=None,inventory=None,executor=None):
    if confirmed is not True:return {**BASE,"status":"explicit_request_required","steps":[]}
    if not isinstance(hwnd,str) or not re.fullmatch(r"[1-9][0-9]{0,18}",hwnd) or int(hwnd)>2**63-1 or type(pid) is not int or not 1<=pid<=2**31-1:
        raise ValueError("Invalid window identity")
    steps=parse_steps(steps_json)
    if any(s["action"] in ("set_text","expect_value") for s in steps) and allow_text is not True:
        return {**BASE,"status":"text_entry_disabled","steps":[]}
    if (sys.platform if platform is None else platform)!="win32":return {**BASE,"status":"unsupported","steps":[]}
    packet=(inventory or _windows)()
    selected=next((x for x in packet["rows"] if x["hwnd"]==hwnd and x["pid"]==pid),None)
    if not selected or not selected.get("foreground") or selected.get("minimized") or selected.get("cloaked") is True or not selected.get("visible_flag"):
        return {**BASE,"status":"target_not_foreground","steps":[]}
    result=(executor or _execute)({"hwnd":hwnd,"pid":pid,"steps":steps})
    if not isinstance(result,dict) or not isinstance(result.get("steps"),list):
        result={"status":"outcome_unknown","steps":[],"attempted_current":None}
    done=[]
    for i,entry in enumerate(result["steps"][:len(steps)]):
        if not isinstance(entry,dict) or entry.get("index")!=i or entry.get("action")!=steps[i]["action"] or entry.get("status")!=STEP_STATUS[steps[i]["action"]]:break
        done.append({"index":i,"action":entry["action"],"status":entry["status"]})
    status=result.get("status","outcome_unknown")
    if status=="completed" and len(done)!=len(steps):status="outcome_unknown"
    final_check=(status=="completed" and done[-1]["action"] in ("wait_for","expect_value","set_text")) if done else False
    return {**BASE,"status":status,"steps":done,"completed_steps":len(done),"total_steps":len(steps),
            "final_condition_observed":final_check,"application_outcome_verified":False,
            "attempted_current":result.get("attempted_current"),"failed_index":result.get("failed_index"),
            "note":"Invoke reports a provider call, not the final app outcome. Verify requested result with the native UI or media session. Stop on failure or uncertainty; no automatic replay or rollback."}
