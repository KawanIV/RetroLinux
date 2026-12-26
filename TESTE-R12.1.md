# Validação da R12.1

1. Mova o mouse sem clicar sobre blocos, jogos e opções. O foco deve seguir o ponteiro.
2. Conecte monitor/TV: teste somente 1, somente 2, espelhar e estender. No modo estendido, Apps aparece na segunda tela. Confirme em 30 segundos por F2 ou pela opção Manter resolução; reinicie e confira a configuração gravada. Teste também a reversão automática sem confirmação.
3. Confira o ajuste de resolução do menu, sem cortar conteúdo, incluindo TV HDMI e desconexão/reconexão.
4. Conecte o Wi-Fi com senha correta e incorreta. Confira o Caps Lock, a animação, a mensagem e o estado da rede. Teste em redes 2,4 GHz e 5 GHz quando disponíveis.
5. Feche Firefox e Arquivos com Voltar: confira a animação de retorno ao bloco.
6. Abra Energia e selecione Desligar ou Reiniciar. A confirmação deve abrir com Cancelar selecionado. Cancele; confirme em outro teste. A música do menu deve parar, tocar a despedida original se os sons estiverem ativos, aparecer a animação e a mensagem apropriada. No modo máximo desempenho, a animação é dispensada. Verifique também o tema clássico e os efeitos sonoros desativados.
7. ROMs próprias: coloque arquivos descompactados .nes em roms-test/NES e/ou .n64, .z64 ou .v64 em roms-test/N64. Confirme a geração privada no compilador ou passe -PrivateTestRoms/--private-test-roms. Confira private-roms-check.txt e a biblioteca no primeiro boot. Não publique essa ISO.
8. Teste o envio de diagnóstico existente (relay R12), os emuladores e o retorno de jogos, para detectar regressões.

## Comandos

Windows: execute GerarISO.cmd. Linux: bash GerarISO.sh. Ambos requerem Docker com engine Linux. O artefato privado tem PRIVATE-TEST no nome.
