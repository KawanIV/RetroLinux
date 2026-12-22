# RetroLinux R10.1 — roteiro de aceitação

Compile com GerarISO.cmd. Preserve a ISO R10 para comparação. Não use a máquina com dados importantes para testes destrutivos.

1. Inicialize no VirtualBox com a mesma configuração da R10. Verifique interface e tema clássico. Abra Configurações > Diagnóstico; confirme tempos de boot, RSS/CPU, logs e ausência de atraso perceptível.
2. Em modo Live sem persistência, monte um dispositivo de teste pelo PCManFM e selecione uma pasta nele em Diagnóstico > Destino externo. Não use o disco de instalação ou dados importantes para testes de energia.
3. Abra Tetris (USA) (Tengen) (Unl). Ative Retomar jogos. Jogue e pressione Esc duas vezes, com intervalo curto. Verifique que o estado retoma normalmente e a imagem aparece no painel. A captura fallback pode ser do primeiro Esc, não do quadro exato do estado. Teste F2/manual e controle separadamente; fallback do controle depende do RetroArch.
4. Configurações > Biblioteca e artes > Buscar artes de toda a biblioteca. Confira se aparecem imagens corretas do Tengen, não da versão Nintendo. Se não, exporte o diagnóstico para ver HTTP, rede, PNG ou identificação. Teste também com Internet desligada: a interface não deve congelar, mensagem deve indicar detalhes disponíveis no diagnóstico.
5. Abra/feche navegador, arquivos, biblioteca, configurações, perfis e emulador. Alterne a coleta detalhada. Compare RAM/CPU e tempos p95 com a R10. A medição do tempo de abertura de navegador/arquivos é realizada quando o wrapper observa a janela.
6. Sem jogos ou instalador abertos, em uma VM de teste, abra um terminal (se disponível) e use `pkill -TERM -x retrolinux-menu` uma vez para simular falha. O menu deve voltar. Repita três falhas consecutivas se quiser testar tema de recuperação. O supervisor deve registrar cada saída; não teste matando processos enquanto estados estão sendo gravados.
7. Reinicie normalmente. Reabra diagnóstico e exporte ZIP. Confira arquivos de sessão anterior. No Live sem persistência, reconecte/marque o mesmo destino externo e exporte novamente. Para falha total de energia, registros mais recentes não sincronizados podem se perder.
8. Teste hardware real, compare tempos de startup e menus, jogo com áudio/vídeo e RAM disponível. Desative coleta detalhada após a investigação.

Arquivos de logs: sistema.log, interface.log, desempenho.log, emuladores.log, falhas.log e artes.log, mais até três rotações por categoria. Exportação não inclui arquivos de configuração do RetroArch (podem conter credenciais). Nomes de jogos e hardware podem aparecer.

Limitações a validar: nenhuma rede externa ou RetroArch real executados no ambiente de preparação; thumbnail nativa pode não ser gerada no autosave e fallback depende do hotkey duplo Esc. O catálogo pode não conter a arte específica. FPS nativo não medido. Journal pode não estar acessível ao usuário. O watchdog não força o fechamento de jogos; para congelamento do próprio kernel, não há recuperação garantida por software.
