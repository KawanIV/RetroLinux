# R11.2 — transições, resolução e tema
Base: R11.1 Final. Hardware de referência do usuário: Celeron J1800, 7823 MiB, Intel HD BYT, resolução capturada 2560×1080. Benchmark do menu: média 9,35 ms, p95 10,04 ms, máximo 12,99 ms (backend hardware no benchmark); o primeiro boot levou 22,1 s até o menu, 22,0 s na criação da janela. Não houve comparação controlada com R10.3, que foi coletado em outro ambiente.

## Testes na ISO
- Tela ultrawide, 16:9 e 4:3: fundo preenche tela, sem barras pretas e sem distorcer textos/avatares. Centro lógico permanece proporcional, sem ocupar todo o ultrawide com tiles.
- Abrir jogos, emuladores, perfis, conquistas e configurações: transição da área escolhida; confirmar via controle e mouse. ESC/B pode cancelar abertura pendente ou pular animação inicial.
- Alternar páginas Q/E ou LB/RB; navegação com realce temporário, modo completo até 60 FPS, leve até 40 FPS, máximo sem animação.
- Splash aparece quando a sessão gráfica começa (não é Plymouth/firmware), desaparece no primeiro quadro do launcher, seguido da animação de logo. Tema clássico não usa o splash. Testar recuperação em caso de atraso.
- Abrir GTK2/GTK3: resolução, Wi-Fi, Bluetooth, áudio, configurações próprias, PCManFM; estilo externo por GTK_THEME e GTK2_RC_FILES. Firefox/RetroArch/Calamares não ganham interface própria nova por esse mecanismo.
- Repetir benchmark no J1800; confirmar desempenho do PS1 e save state. Nenhum parâmetro de emulação foi modificado.

## Limites
Compilação da ISO real e teste no PC são necessários. Renderização de transições depende do tempo de quadro; 60 FPS é uma meta, não garantia. As molduras Openbox recebem tema próprio sem sobrescrever a configuração do usuário; firmware e kernel não foram substituídos.
