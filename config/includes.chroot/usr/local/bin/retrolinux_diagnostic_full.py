"""On-demand complete diagnostic. Bounded, read-only probes and a single benchmark."""
import datetime, json, os, platform, re, resource, runpy, shutil, subprocess, time, uuid
from pathlib import Path
import retrolinux_profiles as p
import retrolinux_log as log

HERE=Path(__file__).parent
MAX_HISTORY=15
def store():return p.base()/"diagnostic-history"
def read(path,default=""):
    try:
        with Path(path).open("r",errors="replace") as f:return f.read(65536).strip()
    except OSError:return default
def run(*args,timeout=4):
    try:
        r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,errors="replace",timeout=timeout,env={**os.environ,"LC_ALL":"C"})
        return r.stdout[:32768].strip() if r.returncode==0 else None
    except (OSError,subprocess.SubprocessError):return None
def lines(path):return read(path).splitlines()
def number(path):
    try:return int(read(path))
    except ValueError:return None
def token(v):return v if re.fullmatch(r"[A-Za-z0-9_.+-]{1,80}",v or "") else None
def driver(d):
    try:return token((d/"driver").resolve(strict=True).name)
    except OSError:return None
def metrics(path,keys):
    result={}
    for l in lines(path):
        vals=l.split()
        if len(vals)>1 and vals[0].rstrip(":") in keys:
            try:result[vals[0].rstrip(":")]=int(vals[1])
            except ValueError:pass
    return result
def pci():
    out=[]
    for d in sorted(Path("/sys/bus/pci/devices").glob("*"))[:96]:
        v,w,c=(read(d/k) for k in ("vendor","device","class"))
        if re.fullmatch("0x[0-9a-f]{4}",v,re.I) and re.fullmatch("0x[0-9a-f]{4}",w,re.I):
            out.append({"vendor":v,"device":w,"class":c if re.fullmatch("0x[0-9a-f]{6}",c,re.I) else "", "driver":driver(d)})
    return out
def usb():
    out=[]
    for d in sorted(Path("/sys/bus/usb/devices").glob("*"))[:80]:
        v,w=read(d/"idVendor"),read(d/"idProduct")
        if re.fullmatch("[0-9a-f]{4}",v,re.I) and re.fullmatch("[0-9a-f]{4}",w,re.I):
            out.append({"vendor":"0x"+v,"device":"0x"+w,"driver":driver(d)})
    return out
def pressure():
    result={}
    for k in ("cpu","memory","io"):
        data={}
        for l in lines("/proc/pressure/"+k):
            a=l.split()
            if not a:continue
            vals={}
            for name,v in re.findall(r"(avg10|avg60|avg300|total)=([0-9.]+)",l):
                try:vals[name]=float(v)
                except ValueError:pass
            if a[0] in ("some","full"):data[a[0]]=vals
        if data:result[k]=data
    return result
def temperatures():
    vals=[]
    for d in sorted(Path("/sys/class/thermal").glob("thermal_zone*"))[:32]:
        value=number(d/"temp")
        if value is not None and -20000<=value<=160000:vals.append(round(value/1000,1))
    for d in sorted(Path("/sys/class/hwmon").glob("hwmon*"))[:32]:
        for f in sorted(d.glob("temp*_input"))[:16]:
            value=number(f)
            if value is not None and -20000<=value<=160000:vals.append(round(value/1000,1))
    return vals
def log_counts():
    patterns={"oom":r"out of memory|oom-kill","gpu":r"gpu hang|gpu reset|drm.*error","storage":r"i/o error|buffer i/o","firmware":r"firmware.*(?:failed|error|missing)","thermal":r"thermal throttling|overheat","audio":r"underrun|xrun","network":r"authentication.*(?:failed|timeout)|dhcp.*(?:failed|timeout)"}
    # Do not store raw journal messages: may contain local names and credentials.
    raw=run("journalctl","-b","-p","warning","-n","300","--no-pager","-o","cat",timeout=5)
    return {k:sum(bool(re.search(v,l,re.I)) for l in raw.splitlines()) for k,v in patterns.items()} if raw is not None else None
def storage():
    usage=shutil.disk_usage(Path.home());out={"free_mib":usage.free//1048576,"total_mib":usage.total//1048576,"free_pct":round(usage.free*100/max(1,usage.total),2),"live":Path("/run/live/medium/live/filesystem.squashfs").exists(),"devices":[]}
    for d in sorted(Path("/sys/block").glob("*")):
        if not re.fullmatch(r"(sd[a-z]+|hd[a-z]+|nvme\d+n\d+|mmcblk\d+|vd[a-z]+)",d.name):continue
        n=number(d/"size");item={"type":"nvme" if d.name.startswith("nvme") else "block","size_mib":n//2048 if n is not None else None,"rotational":number(d/"queue/rotational"),"smart":"indisponível"}
        if shutil.which("smartctl") and os.access("/dev/"+d.name,os.R_OK):
            # No privilege elevation, no self-tests, no serials saved.
            try:
                r=subprocess.run(["smartctl","-H","-j","/dev/"+d.name],capture_output=True,text=True,timeout=3)
                status=json.loads(r.stdout).get("smart_status",{}).get("passed")
                if type(status)==bool:item["smart"]="ok" if status else "falha"
            except (OSError,ValueError,subprocess.SubprocessError):pass
        out["devices"].append(item)
        if len(out["devices"])>=8:break
    return out
def versions():
    out={}
    for pkg in ("retrolinux-interface","retrolinux-tools","retrolinux-resources","retrolinux-cores","retrolinux-modern","retroarch","linux-image-amd64","firefox-esr","network-manager"):
        v=run("dpkg-query","-W","-f=${Version}",pkg,timeout=2)
        if v and re.fullmatch(r"[0-9A-Za-z.+:~-]{1,100}",v):out[pkg]=v
    return out
def installer_status():
    # Only the fixed firmware/stage/result values, never raw Calamares logs
    # (which can contain paths, account names or other private data).
    out={"firmware":"uefi" if Path("/sys/firmware/efi").is_dir() else "bios"}
    for path in ("/run/retrolinux-install-status", "/var/lib/retrolinux/install-status"):
        data={}
        for line in lines(path):
            key,sep,value=line.partition("=")
            if sep and value in {"firmware":{"bios","uefi"},"stage":{"preflight","bootloader","cleanup"},"result":{"ready","failed","running","configured"}}.get(key,set()):
                data[key]=value
        if set(data)=={"firmware","stage","result"}:
            out["last_attempt"]=data
            break
    out["grub_packages"]={}
    for pkg in ("grub-pc","grub-pc-bin","grub-efi-amd64","grub-efi-amd64-bin","grub-common","grub2-common"):
        v=run("dpkg-query","-W","-f=${db:Status-Status} ${Version}",pkg,timeout=2)
        if v and re.fullmatch(r"installed [0-9A-Za-z.+:~-]{1,100}",v):
            out["grub_packages"][pkg]=v.split(" ",1)[1]
    return out

def core_revisions():
    root=Path("/usr/lib/retrolinux/cores")
    out={}
    for entry in lines(root/"SHA256SUMS")[:64]:
        pair=entry.split()
        if len(pair)==2 and re.fullmatch(r"[a-f0-9]{64}",pair[0]) and re.fullmatch(r"[A-Za-z0-9_]+_libretro\.so",pair[1]):
            out[pair[1].removesuffix(".so")]=pair[0]
    return out

def event_summary(channel):
    """Use the existing remote allowlists: never include ROM names or paths."""
    import retrolinux_remote as remote
    result=[]
    for suffix in (".1",""):
        f=log.root()/(channel+".log"+suffix)
        try:
            if f.is_symlink():continue
            with f.open("rb") as stream:
                stream.seek(max(0,stream.seek(0,2)-98304))
                data=stream.read(98304)
            for raw in data.splitlines():
                try:
                    item=remote.clean_record(channel,json.loads(raw))
                    if item:result.append(item)
                except (ValueError,TypeError):pass
        except OSError:pass
    return result[-40:]
def audio_status():
    # Only aggregate values; avoid server/user/device names and stream properties.
    raw=run("pactl","list","sinks")
    inputs=run("pactl","list","short","sink-inputs")
    result={"cards":len(list(Path("/sys/class/sound").glob("card[0-9]*"))),"server_available":raw is not None}
    if raw is not None:
        result["sink_count"]=len(re.findall(r"^Sink #\d+",raw,re.M))
        latencies=[int(v) for v in re.findall(r"Latency:\s*(\d+) usec",raw)]
        if latencies:result["sink_latency_max_us"]=max(latencies)
    if inputs is not None:result["stream_count"]=len(inputs.splitlines())
    return result

def collect(benchmark=True):
    start=time.monotonic();sections={}
    def probe(name,fn):
        try:sections[name]=fn()
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):sections[name]=None
    probe("hardware",lambda:{"architecture":platform.machine(),"kernel":platform.release(),"logical_cpus":os.cpu_count(),"cpu_model":next((x.split(":",1)[1].strip() for x in lines("/proc/cpuinfo") if x.startswith("model name")),""),"cpu_flags":next((x.split(":",1)[1].split() for x in lines("/proc/cpuinfo") if x.startswith("flags")),[])[:160],"board_vendor":read("/sys/class/dmi/id/board_vendor")[:80],"board_model":read("/sys/class/dmi/id/board_name")[:80]})
    probe("drivers",lambda:{"pci":pci(),"usb":usb(),"modules":[x.split()[0] for x in lines("/proc/modules")[:160] if token(x.split()[0])]})
    probe("memory",lambda:metrics("/proc/meminfo",{"MemTotal","MemAvailable","SwapTotal","SwapFree","Slab","SReclaimable","Committed_AS"}))
    probe("pressure",pressure)
    probe("cpu",lambda:{"counters":metrics("/proc/stat",{"ctxt","intr","processes","procs_running","procs_blocked"}),"frequency_khz":[n for d in Path("/sys/devices/system/cpu").glob("cpu[0-9]*") if (n:=number(d/"cpufreq/scaling_cur_freq")) is not None][:64],"throttle_count":sum(number(x) or 0 for x in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/thermal_throttle/core_throttle_count")),"temperatures_c":temperatures()})
    probe("vm",lambda:metrics("/proc/vmstat",{"pgfault","pgmajorfault","pswpin","pswpout","oom_kill","compact_stall","compact_fail"}))
    probe("storage",storage)
    probe("clock",lambda:{k:v for line in (run("timedatectl","show","-p","Timezone","-p","CanNTP","-p","NTP","-p","NTPSynchronized") or "").splitlines() if "=" in line for k,v in [line.split("=",1)] if k in ("Timezone","CanNTP","NTP","NTPSynchronized")})
    probe("boot",lambda:{"time":run("systemd-analyze","time"),"services":(run("systemd-analyze","blame") or "").splitlines()[:25],"critical_chain":(run("systemd-analyze","critical-chain") or "").splitlines()[:30]})
    probe("video",lambda:{"glx":{k:v.strip()[:180] for l in (run("glxinfo","-B") or "").splitlines() if ":" in l for k,v in [l.strip().split(":",1)] if k in ("direct rendering","OpenGL renderer string","OpenGL version string")},"monitors":[{"active":read(d/"status")=="connected","modes":lines(d/"modes")[:15]} for d in Path("/sys/class/drm").glob("card*-*")][:16],"vulkan_probe_available":bool(shutil.which("vulkaninfo"))})
    probe("network",lambda:[{"type":"wifi" if (d/"wireless").exists() else "ethernet","driver":driver(d/"device"),"state":read(d/"operstate"),"speed_mbps":number(d/"speed")} for d in Path("/sys/class/net").glob("*") if d.name!="lo"][:16])
    probe("peripherals",lambda:{"controllers":len(list(Path("/dev/input").glob("js*"))),"bluetooth_adapters":len(list(Path("/sys/class/bluetooth").glob("hci*"))),"audio_cards":len(list(Path("/sys/class/sound").glob("card*")))})
    probe("power",lambda:[{"type":read(d/"type"),"capacity_pct":number(d/"capacity"),"power_uw":number(d/"power_now"),"status":read(d/"status")} for d in Path("/sys/class/power_supply").glob("*")][:8])
    probe("stability",log_counts)
    probe("components",versions)
    probe("installer",installer_status)
    probe("emulators",lambda:{"core_revisions":core_revisions(),"cores":[f.stem for f in Path("/usr/lib/retrolinux/cores").glob("*_libretro.so")][:40],"modern":[name for name,f in (("PCSX2","pcsx2.AppImage"),("RPCS3","rpcs3.AppImage"),("Xenia","xenia.zip")) if (Path("/opt/retrolinux/modern")/f).is_file()]})
    probe("interface",lambda:{"recent_events":event_summary("interface")})
    probe("emulator_sessions",lambda:{"recent_events":event_summary("emuladores")})
    probe("failures",lambda:{"recent_events":event_summary("falhas")})
    probe("fragmentation",lambda:{"buddyinfo":lines("/proc/buddyinfo")[:32]})
    probe("audio",audio_status)
    probe("integrity",lambda:{pkg:("ok" if v=="" else "alterado" if v is not None else "indisponível") for pkg in ("retrolinux-interface","retrolinux-tools","retrolinux-resources") if pkg in (sections.get("components") or {}) for v in [run("dpkg","-V",pkg,timeout=8)]})
    if benchmark:
        def bench():
            m=runpy.run_path(str(HERE/"retrolinux-benchmark"))
            result=m["run"](True)
            # Avoid duplicate automatic request: queue only after full report is committed.
            return result
        probe("benchmark",bench)
    report={"schema":1,"release":"R13.6","id":uuid.uuid4().hex,"date":datetime.datetime.now().astimezone().isoformat(timespec="seconds"),"boot":log.BOOT,"seconds":round(time.monotonic()-start,2),"sections":sections}
    report["health"]=health(sections)
    store().mkdir(mode=0o700,parents=True,exist_ok=True)
    p.atomic(store()/(report["id"]+".json"),json.dumps(report,ensure_ascii=False))
    records=sorted(store().glob("*.json"),key=lambda f:f.stat().st_mtime,reverse=True)
    for f in records[MAX_HISTORY:]:f.unlink(missing_ok=True)
    if isinstance(sections.get("benchmark"),dict):
        m=runpy.run_path(str(HERE/"retrolinux-benchmark"));m["record"](sections["benchmark"])
    elif benchmark:
        # A failed benchmark is still a complete attempted collection; treat as unavailable.
        import retrolinux_remote as remote
        remote.request("benchmark")
    return report
def history():
    try:
        out=[]
        for f in sorted(store().glob("*.json"),key=lambda f:f.stat().st_mtime,reverse=True)[:MAX_HISTORY]:
            if f.is_symlink() or f.stat().st_size>512*1024:continue
            try:
                d=json.loads(f.read_text()); 
                if isinstance(d,dict) and d.get("id")==f.stem:out.append(d)
            except (OSError,ValueError):pass
        return out
    except OSError:return []
def latest():
    return next(iter(history()),None)
def health(s):
    result={}
    m=s.get("memory") or {};total=m.get("MemTotal",0);available=m.get("MemAvailable")
    result["Memória"]="Atenção: menos de 10% disponível" if total and available is not None and available/total<.1 else "Normal" if total and available is not None else "Sem leitura"
    d=s.get("storage") or {};result["Armazenamento"]="Atenção: pouco espaço ou SMART falhou" if (d.get("free_mib",1000)<512 or any(x.get("smart")=="falha" for x in d.get("devices",[]))) else "Espaço disponível" if d else "Sem leitura"
    temps=(s.get("cpu") or {}).get("temperatures_c",[]);result["Temperatura"]="Atenção: ≥ 90 °C" if temps and max(temps)>=90 else "Abaixo de 90 °C" if temps else "Sem sensor"
    b=s.get("benchmark") or {};v=b.get("ui_animation_p95_ms");result["Interface"]="P95 ≤ 16,7 ms" if isinstance(v,(int,float)) and v<=16.7 else "Atenção: P95 acima de 16,7 ms" if isinstance(v,(int,float)) else "Sem benchmark de interface"
    st=s.get("stability");result["Estabilidade"]="Avisos encontrados" if st and any(st.values()) else "Sem alertas na amostra" if st is not None else "Journal indisponível"
    dr=s.get("drivers") or {};result["Drivers"]="Dispositivos PCI para revisar" if any(not x.get("driver") and x.get("class","").startswith(("0x02","0x03","0x04","0x01")) for x in dr.get("pci",[])) else "Sem ausência detectada na amostra" if dr.get("pci") else "Sem leitura"
    return result
def rows_report(row,report):
    if not report:row("","Nenhum diagnóstico completo","","Execute o diagnóstico completo primeiro.");return
    row("","Data",report.get("date",""),"Versão "+report.get("release",""))
    for k,v in report.get("health",{}).items():row("",k,v,"Classificação baseada na amostra coletada.")
    for k,v in report.get("sections",{}).items():row("report-section:"+report["id"]+":"+k,k.replace("_"," ").capitalize(),"Abrir" if v is not None else "Indisponível","Dados coletados no último diagnóstico.","page" if v is not None else "")
def section_rows(row,value,prefix="",depth=0):
    if depth>4:return
    if isinstance(value,dict):
        for k,v in list(value.items())[:100]:section_rows(row,v,(prefix+" · " if prefix else "")+str(k),depth+1)
    elif isinstance(value,list):
        for i,v in enumerate(value[:60]):section_rows(row,v,(prefix+" · " if prefix else "")+str(i+1),depth+1)
    else:row("",prefix[:100],str(value)[:180] if value is not None else "Indisponível","Dados registrados no diagnóstico completo.")
def export():
    dest=Path.home()/"RetroLinux/Downloads";dest.mkdir(parents=True,exist_ok=True)
    target=dest/("RetroLinux-diagnostico-"+time.strftime("%Y%m%d-%H%M%S")+"-"+uuid.uuid4().hex[:6]+".zip")
    report=latest()
    if report is None:report=collect()
    import retrolinux_remote as remote
    log.export(target,"RetroLinux R13.6 — diagnóstico completo",extra={"diagnostico-completo.json":report,"historico-diagnosticos.json":history(),"relatorio.json":remote.report("manual")})
    return target

def remote_snapshot(report):
    if not report:return None
    s=report.get("sections",{});m=s.get("memory") or {};cpu=s.get("cpu") or {};d=s.get("storage") or {};per=s.get("peripherals") or {};st=s.get("stability") or {};vm=s.get("vm") or {}
    vals={"mem_total_kib":m.get("MemTotal"),"mem_available_kib":m.get("MemAvailable"),"swap_total_kib":m.get("SwapTotal"),"swap_free_kib":m.get("SwapFree"),"disk_free_mib":d.get("free_mib"),"disk_total_mib":d.get("total_mib"),"throttle_count":cpu.get("throttle_count"),"temperature_max_c":max(cpu.get("temperatures_c",[]),default=None),"controllers":per.get("controllers"),"bluetooth_adapters":per.get("bluetooth_adapters"),"audio_cards":per.get("audio_cards"),"oom_kill":vm.get("oom_kill"),"pgmajorfault":vm.get("pgmajorfault"),"context_switches":(cpu.get("counters") or {}).get("ctxt"),"interrupts":(cpu.get("counters") or {}).get("intr")}
    for k in ("oom","gpu","storage","firmware","thermal","audio","network"):vals["warning_"+k]=st.get(k)
    for k in ("cpu","memory","io"):
        for mode in ("some","full"):
            vals["psi_"+k+"_"+mode+"_avg10"]=((s.get("pressure") or {}).get(k,{}).get(mode,{}) or {}).get("avg10")
    import math
    vals={k:v for k,v in vals.items() if type(v) in (int,float) and math.isfinite(v) and abs(v)<1e15}
    devices=[]
    for kind in ("pci","usb"):
        for x in (s.get("drivers") or {}).get(kind,[])[:64]:
            if not all(re.fullmatch(r"0x[0-9a-fA-F]{4}",x.get(k,"")) for k in ("vendor","device")):continue
            devices.append({"bus":kind,"vendor":x["vendor"],"device":x["device"],"driver":token(x.get("driver")) or ""})
    # R12.2 identifies the transport extension accepted by the deployed relay.
    # The local report above carries the actual R13.6 system release.
    return {"id":report["id"],"release":"R12.2","date":report["date"],"metrics":vals,"devices":devices[:128]}

# A numeric, fixed-schema technical extension. No arbitrary strings, file
# paths, ROM names, SSIDs, serials, raw kernel messages, or account values.
TECH_FIELDS={
 "memory":("MemTotal","MemAvailable","SwapTotal","SwapFree","Slab","SReclaimable","Committed_AS"),
 "vm":("pgfault","pgmajorfault","pswpin","pswpout","oom_kill","compact_stall","compact_fail"),
 "storage":("free_mib","total_mib","free_pct"),
 "cpu":("throttle_count",),
 "peripherals":("controllers","bluetooth_adapters","audio_cards"),
 "audio":("cards","server_available","sink_count","stream_count","sink_latency_max_us"),
 "stability":("oom","gpu","storage","firmware","thermal","audio","network"),
 "hardware":("logical_cpus",),
 "video":("vulkan_probe_available",),
 "benchmark":("sha256_mib_s","memory_copy_mib_s","file_write_sync_mib_s","file_read_buffered_mib_s","ram_mib","logical_cpus","ui_fps","ui_mean_ms","ui_p95_ms","ui_max_ms","ui_animation_p95_ms","ui_animation_mean_ms","ui_animation_over_16ms","ui_compose_mean_ms","ui_transfer_mean_ms","ui_rss_kib")
}
def technical_snapshot(report):
    from retrolinux_remote import numeric
    s=report.get("sections",{});out={}
    def add(key,v):
        if numeric(v) or type(v)==bool:out[key]=v
    for group,keys in TECH_FIELDS.items():
        row=s.get(group) or {}
        if isinstance(row,dict):
            for key in keys:add(group+"."+key,row.get(key))
    for name in ("ctxt","intr","processes","procs_running","procs_blocked"):
        add("cpu."+name,(s.get("cpu") or {}).get("counters",{}).get(name))
    for name in ("frequency_khz","temperatures_c"):
        for i,v in enumerate((s.get("cpu") or {}).get(name,[])[:64]):add("cpu."+name+"."+str(i),v)
    for resource in ("cpu","memory","io"):
        for mode in ("some","full"):
            for metric in ("avg10","avg60","avg300","total"):
                add("pressure."+resource+"."+mode+"."+metric,(s.get("pressure") or {}).get(resource,{}).get(mode,{}).get(metric))
    for i,item in enumerate((s.get("storage") or {}).get("devices",[])[:8]):
        for key in ("size_mib","rotational"):add("storage.device."+str(i)+"."+key,item.get(key))
        if item.get("smart") in ("ok","falha"):add("storage.device."+str(i)+".smart_ok",item["smart"]=="ok")
    for i,item in enumerate(s.get("power") or []):
        if i>=8:break
        for key in ("capacity_pct","power_uw"):add("power."+str(i)+"."+key,item.get(key))
    for i,item in enumerate(s.get("network") or []):
        if i>=16:break
        add("network."+str(i)+".speed_mbps",item.get("speed_mbps"))
        add("network."+str(i)+".wifi",item.get("type")=="wifi")
        add("network."+str(i)+".up",item.get("state")=="up")
    for i,item in enumerate((s.get("video") or {}).get("monitors",[])[:16]):
        add("video.monitor."+str(i)+".active",item.get("active"))
        for j,mode in enumerate(item.get("modes",[])[:15]):
            m=re.fullmatch(r"(\d{2,5})x(\d{2,5})",mode)
            if m:add(f"video.monitor.{i}.mode.{j}.width",int(m[1]));add(f"video.monitor.{i}.mode.{j}.height",int(m[2]))
    return {"schema":1,"release":"R13","metrics":out,"available_sections":[k for k,v in s.items() if k in {*TECH_FIELDS,"drivers","pressure","clock","boot","network","power","components","emulators","interface","emulator_sessions","failures","fragmentation","integrity"} and v is not None]}

def lightweight_report():
    """No subprocess, disk benchmark, or privileged probe. Used for remote
    events while no game is active and a full snapshot does not exist."""
    return {"sections":{
       "memory":metrics("/proc/meminfo",set(TECH_FIELDS["memory"])),
       "vm":metrics("/proc/vmstat",set(TECH_FIELDS["vm"])),
       "pressure":pressure(),
       "cpu":{"counters":metrics("/proc/stat",{"ctxt","intr","processes","procs_running","procs_blocked"}),"temperatures_c":temperatures()},
       "hardware":{"logical_cpus":os.cpu_count()},
       "peripherals":{"controllers":len(list(Path("/dev/input").glob("js*"))),"bluetooth_adapters":len(list(Path("/sys/class/bluetooth").glob("hci*"))),"audio_cards":len(list(Path("/sys/class/sound").glob("card*")))}}}
