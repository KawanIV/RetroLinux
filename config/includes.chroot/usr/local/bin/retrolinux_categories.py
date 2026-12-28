"""Stable category hierarchy and safe, scoped defaults for the native dashboard."""
from pathlib import Path
import os
import subprocess
import retrolinux_profiles as p

CATEGORIES = {
    "category-system": [
        ("system-general","Idioma, teclado e horário","Preferências regionais e energia."),
        ("retrolinux-performance","Desempenho","Modo dos jogos, renderizador e calibração."),
        ("system-info","Informações do sistema","Versão, hardware, armazenamento e suspensão."),
        ("advanced-settings","Opções avançadas","Ajustes técnicos; mantenha os padrões se estiver tudo funcionando."),
        ("first-setup","Configuração inicial","Assistente opcional; pode ser executado a qualquer momento."),
        ("energy","Energia","Reiniciar ou desligar com confirmação."),
    ],
    "category-av": [
        ("arandr","Vídeo e monitores","Resolução, modo de exibição, rotação e frequência."),
        ("pavucontrol","Áudio","Volume, silêncio e saída padrão."),
        ("game-video","Escala dos jogos","Proporção e resolução interna do N64."),
    ],
    "category-network": [
        ("nm-connection-editor","Wi-Fi","Redes e intensidade do sinal."),
        ("ethernet","Ethernet","Estado das interfaces cabeadas."),
        ("blueman-manager","Bluetooth","Dispositivos, conexão e sinal."),
    ],
    "category-controls": [
        ("retrolinux-emulators --menu","Controles e mapeamento","Perfil USB, autodetecção e configuração avançada."),
        ("players","Jogadores e perfis","Associação de controles e troca de perfil."),
        ("controller-calibration","Calibrar analógico","Zona de ativação do controle."),
        ("controller-test","Testar controles","Botões e eixos em tempo real."),
        ("virtual-keyboard","Teclado virtual","Usado automaticamente com um controle."),
    ],
    "category-games": [
        ("retrolinux-emulators","Emuladores","Núcleos disponíveis por console."),
        ("retrolinux-resume","Retomada automática","Salvar e restaurar o estado do jogo."),
        ("retrolinux-art","Biblioteca e artes","Importação e busca de imagens."),
        ("retrolinux-achievements","RetroAchievements","Conta, conquistas e Hardcore."),
        ("save-manager","Gerenciador de saves","Estados e saves do perfil ativo."),
        ("game-bios","BIOS e compatibilidade","Consulte arquivos de firmware locais sem enviá-los."),
    ],
    "category-maintenance": [
        ("storage","Armazenamento","Espaço disponível e por categoria."),
        ("downloads","Central de downloads","Arquivos e importações pendentes."),
        ("update","Atualizações RetroLinux","Verificação e instalação de pacotes assinados."),
        ("recovery","Backup e recuperação","Cópias de segurança e modo seguro."),
        ("browser-update","Atualizar navegadores","Firefox e WebKit no sistema instalado."),
        ("system-update","Atualizar Linux","Atualizações Debian no sistema instalado."),
        ("steam-install","Steam","Instalação opcional."),
        ("install","Instalar no computador","Instalador do sistema em modo Live."),
    ],
}
LAUNCH={"browser-update","system-update","steam-install","install","energy","profiles"}
def category_rows(page,row,*,live=None,has_wifi=None,has_bt=None):
    if live is None:live=Path("/run/live/medium/live/filesystem.squashfs").exists()
    if has_wifi is None:has_wifi=any((d/"wireless").is_dir() for d in Path("/sys/class/net").glob("*"))
    if has_bt is None:has_bt=any(Path("/sys/class/bluetooth").glob("hci*"))
    for key,label,description in CATEGORIES[page]:
        if key=="install" and not live:continue
        if key in ("browser-update","system-update","steam-install") and live:
            row("",label,"Após instalar",description);continue
        if key=="nm-connection-editor" and not has_wifi:
            row("",label,"Sem adaptador","Conecte um adaptador Wi-Fi para ativar esta opção.");continue
        if key=="blueman-manager" and not has_bt:
            row("",label,"Sem adaptador","Conecte um adaptador Bluetooth para ativar esta opção.");continue
        row(key,label,"Abrir",description,"launch" if key in LAUNCH else "page")
    if page in ("category-system","category-av","category-controls","category-games"):
        row("reset-defaults","Restaurar padrões","Confirmar","Restaura apenas preferências locais da categoria; jogos, saves, perfis e contas permanecem.","choice")

def reset(page):
    base=p.base()
    if page=="category-system":
        for k,v in {"performance":"auto","menu-renderer":"software","game-mode":"false"}.items():p.atomic(base/k,v+"\n")
    elif page=="category-av":
        for k,v in {"game-display":"original","n64-resolution":"auto"}.items():p.atomic(base/k,v+"\n")
        # Current monitor and audio are not forced; preserve working hardware configuration.
    elif page=="category-controls":p.atomic(base/"controller-mode","auto\n")
    elif page=="category-games":
        for k,v in {"auto-import":"true","art-auto":"false"}.items():p.atomic(base/k,v+"\n")
    elif page=="retrolinux-personalizar":
        p.atomic(base/"ui-mode","auto\n");(p.profile()/"ui.conf").unlink(missing_ok=True)
    else:raise ValueError("Categoria sem preferências restauráveis.")

def regional_options(key):
    if key=="keyboard-layout":return [("br","Português (Brasil)"),("us","Inglês (EUA)"),("pt","Português (Portugal)"),("es","Espanhol"),("gb","Inglês (Reino Unido)")]
    if key=="language":
        r=subprocess.run(["locale","-a"],capture_output=True,text=True,timeout=4,check=True)
        return [(x,x) for x in r.stdout.splitlines() if x and x not in ("C","POSIX")][:100]
    if key=="timezone":
        r=subprocess.run(["timedatectl","list-timezones"],capture_output=True,text=True,timeout=5,check=True)
        return [(x,x) for x in r.stdout.splitlines() if x][:600]
    return []
