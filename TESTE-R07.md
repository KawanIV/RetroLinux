# R07 — roteiro de teste (VirtualBox)

Use uma VM com disco descartável, nunca o seu disco real no primeiro teste.
Gere apenas a ISO R07, com GerarISO.cmd no Windows.

1. Boot Live: cronometre até o menu. Não deve pedir login. Em Configurações > Diagnóstico,
   registre a linha Menu desenhado, o tempo de boot e a RAM. Compare com R04 sob a mesma VM.
2. Arquivos: abra, copie uma ROM autorizada, abra e extraia um ZIP, um RAR (incluindo RAR5) e um 7z. Use Voltar ao menu.
   Reabra Arquivos e confira que a janela persiste. Repita 3 vezes.
3. Navegador: faça um download autorizado, Voltar ao menu, reabra e confirme que o download
   continua. Teste a alternância Arquivos > menu > Navegador > menu.
4. Emuladores: verifique os dois núcleos por console, mude cada seletor, salve, reabra a configuração.
   Teste uma ROM de cada plataforma com os dois núcleos. Faça backup dos saves antes de trocar.
   Beetle PSX requer BIOS legítima compatível, e pode ser mais exigente que PCSX ReARMed.
5. RetroAchievements: crie/valide uma conta em retroachievements.org. Entre via Configurações >
   RetroAchievements, habilite e teste NES com FCEUmm e jogo reconhecido pelo serviço.
   Verifique login e uma conquista no RetroArch. Teste Mega Drive, Snes9x (não 2010) e Beetle PSX.
   Teste Desconectar, modo Hardcore e notificações. Não envie a senha nem o retroarch.cfg.
6. Jogue sem rede, com conquistas desativadas, e retorne ao menu.
7. Hardware: abra Hardware e drivers; confirme GPU/renderer, driver PCI/USB e microcódigo.
   Teste em computador físico Intel/AMD e adaptadores Wi-Fi antigos quando disponíveis.
   Em Bluetooth, pareie um controle, abra um jogo e verifique reconexão. Na VM, passe um
   adaptador Bluetooth USB diretamente para o convidado se necessário.
8. Calamares: em Configurações > Instalar, avance até usuário/senha. Confira se o erro de
   dicionário desapareceu e se o login automático está marcado. Use senha forte. Aguarde unpackfs: não deve apresentar erro de unsquashfs.
   Confira o disco virtual no resumo antes de confirmar; o disco escolhido pode ser apagado.
9. Após instalação, desligue a VM, retire a ISO e inicie do disco virtual. Confira se a sua
   conta entra no RetroLinux sem solicitar senha (se manteve login automático marcado).
   Reinicie novamente, teste a persistência de preferências.

Em caso de erros no build, envie build.log ou erro-docker.log. Para falha de inicialização,
envie a tela Diagnóstico ou as linhas relativas ao menu de ~/.local/state/retrolinux/session.log.
Não envie configurações com dados de conta, senha ou token.
