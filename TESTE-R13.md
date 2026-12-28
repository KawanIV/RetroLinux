# Testes de aceitação R13 (hardware real)

1. R12.7 instalado: antes de atualizar, faça backup e anote versão, perfil e saves.
2. Configure GitHub conforme README. Publique development, confira a atualização e aplique. Verifique saves, conquistas, perfis, ROMs e arquivos depois do reinício. Verifique também se uma segunda busca não oferece os mesmos componentes.
3. R13: inicialize o sistema em Live e instalado. Verifique tempo de boot, todas as páginas, menus secundários (mouse/controle/teclado), saída e retorno do Firefox, navegação de arquivos, dois jogadores, conexão Wi-Fi, áudio, sincronização de relógio e desligamento. Use um perfil de teste.
4. No mesmo computador e monitor, execute o benchmark completo após boot. Compare com R12.7 no mesmo perfil e temperatura próxima, sem download em andamento. Repita três vezes quando possível; anote mediana e P95. A coleta manual não é um benchmark de FPS do jogo.
5. Rode um jogo de NES/SNES/PS1 por pelo menos um minuto, saia normalmente, gere relatório e confira a sessão em emuladores → video_summary. Deve constar o núcleo, console, FPS médio, resolução e cadência. Durante uma sessão curta podem não existir 1% low e janelas mín/máx.
6. N64: use sua ROM de teste, mesma área do jogo e tempo de execução (60–90 s). Compare modo legado, 320×240, 640×480 e núcleo padrão; depois selecione ParaLLEl N64, teste Glide64 e Rice separadamente. Reinicie o jogo depois de cada alteração. Não sobrescreva um savestate de teste do outro núcleo; a compatibilidade dos saves entre núcleos não é garantida. Anote FPS/velocidade, glitches, áudio, consumo e temperatura. Volte ao núcleo/padrão que funcionava caso ocorra regressão.
7. Confirme que desligar medição de FPS mantém o jogo funcionando, caso algum núcleo falhe com ela. O relatório deve indicar disabled, não inventar FPS.
8. Em um PC com pouca RAM, abra Firefox, inicie um download e volte ao menu. O sistema não deve fechar Firefox automaticamente; depois do término, aceite ou recuse a opção de liberar memória. Compare RSS no relatório.
9. Gere diagnóstico completo e envie (consentimento existente). Confirme que a nova implantação do Google Apps Script aceita R13 e preserva cada resumo de FPS.
10. Se o notebook travar, reinicie e exporte o último relatório. Se a instalação usa pouco espaço, garanta que backups sejam feitos antes de simular falhas de armazenamento.

Não distribua ROMs ou BIOS comerciais. O fixture incluído no código de testes foi criado para este projeto.
