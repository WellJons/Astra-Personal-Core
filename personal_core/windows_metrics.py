"""Read-only Windows aggregate resource measurements; no process or user data."""
import ctypes
import os
import sys
import time

class MemoryStatus(ctypes.Structure):
    _fields_=[("length",ctypes.c_uint32),("load",ctypes.c_uint32),
              ("total_phys",ctypes.c_uint64),("avail_phys",ctypes.c_uint64),
              ("total_page",ctypes.c_uint64),("avail_page",ctypes.c_uint64),
              ("total_virtual",ctypes.c_uint64),("avail_virtual",ctypes.c_uint64),
              ("avail_extended",ctypes.c_uint64)]

class FileTime(ctypes.Structure):
    _fields_=[("low",ctypes.c_uint32),("high",ctypes.c_uint32)]

class PowerStatus(ctypes.Structure):
    _fields_=[("ac",ctypes.c_ubyte),("flags",ctypes.c_ubyte),
              ("percent",ctypes.c_ubyte),("saver",ctypes.c_ubyte),
              ("life",ctypes.c_uint32),("full_life",ctypes.c_uint32)]

def cpu_percent(before,after):
    """GetSystemTimes kernel time includes idle time; do not double count."""
    idle,kernel,user=(b-a for a,b in zip(before,after))
    total=kernel+user
    if min(idle,kernel,user)<0 or total<=0 or idle>total:
        return None
    return round(100*(total-idle)/total,1)

def _ticks(ft):
    return (ft.high<<32)|ft.low

def _cpu_times(kernel):
    idle,system,user=FileTime(),FileTime(),FileTime()
    fn=kernel.GetSystemTimes
    fn.argtypes=[ctypes.POINTER(FileTime)]*3
    fn.restype=ctypes.c_int
    if not fn(ctypes.byref(idle),ctypes.byref(system),ctypes.byref(user)):
        raise OSError("GetSystemTimes failed")
    return tuple(map(_ticks,(idle,system,user)))

def _memory(kernel):
    info=MemoryStatus();info.length=ctypes.sizeof(info)
    fn=kernel.GlobalMemoryStatusEx
    fn.argtypes=[ctypes.POINTER(MemoryStatus)];fn.restype=ctypes.c_int
    if not fn(ctypes.byref(info)) or not 0<=info.avail_phys<=info.total_phys or not info.total_phys:
        raise OSError("Memory unavailable")
    return {"total_bytes":info.total_phys,"available_bytes":info.avail_phys,
            "used_bytes":info.total_phys-info.avail_phys,"load_percent":info.load}

def _power(kernel):
    info=PowerStatus()
    fn=kernel.GetSystemPowerStatus
    fn.argtypes=[ctypes.POINTER(PowerStatus)];fn.restype=ctypes.c_int
    if not fn(ctypes.byref(info)):raise OSError("Power unavailable")
    battery_present=None if info.flags==255 else not bool(info.flags&128)
    return {"ac_connected":{0:False,1:True}.get(info.ac),
            "battery_present":battery_present,
            "battery_percent":info.percent if battery_present is True and info.percent<=100 else None,
            "battery_saver":{0:False,1:True}.get(info.saver)}

def _uptime(kernel):
    fn=kernel.GetTickCount64;fn.argtypes=[];fn.restype=ctypes.c_uint64
    return {"seconds":fn()//1000}

def collect_windows_metrics(*,platform=None,kernel=None,sleep=time.sleep):
    platform=sys.platform if platform is None else platform
    if platform!="win32":return {"status":"unsupported","read_only":True}
    if kernel is None:
        try:kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        except (OSError,AttributeError):return {"status":"unavailable","read_only":True}
    result={"read_only":True,"sample_seconds":0.35,"processor_scope":"system_times_processor_group",
            "logical_cpus":os.cpu_count(),"unavailable":[]}
    for key,fn in (("memory",_memory),("power",_power),("uptime",_uptime)):
        try:result[key]=fn(kernel)
        except (OSError,AttributeError,TypeError,ValueError):result["unavailable"].append(key)
    try:
        first=_cpu_times(kernel);sleep(0.35);second=_cpu_times(kernel)
        value=cpu_percent(first,second)
        if value is None:raise ValueError("Invalid CPU sample")
        result["cpu_percent"]=value
    except (OSError,AttributeError,TypeError,ValueError):
        result["unavailable"].append("cpu")
    result["status"]="ok" if not result["unavailable"] else "unavailable" if len(result["unavailable"])==4 else "partial"
    return result
