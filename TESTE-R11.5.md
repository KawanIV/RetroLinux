# R11.5 — roteiro de validação em hardware real

Não confundir os testes de lançamento simulados com emulação real.

1. Abra os seletores de resolução, desempenho, emuladores, áudio, personalização e opções por jogo. Esc/B cancela, Enter/A confirma, clique fora cancela.
2. Teste a seleção por mouse/teclado/controle. Verifique o marcador da opção vigente e os itens fora da janela.
3. Teste a abertura de Arquivos, Firefox e WebKit. No modo borderless o cartão de abertura aguarda o foco da janela externa (limite de 15 s). Aplicativos de terceiros e fullscreen podem se sobrepor sem permitir animação final.
4. Teste transições internas, fóco dos mosaicos e estabilidade em 2560×1080, 1920×1080 e 1280×720. Compare composição e transferência no benchmark. Não é necessário mudar a resolução dos jogos.
5. Teste Start+Select / F10 no RetroArch. Menu rápido ativado por padrão em perfis novos; quem desativou explicitamente pode ativar na personalização. Verifique que B/Esc retoma e Esc duas vezes ainda sai normalmente. Emuladores independentes usam atalhos próprios.
6. Execute uma ROM legal por console (NES, MegaDrive, SNES, PS1, MasterSystem, N64, Saturn) e o alternativo de cada, se instalado. Teste salvamento, retomada, áudio, controle e saída.
7. N64: compare automático, 320×240 e 640×480 no Mupen64Plus-Next; volte para automático se a seleção tiver efeito adverso. Compare ParaLLEl N64 sem trocar configurações durante um jogo; o resultado depende do plugin e do driver.
8. PS2, PS3 e Xbox360: testem apenas em CPU/GPU compatíveis e com BIOS/firmware próprios, quando necessários. Verifique falha informativa em hardware incompatível.
9. Exporte diagnóstico completo, incluindo arquivos rotacionados; procure solicitar/início/processo/fim ou falha, com o mesmo launch_id. Em modo Live, configure destino persistente para não perder logs ao reiniciar.
10. Registre FPS observado, console, núcleo, resolução interna, GPU, perfil de jogo, temperatura e configuração usada. Não estime FPS apenas pelo tempo de execução.

11. Teste o clique no jogador do cabeçalho, galeria de 64 emblemas, confirmação por A/Enter ou botão Salvar, cancelamento por B/Esc e persistência após reiniciar. Verifique o mesmo emblema no menu rápido.

## Estatísticas de perfil
- Crie dois perfis e jogue títulos diferentes. Confira contagem, soma de duração e ranking independentes.
- Abra o detalhe com Y/F7 ou o botão Estatísticas, depois volte com B/Esc.
- No RetroArch, abra o menu rápido com F10 ou Start+Select; na aba Perfil confira o resumo e o tempo da sessão atual.
- Em Conquistas, vincule uma conta e, opcionalmente, informe a chave Web API para sincronizar. O cache deve permanecer disponível offline, sem conter a chave.
- Histórico anterior preserva os totais, mas sem inventar datas de criação ou distribuição mensal. O tempo é a duração aproximada de sessões concluídas, incluindo pausas.
- Execute `python3 -B tests/test-profile-stats.py` para testar agregação, isolamento, fronteira de mês e sincronização simulada.

## Hotfix de compilação — prévias sem servidor gráfico
- `make preview` usa o backend nativo real em HOME temporário, com monitor e presença dos núcleos simulados exclusivamente no teste.
- Seletores são localizados pela chave da opção, não pelo índice fixo.
- Cenário negativo: resposta de serviço indisponível deve gerar saída controlada (1), nunca SIGSEGV.
- Os auxiliares de teste ficam em `tests/`, fora do sistema Live.
