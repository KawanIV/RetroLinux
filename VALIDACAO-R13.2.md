# Validação local — R13.2

Executado neste ambiente:
- Testes de resolução com APT real e pacotes .deb sintéticos BIOS/UEFI, banco dpkg separado, fontes e índices vazios. Não modificam o host.
- Rejeição de pacote principal ausente, dependência não resolvida, arquivo corrompido, arquivo adicional não listado e modo inválido.
- Verificação estática do fluxo Calamares e do preflight antes de abrir o instalador.
- Teste existente de verificação de arquivos obrigatórios no SquashFS (mock).
- Validação sintática dos scripts shell/Python modificados.
- Relay Apps Script em Node (simulado), incluindo reconhecimento de pacote R13.2.
- Regressões: test-r13 (6 testes; 1 omitido por dependência local), test-remote (9), test-first-run (9), test-r12_2 (6).
- Verificação do ZIP e do aplicador em checkout temporário, com preservação de alterações locais e chave pública de teste.

Não executado localmente: build live-build completo, download dos pacotes GRUB Debian finais, montagem/instalação no Calamares, GRUB postinst em sistema real, boot instalado, Secure Boot e UEFI de 32 bits. O ambiente não dispõe de Docker, QEMU nem privilégios para montagens. No build real, a validação obrigatória verifica os dois conjuntos de arquivos no SquashFS final e simula as duas transações APT com o banco dpkg da imagem. No CI manual, o boot Live BIOS e UEFI será realizado em QEMU sem rede. Execute a matriz de instalação completa de TESTE-R13.2.md antes de promover uma release.
