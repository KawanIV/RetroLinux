"""SDL menu backend for the opt-in filtered diagnostic relay."""
import fcntl
import subprocess
import sys
import retrolinux_remote as remote
import retrolinux_diagnostic_full as full

TOGGLES={"failure":"Após falhas","benchmark":"Após diagnóstico/benchmark","unclean":"Após desligamento inesperado"}
def options(page,key):
    if page not in ("remote-diagnostic","remote-advanced"):return []
    if key=="enabled":return [("false","Desativado"),("true","Autorizar envio")]
    if key in TOGGLES:return [("true","Ativado"),("false","Desativado")]
    if key=="discard":return [("cancel","Cancelar"),("yes","Descartar pendentes")]
    if key=="send":return [("cancel","Cancelar"),("yes","Enviar último diagnóstico")]
    return []
def rows(page,row):
    if page=="remote-history":
        records=remote.read_json(remote.base()/"history.json",[])
        for x in reversed(records[-60:] if isinstance(records,list) else []):
            if isinstance(x,dict):row("",x.get("time",""),x.get("status",""),"Destino: "+str(x.get("target","")))
        if not records:row("","Nenhum envio registrado","","Os envios realizados aparecem aqui.")
        return
    c=remote.config()
    if page=="remote-diagnostic":
        if not full.latest():row("","Nenhum diagnóstico","","Volte e gere um diagnóstico completo primeiro.")
        elif not c["enabled"]:row("enabled","Autorizar envio","Autorizar","Envia somente informações técnicas filtradas para "+remote.REPORT_EMAIL+". Não envia contas, senhas, ROMs ou saves.","choice")
        else:row("send","Enviar relatório","Confirmar","Envie o diagnóstico completo mais recente.","choice")
        row("remote-history","Situação dos envios",str(remote.queue_count())+" pendente(s)","Consulte entregas ou pendências.","page")
        return
    row("enabled","Autorizar envio remoto","Autorizar envio" if c["enabled"] else "Desativado","Ao autorizar, dados técnicos filtrados serão enviados via HTTPS para "+remote.REPORT_EMAIL+". Não envia ROMs, saves ou contas. Desative a qualquer momento.","choice")
    for k,l in TOGGLES.items():
        row(k,l,"Ativado" if c[k] else "Desativado","Envio automático somente quando autorizado.","choice")
    row("test","Testar conexão","Testar","Consulta o serviço sem enviar relatório.")
    row("send" if c["enabled"] else "","Enviar agora","Confirmar" if c["enabled"] else "Autorize primeiro","Envia o último diagnóstico completo filtrado após confirmação.","choice" if c["enabled"] else "")
    row("remote-history","Histórico de envios",str(remote.queue_count())+" pendente(s)","Veja o estado de entregas e pendências. Pressione F5 para atualizar.","page")
    row("discard","Descartar fila","Confirmar","Remove apenas os relatórios pendentes. Preserva todos os relatórios locais.","choice")
    row("","Destinatário",remote.REPORT_EMAIL,"Destino fixo do projeto RetroLinux. Nenhuma senha ou token é solicitado.")
def spawn():
    subprocess.Popen([sys.executable,"/usr/local/bin/retrolinux-remote","--service"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
def act(key,value):
    c=remote.config()
    if key in ("enabled",*TOGGLES):
        if value not in ("true","false"):raise ValueError("Seleção inválida.")
        c[key]=value=="true";remote.save_config(c)
        if c["enabled"]:spawn()
        return "Preferência salva."
    if key=="test":
        try:remote.check_connections(c)
        except Exception as e:raise RuntimeError(remote.safe_error(e)) from None
        return "Serviço de relatórios disponível."
    if key in ("send","discard"):
        if value=="cancel":return ""
        if value!="yes":raise ValueError("Confirmação inválida.")
        if key=="send":
            if not c["enabled"]:raise RuntimeError("Autorize o envio primeiro.")
            if not full.latest():raise RuntimeError("Execute o diagnóstico completo antes de enviar.")
            remote.request("manual");spawn();return "Relatório solicitado; envio em segundo plano."
        remote.base().mkdir(mode=0o700,parents=True,exist_ok=True)
        with (remote.base()/"cycle.lock").open("a") as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise RuntimeError("Envio em andamento. Aguarde e tente novamente.") from None
            remote.clear_queue()
        return "Fila descartada. Os relatórios locais foram preservados."
    raise ValueError("Ação indisponível.")
