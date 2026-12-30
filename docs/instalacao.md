# Instalação

1. Baixe uma ISO do artefato de um build identificado. Confira o arquivo SHA-256 junto da ISO (`sha256sum -c arquivo.iso.sha256` no Linux ou verifique pelo PowerShell).
2. Grave a ISO em um pendrive com uma ferramenta confiável; confirme o dispositivo, pois a gravação apaga seu conteúdo. Alternativamente, monte como DVD em uma máquina virtual.
3. Selecione Live system no menu de boot. A sessão inicia no painel de jogos, sem login interativo no modo Live.
4. Teste hardware primeiro. Para instalar, escolha Configurações → Energia → Instalar no computador.
5. O Calamares solicita localização, teclado, particionamento e uma conta do Linux. A entrada automática pode ser selecionada. Revise a operação e faça backup antes de confirmar; opções de apagar disco eliminam dados.
6. Reinicie sem a mídia. A nova conta recebe a configuração inicial. O perfil do jogador é distinto da conta administrativa.

Modo Live não garante persistência. Copie saves e downloads para armazenamento persistente antes de reiniciar. Se o boot mostrar somente o menu Debian, selecione a entrada Live; não desative o teste QEMU para mascarar falhas.
