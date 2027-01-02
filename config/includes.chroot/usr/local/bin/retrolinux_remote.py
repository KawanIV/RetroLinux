"""Opt-in remote diagnostics. Only allowlisted, de-identified records leave the PC."""
import datetime, hashlib, json, math, os, platform, re, time, uuid
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from pathlib import Path
import retrolinux_profiles as p
import retrolinux_log as diag

MAX_REPORT=384*1024
MAX_QUEUE=20
REASONS={'failure','benchmark','unclean','manual'}
EVENTS={
 'sistema':{'menu_inicio','menu_saida','boot_espera','systemd-analyze','kernel','journalctl','wifi_connected','wifi_failed','display_changed','controller_connected','controller_disconnected'},
 'interface':{'inicio_operacao','operacao','estatistica','aplicativo_saida','janela_aplicativo','aplicativo_voltar','browser_background','jogo_importado','download_started','download_complete','download_failed','download_cancelled'},
 'desempenho':{'amostra','processo'},
 'emuladores':{'solicitacao','inicio','processo_iniciado','fim','falha_preparacao','falha_lancamento','falha_execucao','primeiro_log_video','mensagem_alerta','resultado_estado','menu_rapido_indisponivel','menu_rapido_aberto','menu_rapido_pronto','session_sample','video_metric','video_summary'},
 'falhas':{'menu_indisponivel','menu_falha','menu_sem_resposta','boot_timeout_r11','reiniciar_menu','menu_saida','menu_respondeu','tema_classico_recuperacao','historico_gravacao','emulador_indisponivel','config_retroarch_recuperada','aguardando_aplicativo_apos_falha_menu'},
 'benchmark':{'resultado'},
 'artes':{'resultado','worker_indisponivel'},
}
NUMERIC=set('player throttle_count collection_ms collection_cpu_ms gpu_engine_pct game_fps game_frame_ms display_count display_width display_height MemTotal MemAvailable SwapTotal SwapFree uptime_s seconds ms n mean_ms max_ms p95_ms returncode duration_s elapsed_ms cpu_user_s cpu_system_s max_rss_kib major_faults rss_kib peak_kib cpu_pct threads swap_kib voluntary_ctx involuntary_ctx count found session_s ram_mib logical_cpus sha256_mib_s memory_copy_mib_s file_write_sync_mib_s file_read_buffered_mib_s memavailable_mib swaptotal_mib swapfree_mib benchmark_rss_kib mem_total_mib mem_available_mib disk_free_mib max_thermal_c pgmajorfault pswpin pswpout oom_kill pgfault cpu0 cpu1 cpu2 cpu3 cpu4 cpu5 cpu6 cpu7'.split())
NUMERIC.update({'frame_budget_misses','frame_min_ms', 'disk_free_pct', 'video_callbacks', 'audio_short_writes', 'run_frames', 'audio_underrun_reports', 'game_fps_max', 'frame_max_ms', 'duplicate_callbacks', 'game_fps_1pct_low', 'fps_windows', 'audio_frames', 'game_fps_min', 'internal_width', 'internal_height', 'emulation_speed_pct', 'target_fps', 'frame_intervals', 'active_seconds', 'long_gaps'})
BOOL=set('close_requested classic standalone auto_save performance_override new_state state_found native_found screenshot previous_boot keyboard'.split())
CONSOLES={'NES','SNES','MegaDrive','MasterSystem','PS1','N64','Saturn','PS2','PS3','Xbox360'}
CATEGORICAL={
 'network_result':{'connected','authentication','dhcp','not_found','timeout','other'},'console':CONSOLES,'performance':{'auto','legacy','balanced','quality','custom'},'profile':{'auto','legacy','balanced','quality','custom'},
 'mode':{'boot','idle','child'},'app':{'files','browser','webkit','webapp'},
 'video':{'auto','gl','glcore','vulkan','sdl2','xvideo','null'},'audio':{'auto','pulse','alsa','pipewire','sdl2','null'},
 'game_display':{'original','fit','integer','stretch'},
 'error':{'OSError','RuntimeError','ValueError','FileNotFoundError','PermissionError','TimeoutExpired','CalledProcessError'},
 'reason':{'jogo_invalido_ou_ausente','binario_ausente','cpu_incompativel'},
 'ui_backend':{'hardware','software'},
 'name':{'retrolinux-menu','retroarch','firefox-esr','firefox','pcmanfm','calamares','python3','zenity','openbox','pulseaudio','pipewire','xarchiver','Xorg','X','Xwayland'},
 'governor':{'performance','powersave','ondemand','conservative','schedutil','userspace'},
}
CATEGORICAL.update({'metric_source': {'emulator_log', 'libretro_run', 'none'}, 'fps_status': {'disabled', 'available', 'standalone', 'unavailable', 'no_callbacks', 'insufficient_frames'}, 'dropped_frames_status': {'unavailable'}, 'audio_underruns_status': {'unavailable', 'reported'}, 'render_context': {'vulkan', 'gles3', 'software', 'opengl', 'd3d11', 'opengl_core', 'd3d10', 'gles2', 'd3d9', 'unknown', 'gles_version', 'd3d12'}, 'n64_renderer': {'rice', 'auto', 'core-default', 'glide64'}, 'n64_resolution': {'320x240', 'auto', 'core-default', '640x480'}})
ACTIONS={'keyboard_open','keyboard_accept','keyboard_cancel','startup','quadro','evento','abrir_aplicativo','retorno_aplicativo','biblioteca_indexar','biblioteca_atualizar','biblioteca_cache_hit','janela_app_timeout','janela_app_foco','boot_sdl','boot_ttf','boot_janela','boot_renderer','boot_primeiro_quadro','boot_menu','renderizacao','transferencia','submenu_ready','submenu_open','app_open','app_return'}
ACTIONS.add('unknown_operation')
ACTIONS.update({'controller_disconnected', 'abrir_aplicativo', 'biblioteca_indexar', 'submenu_ready', 'imagem_decodificar', 'biblioteca_cache_hit', 'evento', 'entrada_ate_quadro', 'quadro', 'boot_janela_borderless', 'janela_app_timeout', 'biblioteca_atualizar', 'submenu_request', 'keyboard_accept', 'trocar_pagina', 'perfil_carregar', 'retorno_aplicativo', 'boot_primeiro_quadro', 'keyboard_cancel', 'biblioteca_filtrar', 'apresentacao', 'keyboard_open', 'boot_janela_exibida', 'browser_background', 'aplicativo', 'janela_app_foco', 'display_changed', 'controller_connected', 'boot_entrega_loading'})
CORE_NAMES={'fceumm','quicknes','genesis_plus_gx','picodrive','snes9x2010','snes9x','pcsx_rearmed','mednafen_psx','mupen64plus_next','parallel_n64','retro64_fbconv','yabause','mednafen_saturn'}
UI_NUMERIC={'ui_mean_ms','ui_p95_ms','ui_max_ms','ui_animation_p95_ms','ui_fps','ui_frames','ui_animation_mean_ms','ui_animation_frames','ui_rss_kib','ui_compose_mean_ms','ui_transfer_mean_ms','ui_idle_frames','ui_frame_count','ui_composition_p95_ms','ui_transfer_p95_ms','ui_p50_ms','ui_p99_ms','ui_animation_over_16ms'}
def base():return p.base()/'remote-diagnostics'
def config_path():return base()/'settings.json'
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
def read_json(path,default):
    try:
        if path.is_symlink() or path.stat().st_size>2*1024*1024:return default
        return json.loads(path.read_text())
    except (OSError,ValueError):return default
def save_json(path,value):p.atomic(path,json.dumps(value,ensure_ascii=False,separators=(',',':')))
REPORT_EMAIL='relatorios.retrolinux@gmail.com'
RELAY_URL='https://script.google.com/macros/s/AKfycbzdIvTjneKrALbPtVS4xmBb98ZeStm_Iqq_qybl5D-LpnuLFt1rsLCMrazycRgG0qE/exec'
def defaults():
    return {'enabled':False,'failure':True,'benchmark':True,'unclean':True,'endpoint':RELAY_URL,'recipient':REPORT_EMAIL}
def config():
    v=read_json(config_path(),{})
    d=defaults()
    if not isinstance(v,dict):return d
    for k in ('enabled','failure','benchmark','unclean'):
        if isinstance(v.get(k),bool):d[k]=v[k]
    if v.get('endpoint')!=RELAY_URL or v.get('recipient')!=REPORT_EMAIL:
        d['enabled']=False # A different endpoint or legacy SMTP settings require fresh consent.
    return d
def validate(c):
    if c.get('endpoint')!=RELAY_URL or c.get('recipient')!=REPORT_EMAIL:raise ValueError('Destino não autorizado.')
    if not all(type(c.get(k))==bool for k in ('enabled','failure','benchmark','unclean')):raise ValueError('Preferências inválidas.')
def save_config(c):
    validate(c);base().mkdir(mode=0o700,parents=True,exist_ok=True)
    save_json(config_path(),{k:c[k] for k in defaults()});config_path().chmod(0o600)
def destinations(c):
    if c.get('endpoint')!=RELAY_URL or c.get('recipient')!=REPORT_EMAIL:return {}
    return {'relay':hashlib.sha256((RELAY_URL+'|'+REPORT_EMAIL).encode()).hexdigest()}
def device():
    f=base()/'device-id';v=p.read(f)
    if re.fullmatch('[a-f0-9]{32}',v):return v
    v=uuid.uuid4().hex;p.atomic(f,v);return v
def request(reason):
    if reason not in REASONS:return
    c=config()
    if not c['enabled'] or not destinations(c) or (reason!='manual' and not c[reason]):return
    try:p.atomic(base()/'requests'/reason,utc())
    except OSError:pass
def on_event(channel,event,fields):
    if channel=='benchmark' and event=='resultado':request('benchmark')
    elif channel=='falhas' and event not in ('menu_respondeu','config_retroarch_recuperada','aguardando_aplicativo_apos_falha_menu'):request('failure')
    elif channel=='emuladores' and (event.startswith('falha_') or event=='fim' and fields.get('returncode',0)!=0):request('failure')
def session(start):
    f=base()/'session.json'
    old=read_json(f,{})
    if start:
        if isinstance(old,dict) and old.get('boot') and old['boot']!=diag.BOOT and old.get('clean') is False:request('unclean')
        save_json(f,{'boot':diag.BOOT,'clean':False})
    else:
        if isinstance(old,dict) and old.get('boot')==diag.BOOT:save_json(f,{'boot':diag.BOOT,'clean':True})
def numeric(v):
    return type(v) in (int,float) and abs(v)<1e15 and math.isfinite(v)
def clean_record(channel,r):
    if not isinstance(r,dict) or r.get('event') not in EVENTS.get(channel,set()):return None
    out={'channel':channel,'event':r['event']}
    for k,v in r.items():
        if (k in NUMERIC|UI_NUMERIC or re.fullmatch(r'core_cpu[0-9]{1,3}',k)) and numeric(v):out[k]=v
        elif k in BOOL and type(v)==bool:out[k]=v
        elif k in CATEGORICAL and isinstance(v,str) and v in CATEGORICAL[k]:out[k]=v
        elif k in ('action','last_action','screen') and isinstance(v,str) and (v in ACTIONS or re.fullmatch('tela_[0-9]{1,2}',v)):out[k]=v
        elif k=='core' and isinstance(v,str) and v.removesuffix('_libretro') in CORE_NAMES:out[k]=v
        elif k in ('boot','launch_id') and isinstance(v,str) and re.fullmatch(r'[a-f0-9-]{32,36}',v):out[k]=v
    if channel=='desempenho':
        for k in ('threads','voluntary_ctx','involuntary_ctx','swap'):
            v=str(r.get(k,''))
            m=re.fullmatch(r'([0-9]{1,12})(?: kB)?',v)
            if m:out['swap_kib' if k=='swap' else k]=int(m[1])
        for k in ('cpu','memory','io'):
            v=r.get('psi_'+k,'')
            if isinstance(v,str):
                for n,value in re.findall(r'\b(avg10|avg60|avg300|total)=([0-9]{1,15}(?:\.[0-9]{1,5})?)\b',v):
                    out['psi_'+k+'_'+n]=float(value)
        for name,val in re.findall(r'\b(read_bytes|write_bytes|rchar|wchar):\s*([0-9]{1,15})\b',str(r.get('io',''))):
            out['io_'+name]=int(val)
    if channel=='sistema' and r['event']=='systemd-analyze':
        msg=str(r.get('message',''))
        def seconds(t):
            m=re.fullmatch(r'(?:(\d+)min\s*)?(?:(\d+(?:\.\d+)?)s)?',t.strip())
            return (int(m[1] or 0)*60+float(m[2] or 0)) if m else None
        if msg.startswith('Startup finished'):
            for value,kind in re.findall(r'((?:\d+min\s*)?\d+(?:\.\d+)?s)\s*\((kernel|userspace|firmware|loader|initrd)\)',msg):
                t=seconds(value)
                if t is not None:out[kind+'_s']=t
        elif msg.startswith('graphical.target reached after'):
            m=re.search(r'after (.+?) in userspace',msg)
            if m and seconds(m[1]) is not None:out['graphical_target_s']=seconds(m[1])
        else:
            m=re.fullmatch(r'\s*(\d+(?:\.\d+)?)(ms|s)\s+(live-config|ldconfig|console-setup|blueman-mechanism|NetworkManager|systemd-udev-trigger|systemd-journald)\.service\s*',msg)
            if m:out.update(service=m[3]+'.service',service_s=float(m[1])/(1000 if m[2]=='ms' else 1))
        if not any(k.endswith('_s') and k!='uptime_s' for k in out):return None
    if channel=='sistema' and r['event'] in ('kernel','journalctl'):
        msg=str(r.get('message','')).lower()
        for tag,words in {'memory':['out of memory','oom-kill'],'gpu':['gpu hang','gpu reset','drm error'],'storage':['i/o error','buffer i/o'],'thermal':['thermal throttling','overheat'],'usb':['usb disconnect','device descriptor']}.items():
            if any(w in msg for w in words):out['category']=tag;break
        else:return None
    if channel=='interface' and r.get('event') in ('estatistica','operacao','inicio_operacao') and 'action' not in out:out['action']='unknown_operation'
    return out
def hardware():
    out={'architecture':platform.machine(),'kernel':platform.release(),'logical_cpus':os.cpu_count() or 1}
    # CPU model is machine model, not serial/hostname. Accept commodity model syntax only.
    try:
        cpu=next(x.partition(':')[2].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name'))
        if re.fullmatch(r'[A-Za-z0-9 ()@.+_-]{1,120}',cpu):out['cpu_model']=cpu
    except (OSError,StopIteration):pass
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            k,v=line.split(':',1)
            if k in ('MemTotal','MemAvailable','SwapTotal','SwapFree'):out[k+'_kib']=int(v.split()[0])
    except (OSError,ValueError,IndexError):pass
    gpu=[]
    for path in Path('/sys/class/drm').glob('card[0-9]*'):
        v=p.read(path/'device/vendor');d=p.read(path/'device/device')
        if re.fullmatch('0x[0-9a-fA-F]{4}',v) and re.fullmatch('0x[0-9a-fA-F]{4}',d):gpu.append({'vendor':v,'device':d})
    out['gpu_pci_ids']=gpu[:4]
    return out
def report(reason):
    data={'schema':1,'release':'R12','system_release':'R13','created_utc':utc(),'reason':reason,'device_id':device(),'report_id':uuid.uuid4().hex,'hardware':hardware(),'events':[]}
    version=p.read(Path('/usr/local/share/retrolinux/version'))
    if re.fullmatch(r'0\.1\.13\.[0123456](?:\+[0-9]+)?',version):data['package_version']=version
    for channel in EVENTS:
        rows=[]
        for suffix in ('.2','.1',''):
            f=diag.root()/(channel+'.log'+suffix)
            try:
                if f.is_symlink():continue
                with f.open('rb') as stream:
                    stream.seek(max(0,stream.seek(0,2)-192*1024));raw=stream.read(192*1024)
                for line in raw.splitlines():
                    try:r=clean_record(channel,json.loads(line))
                    except (ValueError,TypeError):continue
                    if r:rows.append(r)
            except OSError:continue
        # Retain final per-session summaries even when repetitive samples flood the tail.
        if channel=='emuladores':
            final=[r for r in rows if r['event']=='video_summary'][-30:]
            ids={id(r) for r in final}
            tail=[r for r in rows[-120:] if id(r) not in ids]
            data['events'].extend(sorted(final+tail,key=lambda r:r.get('uptime_s',0)))
        else:data['events'].extend(rows[-(150 if channel=='desempenho' else 100):])
    try:
        import retrolinux_diagnostic_full as full
        current=full.latest()
        if current and current.get("release") not in ("R13","R13.1","R13.2","R13.3","R13.4","R13.5","R13.6"):current=None
        complete=full.remote_snapshot(current)
        if complete:data["complete"]=complete
        # New relay accepts this strictly allowlisted extension. Older relay
        # continues to receive the compatible basic snapshot.
        if current:data["technical"]=full.technical_snapshot(current)
        else:data["technical"]=full.technical_snapshot(full.lightweight_report())
    except (OSError,ValueError,TypeError,KeyError):pass
    # Trim only oldest rows until bounded; preserve each channel's latest entries.
    while len(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode())>MAX_REPORT and data['events']:
        data['events']=data['events'][len(data['events'])//10+1:]
    if len(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode())>MAX_REPORT:data.pop("technical",None)
    return data
def queue(reason,c):
    folder=base()/'queue';folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    if len(list(folder.glob('*.json')))>=MAX_QUEUE:raise ValueError('Fila cheia; envie ou descarte relatórios pendentes.')
    data=report(reason);targets=destinations(c)
    item={'report':data,'targets':targets,'sent':[]}
    save_json(folder/(data['report_id']+'.json'),item)
def history(message,report_id='',target=''):
    f=base()/'history.json';rows=read_json(f,[])
    if not isinstance(rows,list):rows=[]
    rows.append({'time':utc(),'report_id':report_id,'target':target,'status':message})
    save_json(f,rows[-60:])
def queue_count():return len(list((base()/'queue').glob('*.json')))
class RelayError(ValueError):
    def __init__(self,code):
        self.code=code
        super().__init__(code)

class RelayRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        # Apps Script ContentService serves its result via a one-time Google-hosted URL.
        # Follow only GET redirects to the content host, never resend POST data.
        u=urlsplit(newurl)
        try:allowed=u.scheme=='https' and u.hostname=='script.googleusercontent.com' and u.port in (None,443) and not u.username and not u.password
        except ValueError:allowed=False
        if not allowed or code not in (301,302,303):raise RelayError('deployment')
        return Request(newurl,headers={'Accept':'application/json','User-Agent':'RetroLinux-R12'},method='GET')

def relay_request(data=None):
    payload=None if data is None else json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    if payload is not None and len(payload)>MAX_REPORT:raise RelayError('too_large')
    req=Request(RELAY_URL,data=payload,method='GET' if payload is None else 'POST',
                headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'RetroLinux-R12'})
    with build_opener(RelayRedirect).open(req,timeout=20) as response:
        if response.headers.get_content_type()!='application/json':raise RelayError('deployment')
        raw=response.read(8193)
        if len(raw)>8192:raise RelayError('invalid_response')
    try:result=json.loads(raw)
    except ValueError:raise RelayError('invalid_response') from None
    if not isinstance(result,dict):raise RelayError('invalid_response')
    if result.get('ok') is not True:
        code=result.get('code')
        raise RelayError(code if code in ('busy','rate_limited','retry','invalid_request','invalid_report','too_large') else 'invalid_response')
    if data is None:
        if result.get('code')!='ready':raise RelayError('invalid_response')
    elif result.get('code') not in ('sent','duplicate') or result.get('report_id')!=data['report_id']:
        raise RelayError('invalid_response')
    return result
def send_relay(data):
    return relay_request(data)
def check_connections(c):
    validate(c);relay_request()
def safe_error(e):
    if isinstance(e,RelayError):
        return {'deployment':'Aplicativo web não publicado ou acesso restrito.',
                'rate_limited':'Limite de relatórios atingido; aguardando nova tentativa.',
                'busy':'Serviço ocupado; nova tentativa automática.',
                'retry':'Serviço indisponível; nova tentativa automática.',
                'too_large':'Relatório acima do limite.',
                'invalid_report':'Relatório recusado pelo serviço.',
                'invalid_request':'Solicitação recusada pelo serviço.'}.get(e.code,'Resposta do serviço inválida.')
    if isinstance(e,HTTPError):return 'Serviço HTTP '+str(e.code)
    if isinstance(e,ValueError):return 'Destino, configuração ou integridade inválida.'
    return 'Rede ou serviço indisponível.'
def process():
    from retrolinux_performance import game_active
    c=config()
    if not c['enabled'] or game_active():return False
    validate(c)
    # Local request markers coalesce repeated crashes; no synchronous networking in logger.
    for reason in REASONS:
        marker=base()/'requests'/reason
        if not marker.is_file():continue
        if reason!='manual' and not c[reason]:marker.unlink(missing_ok=True);continue
        last=base()/('last-'+reason)
        if reason=='failure' and last.exists() and time.time()-last.stat().st_mtime<900:marker.unlink(missing_ok=True);continue
        if queue_count()>=MAX_QUEUE:break
        queue(reason,c);p.atomic(last,utc());marker.unlink(missing_ok=True)
    targets=destinations(c);failed=False;blocked=set();attempts={'relay':0}
    for f in sorted((base()/'queue').glob('*.json'),key=lambda path:path.stat().st_mtime):
        if game_active():break
        item=read_json(f,{})
        if not isinstance(item,dict) or not isinstance(item.get('report'),dict):continue
        # Never retarget old SMTP/GitHub or a previously authorized endpoint.
        if set(item.get('targets',{}))!={'relay'}:
            history('Destino anterior desativado; log local preservado.',item['report']['report_id'],'local');f.unlink(missing_ok=True);continue
        for target,identity in item['targets'].items():
            if game_active():break
            if target in item['sent'] or target in blocked or attempts.get(target,3)>=3:continue
            if target not in targets or targets[target]!=identity:continue
            # Re-read opt-in and endpoint fingerprint just before external action.
            current=config()
            if not current['enabled'] or destinations(current).get(target)!=identity:continue
            attempts[target]+=1
            try:
                if target=='relay':send_relay(item['report'])
                else:continue
                item['sent'].append(target);save_json(f,item);history('Enviado',item['report']['report_id'],target)
            except (OSError,ValueError,URLError) as e:
                history(safe_error(e),item['report']['report_id'],target);failed=True;blocked.add(target)
        if set(item['sent'])==set(item['targets']):f.unlink(missing_ok=True)
    return failed
def clear_queue():
    for f in (base()/'queue').glob('*.json'):f.unlink(missing_ok=True)
    for f in (base()/'requests').glob('*'):
        if f.name in REASONS:f.unlink(missing_ok=True)
