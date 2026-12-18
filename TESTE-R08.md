# Testes de aceitação — R08

A R07.1 foi compilada e instalada pelo usuário; Shift+Delete também funcionou.

## Energia
- Selecione Energia: os botões Cancelar, Reiniciar e Desligar devem aparecer.
- Teste por mouse, teclado e controle. Cancelar e Esc não devem desligar o computador.
- Reiniciar deve reiniciar uma VM de teste; Desligar deve encerrá-la.

## Retomar jogos
1. No sistema instalado, abra Configurações > Retomar jogos e marque a opção.
2. Abra um jogo próprio de NES, avance até um ponto identificável e saia com Esc duas vezes.
3. Abra o mesmo jogo com o mesmo núcleo: confira se retornou ao ponto anterior.
4. Desative a configuração, saia e reabra: o jogo deve inicializar normalmente.
5. Ative novamente, saia, reinicie o sistema e confira a retomada. No Live sem persistência não se espera sobreviver ao reboot.
6. Teste com Hardcore desativado. A opção não desativa Hardcore automaticamente.
7. Verifique que salvar a preferência não altera as configurações de RetroAchievements e que os saves internos continuam disponíveis.

## Sete consoles
- Confira as sete pastas em RetroLinux/Jogos e seletores em Configurações > Emuladores.
- Master System: .sms; N64: .n64/.z64/.v64; Saturn: .cue ou .chd.
- Teste os dois núcleos de cada console novo, em jogos próprios, observando áudio, vídeo, controles e retorno ao menu.
- Saturn: forneça BIOS própria quando necessária. Em jogos com .cue, mantenha os arquivos .bin juntos.
- Teste N64 e Saturn em hardware real. Não altere globalmente o driver de vídeo para corrigir apenas um núcleo; ajuste suas opções.
- O build testa ZIP/ELF e dependências dos núcleos. A R08 ainda requer compilação integral e testes em VM e hardware real.
