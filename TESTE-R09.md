# Teste de aceitação R09

Base funcional R08.3 preservada. O usuário confirmou funcionamento em hardware real.

1. Compile com GerarISO.cmd. O Docker executa testes dos dois temas e cria prévias BMP em dist/<compilação>/preview.
2. No boot, confirme o tema Horizonte e compare Diagnóstico com a R08.3. Teste em VM e também no hardware antigo.
3. Percorra os sete consoles com direcional e setas. Clique nos cartões laterais: o console escolhido deve aparecer no centro; clique nele para abrir a biblioteca. Teste teclado, mouse e controle.
4. Na biblioteca vazia, confira a pasta informada. Com jogos próprios, navegue entre mais de sete ROMs e teste A/Enter, B/Esc e atualização Y/F5. Teste o botão Jogar com mouse.
5. Coloque um BMP de 24 bits de até 1024x1024 em RetroLinux/Capas/NES com o mesmo nome-base de uma ROM; atualize com F5/Y. Remova a capa e confira a ilustração genérica.
6. Em Configurações > Tema da interface, selecione Clássico, volte ao menu e verifique a grade anterior; depois selecione Horizonte. Reinicie em disco instalado ou Live persistente e confirme que a escolha foi mantida. Live sem persistência retorna ao padrão após reiniciar.
7. Teste Arquivos, Navegador, Configurações, Energia, Hardware e drivers, retomada automática já aprovada e retorno do RetroArch. Não teste desligamento em máquina com trabalho não salvo.
8. Confirme janela em resoluções 16:9 e 4:3: proporção, barras e cliques coerentes. As telas auxiliares GTK continuam operadas por teclado/mouse.
