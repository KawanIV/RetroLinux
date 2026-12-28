# Validação R12.7

- Compilação real C++17 com SDL2 2.32.4, SDL2_ttf 2.24.0 e SDL2_image 2.8.8 (bibliotecas Debian extraídas em diretório temporário): **OK**. Avisos de estilo legados, nenhum erro de compilação.
- SDL dummy: varredura dos dez consoles e smoke-test **OK**.
- `tests/preview.sh`: renderização real SDL com backend de produção e equipamentos/conta de teste simulados **OK**, incluindo fallback com backend indisponível. As imagens em `preview-r12.7/` são saídas do próprio executável, não mockups; os emblemas, títulos e pontos são fictícios.
- 33 suítes Python, usando Python e Cairo do sistema: **OK**.
- Receptor de relatórios Google Apps Script, Node.js: **OK**.
- Sintaxe dos scripts de compilação Linux e validação: **OK**.

Não foi gerada/bootada a ISO completa neste ambiente, nem autenticada uma conta real no RetroAchievements. A validação do protocolo usou as estruturas oficiais de rcheevos e respostas simuladas. Teste no PC de referência: instalação, jogo reconhecido, login real, sincronização, emblemas, menu rápido e notificação/áudio com núcleo compatível.
