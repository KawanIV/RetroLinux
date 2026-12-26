# R12.2 — roteiro de teste

1. Gere a ISO com GerarISO.cmd (Windows) ou ./GerarISO.sh (Linux).
2. Teste os oito blocos de Configurações, navegação, retorno, seleção única,
   confirmação e persistência de preferências depois de reiniciar.
3. Confira os submenus sem Wi-Fi, Bluetooth, bateria ou segundo monitor.
4. Execute Diagnóstico > Executar diagnóstico completo. Aguarde o benchmark,
   consulte o último resultado e histórico, exporte e abra o ZIP do relatório.
5. Atualize a implantação existente do Apps Script com o arquivo
   integrations/google-apps-script/RetroLinux_R12_Relatorios.gs.
   Mantenha a mesma URL /exec; teste a disponibilidade, autorize o envio
   no RetroLinux e envie o último diagnóstico completo.
6. Confirme o recebimento do ZIP por e-mail. O envio remoto contém campos
   filtrados e não substitui o relatório local completo.
7. Teste o retorno ao menu e as funções de jogos, aplicativos e energia
   previamente existentes.

Validação local: testes Python e receptor simulado em Node.js aprovados.
Compilação C++/SDL e boot da ISO permanecem pendentes de teste no Docker.
Mais informações: tests/VALIDACAO-R12.2.md.
