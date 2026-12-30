# R13.1 — roteiro de aceitação
1. No GitHub, preserve a revisão R13 que já compilou; aplique somente a atualização do código, confira o diff e faça commit. O build da ISO deve ser disparado manualmente.
2. Gere a ISO (Windows, Linux ou Actions); confira SHA-256, smoke Live e relatório de qualidade. O nome público é `RetroLinux-0.1-R13.1-amd64.iso`. A versão dos pacotes é `0.1.13.1` (no CI, acrescida do número da execução).
3. Inicialize via Live. O assistente de primeiro acesso não pode ser exibido.
4. Instale em disco de teste, com backup e sem dados importantes. No primeiro boot, o loading e a animação normal devem entregar a saudação de primeiro acesso sem mostrar o painel entre eles.
5. Verifique a abertura, todas as 14 etapas, avanço/volta, seleção por mouse e controle, teclado virtual, emblema e perfil. A conta RetroAchievements e a internet devem continuar opcionais. Não use senhas reais em capturas.
6. Reinicie com a configuração incompleta: retome a etapa pendente, sem repetir a saudação já apresentada. Conclua e reinicie; o assistente não deve voltar a aparecer.
7. Em uma instalação existente, atualize somente por pacote e manifesto assinado aprovado; saves, preferências, perfis e chave de confiança devem permanecer. A atualização não pode criar o marcador de primeira instalação no HOME já existente.
8. Teste a conexão, Wi-Fi, vídeo e dispositivos reais, além da emulação e do diagnóstico. Compare FPS e benchmarks apenas em condições equivalentes.
9. Confira o envio de relatório. O esquema de transporte continua R13 por compatibilidade com o receptor; a versão do pacote distingue R13.1 quando recebida pelo relay atualizado. A substituição do Apps Script é opcional para receber o campo de versão novo.
