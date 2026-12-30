# Testes

## Automatizados
- `make test`: verificações de importação, perfil, menus, rede, controles, atualizações, mídia e demais regressões.
- `make stress`: stress da interface SDL.
- `make sanitizers`: sanitizers de memória e comportamento indefinido.
- `scripts/test-retroarch-meter.py`: núcleo sintético de teste, não jogo comercial.
- `scripts/smoke-iso.py`: boot BIOS QEMU e reconhecimento do dashboard.
- `tests/preview-wizard.sh`: 14 páginas reais SDL, teclado virtual, galeria, entrada de conta e conclusão no HOME temporário.

## Aceitação em hardware
Teste Live, instalação do zero, primeiro acesso, reboot durante o assistente, reboot depois de concluí-lo, atualização de R12.7, perfis e dois controles, Wi-Fi, resolução/tela dupla, áudio, browser e importação. Execute jogos de cada núcleo suportado com arquivos autorizados, valide saída/retomada e diagnóstico. Compare benchmark com versão anterior. Teste offline e sem controle conectado. Guarde backup.

Referências: [TESTE-R13](../TESTE-R13.md) e [VALIDACAO-R13](../VALIDACAO-R13.md). Os TESTE-R*.md da raiz preservam históricos de aceitação. Uma prévia SDL não prova a instalação/boot de uma ISO completa.
