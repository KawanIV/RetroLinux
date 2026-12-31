const fs=require('fs'),vm=require('vm'),assert=require('assert');
const script=fs.readFileSync(require('path').join(__dirname,'../integrations/google-apps-script/RetroLinux_R12_Relatorios.gs'),'utf8');
let state={},received=[],quota=100,busy=false,fail=false;
const box={
  ContentService:{MimeType:{JSON:'json'},createTextOutput:contents=>({contents,setMimeType(){return this;}})},
  Utilities:{newBlob:(text,type,name)=>({text,type,name,getBytes:()=>Buffer.from(text)}),zip:(blobs,name)=>({blobs,name})},
  LockService:{getScriptLock:()=>({tryLock:()=>!busy,releaseLock(){}})},
  PropertiesService:{getScriptProperties:()=>({getProperty:k=>state[k],setProperty:(k,v)=>{state[k]=v;}})},
  MailApp:{getRemainingDailyQuota:()=>quota,sendEmail:m=>{if(fail)throw Error('fail');received.push(m);}}
};
vm.createContext(box);vm.runInContext(script,box);
const id=n=>n.toString(16).padStart(32,'0');
const report=(n,d=1)=>({schema:1,release:'R12',created_utc:'2026-12-25T20:30:00+00:00',reason:'benchmark',device_id:id(d),report_id:id(n),hardware:{architecture:'x86_64',cpu_model:'Intel Celeron',serial:'secret'},events:[{channel:'benchmark',event:'resultado',mean_ms:18,game:'test private',url:'https://bad.invalid'}],recipient:'attacker@example.org'});
function send(obj){const raw=JSON.stringify(obj);return JSON.parse(box.doPost({contentLength:Buffer.byteLength(raw),postData:{contents:raw,type:'application/json; charset=utf-8'}}).contents);}
assert.equal(JSON.parse(box.doGet().contents).code,'ready');
assert.equal(send({}).code,'invalid_report');
assert.equal(send(report(1)).code,'sent');
assert.equal(received[0].to,'relatorios.retrolinux@gmail.com');
assert.equal(received[0].attachments[0].name,'retrolinux-'+id(1)+'.zip');
const filtered=JSON.parse(received[0].attachments[0].blobs[0].text);
assert.equal(filtered.events[0].mean_ms,18);assert.equal(filtered.events[0].game,undefined);assert.equal(filtered.hardware.serial,undefined);assert.equal(filtered.recipient,undefined);
assert.equal(send(report(1)).code,'duplicate');
for(let i=2;i<=5;i++)assert.equal(send(report(i)).code,'sent');
assert.equal(send(report(6)).code,'rate_limited');
for(let i=7;i<=51;i++)assert.equal(send(report(i,i)).code,'sent');
assert.equal(received.length,50);assert.equal(send(report(52,52)).code,'rate_limited');
state={};quota=0;assert.equal(send(report(53,53)).code,'rate_limited');
quota=100;busy=true;assert.equal(send(report(53,53)).code,'busy');busy=false;fail=true;assert.equal(send(report(54)).code,'retry');
assert.equal(send({...report(55),events:Array(751).fill({})}).code,'invalid_report');
assert.equal(send({...report(56),padding:'x'.repeat(400*1024)}).code,'too_large');
// R12.2 mantém o esquema de transporte existente e adiciona o diagnóstico filtrado.
state={};fail=false;quota=100;
const recent={...report(60),complete:{id:id(600),release:'R12.2',date:'2026-12-26T14:00:00-03:00',metrics:{mem_total_kib:2048000,psi_memory_some_avg10:0.5,secret:123},devices:[{bus:'pci',vendor:'0x8086',device:'0x1234',driver:'i915',serial:'privado'},{bus:'usb',vendor:'invalid',device:'0x12ab'}],username:'private'}};
assert.equal(send(recent).code,'sent');
const last=received[received.length-1];
assert.ok(last.subject.includes('R12.2'));
const snapshot=JSON.parse(last.attachments[0].blobs[0].text).complete;
assert.equal(snapshot.id,id(600));assert.equal(snapshot.metrics.mem_total_kib,2048000);
assert.equal(snapshot.metrics.secret,undefined);assert.equal(snapshot.username,undefined);
assert.equal(snapshot.devices.length,1);assert.equal(snapshot.devices[0].driver,'i915');assert.equal(snapshot.devices[0].serial,undefined);
console.log('OK: endpoint R12/R12.2, filtro, duplicatas, cotas, destinatário fixo e falhas simulados.');
state={};quota=100;fail=false;
const expanded={...report(61),system_release:'R12.4',technical:{schema:1,release:'R12.4',metrics:{'memory.MemTotal':2048000,'cpu.temperatures_c.0':54,'network.0.wifi':true,'network.0.ssid':'secret','benchmark.ui_fps':59,'arbitrary':42},available_sections:['memory','network','secret']},events:[{channel:'emuladores',event:'session_sample',game_fps:45,gpu_engine_pct:32,game:'private'}]};
assert.equal(send(expanded).code,'sent');
const e=JSON.parse(received.at(-1).attachments[0].blobs[0].text);
assert.equal(e.technical.metrics['memory.MemTotal'],2048000);
assert.equal(e.technical.metrics['cpu.temperatures_c.0'],54);
assert.equal(e.technical.metrics['network.0.ssid'],undefined);
assert.equal(e.technical.metrics.arbitrary,undefined);
assert.equal(e.events[0].game_fps,45);assert.equal(e.events[0].game,undefined);
assert.ok(received.at(-1).subject.includes('R12.4'));
console.log('OK: extensão R12.4 e privacidade.');
state={};quota=100;fail=false;
const r126={...report(62),system_release:'R12.6',technical:{schema:1,release:'R12.6',metrics:{'memory.MemTotal':2048000},available_sections:['memory']},events:[{channel:'interface',event:'download_complete',count:1,filename:'private'},{channel:'interface',event:'operacao',action:'keyboard_open',ms:0,password:'private'}]};
assert.equal(send(r126).code,'sent');
const latest=JSON.parse(received.at(-1).attachments[0].blobs[0].text);
assert.equal(latest.system_release,'R12.6');assert.equal(latest.technical.release,'R12.6');
assert.equal(latest.events[0].filename,undefined);assert.equal(latest.events[1].password,undefined);assert.equal(latest.events[1].action,'keyboard_open');
console.log('OK: extensão R12.6 e novos eventos sem dados pessoais.');
state={};quota=100;fail=false;
const r13={...report(63),system_release:'R13',package_version:'0.1.13.0+42',events:[{channel:'emuladores',event:'video_summary',console:'N64',core:'parallel_n64_libretro',metric_source:'libretro_run',fps_status:'available',game_fps:41.25,game_fps_1pct_low:26,run_frames:400,game_fps_min:38,game_fps_max:49,render_context:'software',dropped_frames_status:'unavailable',game:'private',password:'private'}]};
assert.equal(send(r13).code,'sent');
const r13result=JSON.parse(received.at(-1).attachments[0].blobs[0].text);
assert.equal(r13result.system_release,'R13');assert.equal(r13result.package_version,'0.1.13.0+42');
assert.equal(r13result.events[0].game_fps,41.25);assert.equal(r13result.events[0].game_fps_1pct_low,26);
assert.equal(r13result.events[0].metric_source,'libretro_run');assert.equal(r13result.events[0].game,undefined);
assert.equal(r13result.events[0].password,undefined);console.log('OK: extensão R13, FPS real e privacidade.');
state={};quota=100;fail=false;
const r131={...r13,report_id:id(64),package_version:'0.1.13.1+1'};
assert.equal(send(r131).code,'sent');
assert.equal(JSON.parse(received.at(-1).attachments[0].blobs[0].text).package_version,'0.1.13.1+1');
const r132={...r13,report_id:id(65),package_version:'0.1.13.2+1'};
assert.equal(send(r132).code,'sent');
assert.equal(JSON.parse(received.at(-1).attachments[0].blobs[0].text).package_version,'0.1.13.2+1');
const r133={...r13,report_id:id(66),package_version:'0.1.13.3+1'};
assert.equal(send(r133).code,'sent');
assert.equal(JSON.parse(received.at(-1).attachments[0].blobs[0].text).package_version,'0.1.13.3+1');
if(process.argv[2]){
  state={};quota=100;fail=false;
  const captured=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
  const original=captured.events.filter(e=>e.event==='video_summary').at(-1);
  assert.ok(original&&original.game_fps>0);
  assert.equal(send(captured).code,'sent');
  const forwarded=JSON.parse(received.at(-1).attachments[0].blobs[0].text);
  const event=forwarded.events.filter(e=>e.event==='video_summary').at(-1);
  assert.equal(event.game_fps,original.game_fps);
  assert.equal(event.game_fps_1pct_low,original.game_fps_1pct_low);
  assert.equal(event.run_frames,original.run_frames);
  console.log('OK: captured native measurement survives the actual Apps Script sanitizer.');
}
