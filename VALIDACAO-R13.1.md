# Validação local — R13.1
Data: 30/12/2026.

## Executado
- Compilação real de `src/main.cpp` (C++17, SDL2, SDL2_ttf, SDL2_image, renderizador software).
- `tests/test.sh`: scan de dez sistemas e renderização headless.
- `tests/preview-wizard.sh`: renderizador SDL real com HOME isolado e backend nativo. Animação inicial, opção de pulá-la, persistência, retorno de etapa, edição do perfil via teclado, galeria de emblemas, abertura do painel RetroAchievements e conclusão das 14 etapas. O teste não autentica conta online.
- `tests/test-boot-handoff.sh`: entrega do primeiro quadro ao loader e confirmação.
- `tests/test-live-image.sh`: verificador da estrutura Live com fixtures (inclusive rejeição de arquivos obrigatórios ausentes).
- Suites Python: primeiro acesso, perfis, integração nativa, R12.5, R12.6, R12.7, R13 e relatórios remotos. 59 casos, 58 aprovados e 1 ignorado (GPG/gpgv indisponíveis neste ambiente).
- Relay Apps Script executado em Node com transporte simulado, filtro e versão do pacote R13.1.
- Verificação de sintaxe dos scripts Bash e estrutura YAML dos três workflows.
- `dpkg --compare-versions`: 0.1.13.1 é mais novo que 0.1.13.0+9999.
- Aplicador de código: dry-run, merge de uma R13 localmente modificada (hotfixes de workflow, metadados, QEMU e comentário de código), preservação de chave/configuração de atualização de teste, reaplicação idempotente, abortar no pré-flight em conflito. O checkout usado foi simulado, não o repositório remoto real.
- Capturas e demonstração da animação obtidas dos quadros SDL; não são medições de FPS de jogos.

## Não executado
- Compilação da ISO completa por Docker/live-build nesta revisão, boot QEMU da ISO completa ou instalação Calamares.
- Ações no GitHub, publicação de release e atualização assinada real em hardware instalado.
- Login real RetroAchievements, conexão Wi-Fi e testes de hardware/controle físicos no assistente.
- Auditoria completa de licenças/artefatos de terceiros.

A compilação da R13 pelo GitHub foi confirmada pelo mantenedor; não equivale a uma compilação da R13.1. O ZIP inclui abordagem de atualização que preserva os ajustes locais de CI.
