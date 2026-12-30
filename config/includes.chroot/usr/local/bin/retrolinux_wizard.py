"""Installed first-run assistant. No network call during page generation."""
import json
from pathlib import Path
import retrolinux_profiles as p

TITLES = (
    "Bem-vindo ao RetroLinux", "Idioma e região", "Sua tela", "Áudio",
    "Seus controles", "Conexão com a internet", "Crie seu perfil",
    "Personalize seu perfil", "Suas conquistas", "Desempenho",
    "Experiência de jogo", "Privacidade", "Primeiros passos", "Tudo pronto!"
)
LAST = len(TITLES)

def stage():
    if not p.first_run_pending():
        return 0
    value = p.read(p.base()/"first-run-pending", "1")
    try: return max(1, min(LAST, int(value)))
    except ValueError: return 1

def set_stage(n):
    if not stage() or not 1 <= n <= LAST:
        raise ValueError("Etapa indisponível.")
    p.atomic(p.base()/"first-run-pending",str(n)+"\n")

def name():
    return p.read(p.profile()/"name", "Jogador") or "Jogador"

def options(k):
    if k == "wizard-resume":
        return [("false","Desativar"),("true","Ativar")]
    if k == "wizard-privacy":
        return [("false","Não autorizar"),("true","Autorizar")]
    return []

def rows(row):
    n = stage()
    if not n:
        row("","Perfil pronto","","Abrindo o menu principal.","welcome-done")
        return
    title = f"Tudo pronto, {name()}!" if n == LAST else TITLES[n-1]
    row("",title,str(n),"","wizard-meta")
    def page(key,label,desc,value="Abrir"):
        row(key,label,value,desc,"page")
    def link(key,label,desc,value="Abrir"):
        row(key,label,value,desc,"launch")
    next_label = "Continuar"
    next_desc = "Avançar para a próxima etapa. Você poderá alterar as preferências depois."
    if n == 1:
        next_label = "Vamos começar"
        next_desc = "Transforme seu computador em uma central de jogos. Vamos preparar os controles, a tela e seu perfil. Não é necessário criar uma conta online."
    elif n == 2:
        page("system-general","Idioma, teclado e horário","Ajuste o idioma dos programas, o layout do teclado e o fuso horário. A interface própria permanece em português nesta versão.")
    elif n == 3:
        page("arandr","Configurar monitores","Escolha resolução e disposição. As alterações de vídeo exigem confirmação; podem ser revertidas.")
    elif n == 4:
        page("pavucontrol","Saída de áudio e volume","Escolha alto-falantes, fones ou HDMI e ajuste o volume.")
        link("wizard-audio-test","Testar áudio","Toca o som original de seleção do menu, sem abrir outro programa.","Ouvir")
    elif n == 5:
        page("controller-test","Testar controles","Veja os botões e eixos em tempo real. Conecte um controle USB ou Bluetooth.")
        page("players","Jogadores","Veja os jogadores conectados e suas associações.")
        page("blueman-manager","Bluetooth","Conecte controles Bluetooth, se o adaptador estiver disponível.")
    elif n == 6:
        page("nm-connection-editor","Rede Wi-Fi","Atualize as redes, selecione uma rede e digite a senha.")
        page("ethernet","Rede cabeada","Confira a conexão Ethernet.")
        next_label = "Continuar (rede opcional)"
        next_desc = "A conexão é opcional. Você pode configurar a rede depois; os jogos locais funcionam offline."
    elif n == 7:
        row("wizard-name","Nome do jogador",name(),"Seu progresso, saves do RetroArch, favoritos e preferências são separados por perfil local. Não é uma conta do Linux.","text")
        next_desc = "Mantenha o nome exibido ou personalize-o antes de continuar. O primeiro perfil preserva os dados já existentes."
    elif n == 8:
        link("wizard-emblem","Escolher emblema","Escolha uma das 64 imagens e confirme para salvar no seu perfil.","Galeria")
        next_desc = "Use o emblema atual ou escolha outro. Você pode mudar a imagem a qualquer momento."
    elif n == 9:
        from retrolinux_ra import connected
        linked=connected(p.active())
        page("retrolinux-achievements","Entrar no RetroAchievements","Use usuário e senha. Não é necessário configurar uma chave de API.","Conectado" if linked else "Não conectado")
        link("wizard-register","Criar conta","Abre a página oficial de cadastro no Firefox. Volte aqui para entrar na conta.")
        next_label = "Continuar" if linked else "Agora não"
        next_desc = "As conquistas online são opcionais; você pode conectar sua conta depois."
    elif n == 10:
        recommended = "Automático"
        try:
            hw=json.loads(p.read(Path("/var/lib/retrolinux/hardware.json"),"{}"))
            recommended={"legacy":"Hardware antigo","balanced":"Equilibrado"}.get(hw.get("recommendation"),"Automático")
        except (ValueError,AttributeError): pass
        row("","Recomendação detectada",recommended,"O sistema usa configuração conservadora. Não executa um benchmark pesado nesta etapa.","info")
        page("retrolinux-performance","Ajustar desempenho","Veja o modo do sistema, renderizador e parâmetros de emulação. Mantenha Automático se não tiver certeza.")
        next_desc = "Continuar com o modo atual. Você poderá medir o desempenho em Diagnóstico."
    elif n == 11:
        c=p.settings(p.retroarch_config())
        enabled=c.get("savestate_auto_save")=="true" and c.get("savestate_auto_load")=="true"
        row("wizard-resume","Retomar automaticamente","Ativado" if enabled else "Desativado","Salva e retoma a sessão RetroArch ao sair normalmente. Depende do núcleo; não se aplica ao Hardcore.","choice")
    elif n == 12:
        import retrolinux_remote as remote
        row("wizard-privacy","Envio de diagnósticos","Ativado" if remote.config()["enabled"] else "Desativado","Opcional. Autoriza envio técnico filtrado após falhas, diagnósticos e desligamento inesperado. Não inclui senhas, tokens, ROMs ou saves.","choice")
        next_desc = "Manter a escolha exibida. O diagnóstico local continua disponível sem autorizar o envio."
    elif n == 13:
        row("","Importar jogos","Arquivos e downloads","Coloque arquivos de jogos autorizados na biblioteca ou nos Downloads. O importador tenta reconhecer o console.","info")
        row("","Durante o jogo","F10 / Start + Select","Abre o menu rápido em jogos RetroArch compatíveis. A saída pede confirmação.","info")
        row("","Organizar sua biblioteca","Jogos e emuladores","Veja os jogos por lista ou capas; filtre por console e consulte suas conquistas.","info")
        next_label = "Entendi"
    elif n == LAST:
        next_label = "Começar a jogar"
        next_desc = "Concluir a configuração e abrir o menu principal. Esta tela não voltará a aparecer automaticamente."
    row("wizard-next",next_label,"",next_desc)
    if n > 1:row("wizard-back","Etapa anterior","","Voltar sem perder as preferências já salvas.")

def act(k,v,apply_resume):
    n=stage()
    if not n:raise ValueError("A configuração inicial não está disponível.")
    if k=="wizard-next":
        if n==LAST:p.complete_first_run()
        else:set_stage(n+1)
    elif k=="wizard-back":
        if n>1:set_stage(n-1)
    elif k=="wizard-name" and n==7:p.name_first_profile(v)
    elif k=="wizard-resume" and n==11:
        if v not in ("true","false"):raise ValueError("Escolha inválida.")
        apply_resume(v)
    elif k=="wizard-privacy" and n==12:
        if v not in ("true","false"):raise ValueError("Escolha inválida.")
        import retrolinux_remote_menu as remote
        remote.act("enabled",v)
    else:raise ValueError("Ação indisponível nesta etapa.")
