# R12.3 — Testes sugeridos

Compile no Windows com GerarISO.cmd ou no Linux com bash GerarISO.sh. A
ISO Live e instalação opcional continuam no mesmo fluxo. O build Docker
executa os testes e gera as capturas SDL em dist/preview antes de gerar a ISO.

1. Início / Apps / Configurações: clicar nas setas laterais, passar o mouse
   sobre os blocos, alternar pelo teclado Q/E, Tab e PgUp/PgDn. As setas
   não devem aparecer nas telas secundárias.
2. Energia: último bloco inferior direito de Configurações. Cancelar e
   confirmar desligamento/reinício. Em modo Live, abrir instalação, conferir
   aviso e cancelar antes de particionar. A opção não aparece após instalar.
3. Notebook: volume, mudo, brilho, toque no touchpad, clique por toque.
4. Perfis: clique seleciona; Editar perfil, Alterar emblema, Estatísticas,
   Usar perfil; conferir alinhamentos, salvar/cancelar e retorno.
5. Menu rápido: F10 e botão Guide em jogo; Start+Select para perfis.
6. Data e hora: conectar à internet, verificar sincronização, desligar
   e reativar a hora automática; verificar fuso, relógio e atualização.
7. Configurações: conferir submenus integrados, seletores suspensos,
   modo atual dos monitores, rótulos em português; alternar as telas.
8. Diagnóstico: executar diagnóstico completo e verificar hardware/drivers,
   benchmark, estado de hora e histórico. Autorizar/desautorizar envio,
   testar conexão e enviar se desejar. O receptor existente não precisa
   ser reimplantado para esta versão.
9. Se ocorrer erro, envie os logs pelo diagnóstico completo ou os logs de
   compilação presentes em dist.

## Limites da validação nesta entrega

37 suítes independentes (Python, shell e JavaScript) concluíram sem falhas.
As verificações dependentes de SDL, SquashFS real e boot devem ser executadas
no ambiente Docker. O renderizador Cairo foi usado para revisão de layout
com dados de demonstração, não como captura SDL. Teclas multimídia,
touchpad, monitores e NTP exigem teste em hardware real. Não inclui ROMs
privadas; a pasta roms-test fica vazia até que o usuário forneça suas ROMs.
