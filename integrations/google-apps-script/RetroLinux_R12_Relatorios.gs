// RetroLinux R13.6 — receptor de relatórios, compatível com R12/R12.1. Cole todo este arquivo em Código.gs.
const EVENTS = {"sistema":["wifi_connected","wifi_failed","display_changed","controller_connected","controller_disconnected","boot_espera","journalctl","kernel","menu_inicio","menu_saida","systemd-analyze"],"interface":["aplicativo_saida","aplicativo_voltar","browser_background","estatistica","inicio_operacao","janela_aplicativo","jogo_importado","download_started","download_complete","download_failed","download_cancelled","operacao"],"desempenho":["amostra","processo"],"emuladores":["session_sample","video_metric","video_summary","falha_execucao","falha_lancamento","falha_preparacao","fim","inicio","mensagem_alerta","menu_rapido_aberto","menu_rapido_indisponivel","menu_rapido_pronto","primeiro_log_video","processo_iniciado","resultado_estado","solicitacao"],"falhas":["aguardando_aplicativo_apos_falha_menu","boot_timeout_r11","config_retroarch_recuperada","emulador_indisponivel","historico_gravacao","menu_falha","menu_indisponivel","menu_respondeu","menu_saida","menu_sem_resposta","reiniciar_menu","tema_classico_recuperacao"],"benchmark":["resultado"],"artes":["resultado","worker_indisponivel"]};
const NUMERIC = ["frame_budget_misses","run_frames", "frame_intervals", "video_callbacks", "duplicate_callbacks", "long_gaps", "audio_frames", "audio_short_writes", "audio_underrun_reports", "internal_width", "internal_height", "target_fps", "frame_min_ms", "frame_max_ms", "active_seconds", "emulation_speed_pct", "game_fps_min", "game_fps_max", "fps_windows", "game_fps_1pct_low", "disk_free_pct"] .concat(["player","throttle_count","collection_ms","collection_cpu_ms","gpu_engine_pct","game_fps","game_frame_ms","display_count","display_width","display_height","MemAvailable","MemTotal","SwapFree","SwapTotal","benchmark_rss_kib","count","cpu0","cpu1","cpu2","cpu3","cpu4","cpu5","cpu6","cpu7","cpu_pct","cpu_system_s","cpu_user_s","disk_free_mib","duration_s","elapsed_ms","file_read_buffered_mib_s","file_write_sync_mib_s","firmware_s","found","graphical_target_s","initrd_s","involuntary_ctx","kernel_s","loader_s","logical_cpus","major_faults","max_ms","max_rss_kib","max_thermal_c","mean_ms","mem_available_mib","mem_total_mib","memavailable_mib","memory_copy_mib_s","ms","n","oom_kill","p95_ms","peak_kib","pgfault","pgmajorfault","pswpin","pswpout","ram_mib","returncode","rss_kib","seconds","service_s","session_s","sha256_mib_s","swap_kib","swapfree_mib","swaptotal_mib","threads","ui_animation_frames","ui_animation_mean_ms","ui_animation_over_16ms","ui_animation_p95_ms","ui_compose_mean_ms","ui_composition_p95_ms","ui_fps","ui_frame_count","ui_frames","ui_idle_frames","ui_max_ms","ui_mean_ms","ui_p50_ms","ui_p95_ms","ui_p99_ms","ui_rss_kib","ui_transfer_mean_ms","ui_transfer_p95_ms","uptime_s","userspace_s","voluntary_ctx"]);
const BOOL = ["close_requested","auto_save","classic","keyboard","native_found","new_state","performance_override","previous_boot","screenshot","standalone","state_found"];
const CATEGORICAL = {"network_result":["connected","authentication","dhcp","not_found","timeout","other"],"console":["MasterSystem","MegaDrive","N64","NES","PS1","PS2","PS3","SNES","Saturn","Xbox360"],"performance":["auto","balanced","custom","legacy","quality"],"profile":["auto","balanced","custom","legacy","quality"],"mode":["boot","child","idle"],"app":["browser","files","webapp","webkit"],"video":["auto","gl","glcore","null","sdl2","vulkan","xvideo"],"audio":["alsa","auto","null","pipewire","pulse","sdl2"],"game_display":["fit","integer","original","stretch"],"error":["CalledProcessError","FileNotFoundError","OSError","PermissionError","RuntimeError","TimeoutExpired","ValueError"],"reason":["binario_ausente","cpu_incompativel","jogo_invalido_ou_ausente"],"ui_backend":["hardware","software"],"name":["X","Xorg","Xwayland","calamares","firefox","firefox-esr","openbox","pcmanfm","pipewire","pulseaudio","python3","retroarch","retrolinux-menu","xarchiver","zenity"],"governor":["conservative","ondemand","performance","powersave","schedutil","userspace"]};
Object.assign(CATEGORICAL,{"metric_source": ["libretro_run", "none", "emulator_log"], "fps_status": ["disabled","available", "insufficient_frames", "no_callbacks", "unavailable", "standalone"], "dropped_frames_status": ["unavailable"], "audio_underruns_status": ["unavailable", "reported"], "render_context": ["software", "opengl", "gles2", "opengl_core", "gles3", "gles_version", "vulkan", "d3d11", "d3d10", "d3d12", "d3d9", "unknown"], "n64_renderer": ["auto", "core-default", "glide64", "rice"], "n64_resolution": ["auto", "core-default", "320x240", "640x480"]});
const ACTIONS = ["abrir_aplicativo", "aplicativo", "apresentacao", "biblioteca_atualizar", "biblioteca_cache_hit", "biblioteca_filtrar", "biblioteca_indexar", "boot_entrega_loading", "boot_janela_borderless", "boot_janela_exibida", "boot_primeiro_quadro", "browser_background", "controller_connected", "controller_disconnected", "display_changed", "entrada_ate_quadro", "evento", "imagem_decodificar", "janela_app_foco", "janela_app_timeout", "keyboard_accept", "keyboard_cancel", "keyboard_open", "perfil_carregar", "quadro", "retorno_aplicativo", "submenu_ready", "submenu_request", "trocar_pagina", "unknown_operation"] .concat(["submenu_ready","submenu_open","app_open","app_return","abrir_aplicativo","biblioteca_atualizar","biblioteca_cache_hit","biblioteca_indexar","boot_janela","boot_menu","boot_primeiro_quadro","boot_renderer","boot_sdl","boot_ttf","evento","janela_app_foco","janela_app_timeout","quadro","renderizacao","retorno_aplicativo","keyboard_open","keyboard_accept","keyboard_cancel","startup","transferencia"]);
const CORES = ["fceumm","genesis_plus_gx","mednafen_psx","mednafen_saturn","mupen64plus_next","parallel_n64","retro64_fbconv","pcsx_rearmed","picodrive","quicknes","snes9x","snes9x2010","yabause"];

const DESTINATARIO = 'relatorios.retrolinux@gmail.com';
const LIMITE_BYTES = 384 * 1024;
const LIMITE_DIA = 50;            // limite global, abaixo da cota pessoal do Google
const LIMITE_DISPOSITIVO = 5;      // por identificador e dia (não é autenticação)
const CHAVE_ESTADO = 'retrolinux_r12_rate_v1';

function resposta(ok, code, reportId) {
  const result = {ok: ok, code: code};
  if (reportId) result.report_id = reportId;
  return ContentService.createTextOutput(JSON.stringify(result))
    .setMimeType(ContentService.MimeType.JSON);
}

// Teste de disponibilidade: não envia e-mails nem retorna informações privadas.
function doGet() {
  return resposta(true, 'ready');
}

function isObject(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v);
}
function hex32(v) {
  return typeof v === 'string' && /^[a-f0-9]{32}$/.test(v);
}
function numberOk(v) {
  return typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < 1e15;
}
function inList(a, v) {
  return Array.isArray(a) && a.indexOf(v) !== -1;
}

// Reconstrução por lista de campos permitidos. Nunca encaminha o JSON bruto,
// texto de terceiros, URLs, anexos recebidos ou destino escolhido pelo cliente.
function sanitize(input) {
  if (!isObject(input) || input.schema !== 1 || input.release !== 'R12' ||
      !hex32(input.device_id) || !hex32(input.report_id) ||
      !inList(['failure','benchmark','unclean','manual'], input.reason) ||
      typeof input.created_utc !== 'string' ||
      !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|\+00:00)$/.test(input.created_utc) ||
      !Number.isFinite(Date.parse(input.created_utc)) ||
      !isObject(input.hardware) || !Array.isArray(input.events) ||
      input.events.length > 750) return null;

  const hw = {};
  const h = input.hardware;
  if (typeof h.architecture === 'string' && /^(x86_64|i[3-6]86|aarch64|armv[5-8]l|riscv64)$/.test(h.architecture)) hw.architecture=h.architecture;
  if (typeof h.kernel === 'string' && /^[0-9][0-9A-Za-z._+-]{0,79}$/.test(h.kernel)) hw.kernel=h.kernel;
  if (typeof h.cpu_model === 'string' && /^[A-Za-z0-9 ()@.+_-]{1,120}$/.test(h.cpu_model)) hw.cpu_model=h.cpu_model;
  for (const k of ['logical_cpus','MemTotal_kib','MemAvailable_kib','SwapTotal_kib','SwapFree_kib']) {
    if (numberOk(h[k]) && h[k]>=0) hw[k]=h[k];
  }
  hw.gpu_pci_ids = Array.isArray(h.gpu_pci_ids) ? h.gpu_pci_ids.slice(0,4)
    .filter(x => isObject(x) && typeof x.vendor==='string' && typeof x.device==='string' &&
      /^0x[0-9a-fA-F]{4}$/.test(x.vendor) && /^0x[0-9a-fA-F]{4}$/.test(x.device))
    .map(x => ({vendor:x.vendor, device:x.device})) : [];
  const events = [];
  for (const e of input.events) {
    if (!isObject(e) || !Object.prototype.hasOwnProperty.call(EVENTS,e.channel) ||
        !inList(EVENTS[e.channel],e.event)) continue;
    const out = {channel:e.channel, event:e.event};
    for (const k of Object.keys(e)) {
      const v = e[k];
      if ((inList(NUMERIC,k) || /^core_cpu\d{1,3}$/.test(k) ||
           /^psi_(cpu|memory|io)_(avg10|avg60|avg300|total)$/.test(k) ||
           /^io_(read_bytes|write_bytes|rchar|wchar)$/.test(k)) && numberOk(v)) out[k]=v;
      else if (inList(BOOL,k) && typeof v==='boolean') out[k]=v;
      else if (Object.prototype.hasOwnProperty.call(CATEGORICAL,k) && inList(CATEGORICAL[k],v)) out[k]=v;
      else if (inList(['action','last_action','screen'],k) && typeof v==='string' &&
               (inList(ACTIONS,v) || /^tela_\d{1,2}$/.test(v))) out[k]=v;
      else if (k==='core' && typeof v==='string' && inList(CORES,v.replace(/_libretro$/,''))) out[k]=v;
      else if (inList(['boot','launch_id'],k) && typeof v==='string' && /^[a-f0-9-]{32,36}$/.test(v)) out[k]=v;
      else if (k==='category' && inList(['memory','gpu','storage','thermal','usb'],v)) out[k]=v;
      else if (k==='service' && typeof v==='string' && /^(live-config|ldconfig|console-setup|blueman-mechanism|NetworkManager|systemd-udev-trigger|systemd-journald)\.service$/.test(v)) out[k]=v;
    }
    events.push(out);
  }
  const result = {schema:1, release:'R12', created_utc:input.created_utc, reason:input.reason,
    device_id:input.device_id, report_id:input.report_id, hardware:hw, events:events};
  const c=input.complete;
  if (isObject(c) && hex32(c.id) && c.release==='R12.2' && typeof c.date==='string' &&
      /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$/.test(c.date) && isObject(c.metrics)) {
    const allowed=['mem_total_kib','mem_available_kib','swap_total_kib','swap_free_kib','disk_free_mib','disk_total_mib','throttle_count','temperature_max_c','controllers','bluetooth_adapters','audio_cards','oom_kill','pgmajorfault','context_switches','interrupts','warning_oom','warning_gpu','warning_storage','warning_firmware','warning_thermal','warning_audio','warning_network'];
    const metrics={};
    for(const k of Object.keys(c.metrics)) if ((inList(allowed,k)||/^psi_(cpu|memory|io)_(some|full)_avg10$/.test(k)) && numberOk(c.metrics[k])) metrics[k]=c.metrics[k];
    const devices=Array.isArray(c.devices)?c.devices.slice(0,128).filter(d=>isObject(d)&&inList(['pci','usb'],d.bus)&&typeof d.vendor==='string'&&/^0x[0-9a-fA-F]{4}$/.test(d.vendor)&&typeof d.device==='string'&&/^0x[0-9a-fA-F]{4}$/.test(d.device)).map(d=>({bus:d.bus,vendor:d.vendor,device:d.device,driver:typeof d.driver==='string'&&/^[A-Za-z0-9_.+-]{1,80}$/.test(d.driver)?d.driver:''})):[];
    result.complete={id:c.id,release:c.release,date:c.date,metrics:metrics,devices:devices};
  }
  // R12.4 only: numeric fields with exact structural allowlists.
  if(['R12.4','R12.5','R12.6','R12.7','R13'].includes(input.system_release)) result.system_release=input.system_release;
  if(typeof input.package_version==='string' && /^0\.1\.13\.[0123456](?:\+[0-9]+)?$/.test(input.package_version)) result.package_version=input.package_version;
  const tech=input.technical;
  if(result.system_release && isObject(tech) && tech.schema===1 && tech.release===result.system_release && isObject(tech.metrics)) {
    const exact=["storage.free_pct","audio.sink_count","audio.stream_count","audio.sink_latency_max_us","memory.MemTotal", "memory.MemAvailable", "memory.SwapTotal", "memory.SwapFree", "memory.Slab", "memory.SReclaimable", "memory.Committed_AS", "vm.pgfault", "vm.pgmajorfault", "vm.pswpin", "vm.pswpout", "vm.oom_kill", "vm.compact_stall", "vm.compact_fail", "storage.free_mib", "storage.total_mib", "cpu.throttle_count", "peripherals.controllers", "peripherals.bluetooth_adapters", "peripherals.audio_cards", "audio.cards", "audio.server_available", "stability.oom", "stability.gpu", "stability.storage", "stability.firmware", "stability.thermal", "stability.audio", "stability.network", "hardware.logical_cpus", "video.vulkan_probe_available", "benchmark.sha256_mib_s", "benchmark.memory_copy_mib_s", "benchmark.file_write_sync_mib_s", "benchmark.file_read_buffered_mib_s", "benchmark.ram_mib", "benchmark.logical_cpus", "benchmark.ui_fps", "benchmark.ui_mean_ms", "benchmark.ui_p95_ms", "benchmark.ui_max_ms", "benchmark.ui_animation_p95_ms", "benchmark.ui_animation_mean_ms", "benchmark.ui_animation_over_16ms", "benchmark.ui_compose_mean_ms", "benchmark.ui_transfer_mean_ms", "benchmark.ui_rss_kib", "cpu.ctxt", "cpu.intr", "cpu.processes", "cpu.procs_running", "cpu.procs_blocked"];
    const metrics={};
    for(const k of Object.keys(tech.metrics).slice(0,1024)) {
      const v=tech.metrics[k];
      if ((exact.includes(k)||/^cpu\.(frequency_khz|temperatures_c)\.\d{1,2}$/.test(k)||
           /^pressure\.(cpu|memory|io)\.(some|full)\.(avg10|avg60|avg300|total)$/.test(k)||
           /^storage\.device\.[0-7]\.(size_mib|rotational|smart_ok)$/.test(k)||
           /^power\.[0-7]\.(capacity_pct|power_uw)$/.test(k)||
           /^network\.\d{1,2}\.(speed_mbps|wifi|up)$/.test(k)||
           /^video\.monitor\.\d{1,2}\.(active|mode\.\d{1,2}\.(width|height))$/.test(k)) &&
          (numberOk(v)||typeof v==='boolean')) metrics[k]=v;
    }
    const sections=['memory','vm','storage','cpu','peripherals','audio','stability','hardware','video','benchmark','drivers','pressure','clock','boot','network','power','components','emulators','interface','emulator_sessions','failures','fragmentation','integrity'];
    result.technical={schema:1,release:result.system_release,metrics:metrics,available_sections:Array.isArray(tech.available_sections)?tech.available_sections.filter(x=>sections.includes(x)).slice(0,32):[]};
  }
  return result;
}

function doPost(e) {
  let data, raw;
  try {
    if (!e || !e.postData || typeof e.postData.contents !== 'string' ||
        !/^application\/json(?:\s*;|$)/i.test(e.postData.type || '')) return resposta(false,'invalid_request');
    raw=e.postData.contents;
    if (e.contentLength>LIMITE_BYTES || raw.length>LIMITE_BYTES ||
        Utilities.newBlob(raw).getBytes().length>LIMITE_BYTES) return resposta(false,'too_large');
    data=sanitize(JSON.parse(raw));
    if (!data) return resposta(false,'invalid_report');
  } catch (_) { return resposta(false,'invalid_request'); }

  const lock=LockService.getScriptLock();
  if (!lock.tryLock(3000)) return resposta(false,'busy',data.report_id);
  try {
    const props=PropertiesService.getScriptProperties();
    // Chave única e tamanho limitado por LIMITE_DIA. Não armazena os relatórios.
    const day=new Date().toISOString().slice(0,10);
    let state;
    try { state=JSON.parse(props.getProperty(CHAVE_ESTADO)||'null'); }
    catch (_) { return resposta(false,'retry',data.report_id); }
    if (!state || state.day!==day) state={day:day, count:0, ids:{}, devices:{}};
    if (state.ids[data.report_id]) return resposta(true,'duplicate',data.report_id);
    if (state.count>=LIMITE_DIA || (state.devices[data.device_id]||0)>=LIMITE_DISPOSITIVO ||
        MailApp.getRemainingDailyQuota()<1) return resposta(false,'rate_limited',data.report_id);
    const report=Utilities.newBlob(JSON.stringify(data,null,2),'application/json','relatorio.json');
    const attachment=Utilities.zip([report],'retrolinux-'+data.report_id+'.zip');
    // Reserva antes de enviar: uma tentativa com resultado incerto também consome a cota interna.
    state.count++;
    state.devices[data.device_id]=(state.devices[data.device_id]||0)+1;
    props.setProperty(CHAVE_ESTADO,JSON.stringify(state));
    MailApp.sendEmail({
      to:DESTINATARIO,
      subject:'[RetroLinux '+(data.system_release||(data.complete?'R12.2':'R12'))+'] Diagnóstico — '+data.reason,
      body:'Relatório técnico recebido pelo RetroLinux.\nMotivo: '+data.reason+
        '\nID: '+data.report_id+'\nO arquivo ZIP contém o JSON de diagnóstico.',
      attachments:[attachment],
      name:'RetroLinux — Diagnósticos'
    });
    state.ids[data.report_id]=true;
    props.setProperty(CHAVE_ESTADO,JSON.stringify(state));
    return resposta(true,'sent',data.report_id);
  } catch (_) {
    return resposta(false,'retry',data.report_id);
  } finally {
    lock.releaseLock();
  }
}
