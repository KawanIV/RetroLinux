# Instalação

1. Baixe uma ISO do artefato de um build identificado. Confira o arquivo SHA-256 junto da ISO (`sha256sum -c arquivo.iso.sha256` no Linux ou verifique pelo PowerShell).
2. Grave a ISO em um pendrive com uma ferramenta confiável; confirme o dispositivo, pois a gravação apaga seu conteúdo. Alternativamente, monte como DVD em uma máquina virtual.
3. Selecione Live system no menu de boot. A sessão inicia no painel de jogos, sem login interativo no modo Live.
4. Teste hardware primeiro. Para instalar, escolha Configurações → Energia → Instalar no computador.
5. O Calamares solicita localização, teclado, particionamento e uma conta do Linux. A entrada automática pode ser selecionada. Revise a operação e faça backup antes de confirmar; opções de apagar disco eliminam dados.
6. Reinicie sem a mídia. A nova conta recebe a configuração inicial. O perfil do jogador é distinto da conta administrativa.

Modo Live não garante persistência. Copie saves e downloads para armazenamento persistente antes de reiniciar. Se o boot mostrar somente o menu Debian, selecione a entrada Live; não desative o teste QEMU para mascarar falhas.

## Instalação offline (R13.4)
A ISO inclui os pacotes GRUB e as dependências que faltam ao sistema Live,
separadamente para BIOS Legacy e UEFI x64. O instalador simula a transação
local antes do particionamento. Na instalação, o APT utiliza exclusivamente
os arquivos .deb da ISO e os pacotes já instalados; não consulta mirrors.
Os repositórios normais do Debian ficam configurados para atualizações
posteriores. O download dos pacotes ocorre somente durante a compilação
da ISO, com verificação de autenticidade pelo APT do Debian. O build valida
SHA-256 e resolução de dependências da imagem final após a limpeza do APT.

Para UEFI x64, use a configuração de firmware correspondente e uma partição
EFI FAT32 montada em /boot/efi, seguindo o assistente de particionamento.
BIOS Legacy com GPT pode precisar de uma partição bios_grub; o Calamares
é responsável pelo particionamento/bootloader. Não altere o modo do firmware
entre a instalação e o primeiro boot. Secure Boot e UEFI de 32 bits não
estão validados nesta revisão. Consulte TESTE-R13.4.md antes de usar disco real.

### Correção do APT
A R13.2 passava --no-download ao APT mesmo usando caminhos explícitos
de arquivos .deb. Essa opção impedia a etapa interna que determina os
caminhos absolutos, causando erro 100 durante a instalação real, apesar
de a simulação ser bem-sucedida. A R13.3 mantém fontes/listas vazias,
permite a aquisição local e verifica as URIs antes de instalar. A suíte
de testes executa uma transação real de APT/dpkg em raízes isoladas,
com arquivos sintéticos, inclusive uma dependência chamada ucf.


### Limpeza dos componentes Live (R13.4)
O módulo genérico de pacotes do Calamares solicitava a remoção de pacotes
opcionais ausentes, o que pode retornar código 100 quando os índices do APT
não estão presentes. A revisão usa uma lista explícita de pacotes Live e
consulta o status do dpkg para selecionar somente aqueles presentes.
A simulação rejeita instalações e remoções de pacotes fora da lista.
Após a remoção no destino montado pelo Calamares, o instalador atualiza
initramfs e valida novamente a configuração do GRUB. O modo Live não é alterado.

Se uma nova instalação falhar, antes de reiniciar guarde o log do Calamares
(`sudo find /var/log /root/.cache/calamares ~/.cache/calamares -type f -iname '*calamares*' -print 2>/dev/null`),
e o estado em `/run/retrolinux-install-status`. Não publique dados
pessoais que possam constar no log.
