# RetroLinux R10.2 — roteiro de validação

R10.1 VirtualBox (1 vCPU, 1973 MiB): Linux 34,992 s, primeiro quadro ~67,193 s de uptime; criação da janela consumiu 25,624 s. Compare no mesmo hardware, com a mesma RAM, mídia e cores.

1. Compile pelo GerarISO.cmd. ISO e checksum R10.2 em dist. O padrão é zstd; caso seja necessário comparar, compile com -Compression xz. Não desligue instalações antigas sem backup.
2. Boot Live em VirtualBox e PC real. Anote a primeira tela visível e confira interface.log (boot_janela, boot_janela_borderless, boot_primeiro_quadro), desempenho.log (Xorg, Openbox, supervisor, menu), sistema.log. Repita três vezes após desligamento, compare medianas no mesmo equipamento.
3. Navegue por páginas, abra/feche Arquivos, Firefox, jogo, configurações, energia e perfil; teste mouse e controle, resoluções e tema Clássico. Confirme que a janela volta sem bordas da primeira vez.
4. Abra biblioteca com muitos jogos, enquanto indexa movimente a seleção, volte, abra outro console. F5/Y deve refletir jogos novos/removidos; página de capas não deve travar. Imagens inválidas devem exibir marcador.
5. No perfil de teste, ative Retomar jogos, desligue Hardcore. Abra o Tetris NES que já funcionou, jogue, aperte Esc, aguarde aproximadamente meio segundo, pressione Esc novamente. Confirme que retoma ao abrir. Ao voltar deve aparecer a imagem capturada; consulte emuladores.log por captura_estado_nativa ou captura_x11_proxima_saida, resultado_estado; captura_x11_foco_nao_confirmado indica janela sem PID/foco verificável. Se falhar, envie os logs. Teste também controle; captura pelo controle ainda depende de thumbnail nativa.
6. Com as artes baixadas, observe o painel principal por 25 s. As imagens alternam a cada seis segundos, pontos selecionam manualmente e reiniciam a contagem. Teste a chegada de arte automática depois do retorno de jogo.
7. Instalação, reinício, Bluetooth, Wi-Fi, ZIP/RAR, arquivos, navegador e demais funções já existentes: verificar regressões. Exporte um ZIP do diagnóstico em Configurações. Live sem persistência precisa de destino externo configurado antes da falha.
8. ZRAM é opcional: teste separadamente com parâmetro de kernel retrolinux.zram=1, verifique swapon --show. Não habilitar como padrão sem comparar custo de CPU.
9. Se menu demorar ou travar, exporte logs. O fallback do supervisor volta temporariamente ao modo de janela antigo e ao tema Clássico após falhas consecutivas, sem modificar a preferência permanente.

Validação local desta versão: testes Python, shell com mocks e sintaxe C++ com stubs SDL. Compilação/build real, primeiro quadro em X11, screenshot e desempenho real serão confirmados no Docker/VirtualBox e hardware. Nenhum desempenho medido da R10.2 ainda.
