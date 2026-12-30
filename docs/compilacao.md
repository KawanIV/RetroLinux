# Compilar o RetroLinux

## Docker
- Windows: Docker Desktop com containers Linux; execute `GerarISO.cmd` (ou PowerShell).
- Linux: Docker Engine em execução; `bash GerarISO.sh`.
- O build usa Debian 13 amd64 em container, mesmo quando o host é Ubuntu. Não é necessário que o host seja Debian. Reserve disco e banda para pacotes, emuladores e ISO. Execute apenas código confiável: live-build requer container privilegiado.

A pasta de saída é `dist/<data-build>/`. Leia o log de console e confira a ISO e seu SHA-256. O processo baixa núcleos e emuladores de fontes configuradas; erros de rede podem interromper. ISO privada de teste (`--private-test-roms`) só local, com arquivos autorizados em `roms-test/`; nunca publique nem adicione ROMs ao Git.

## Desenvolvimento da interface
Em Debian/Ubuntu instale compilador C/C++, make, pkg-config, libsdl2-dev, libsdl2-ttf-dev, libsdl2-image-dev e fontes DejaVu. `make -j2` compila. `make test` roda regressões; `make stress` e `make sanitizers` são verificações separadas. Prévia real: `bash tests/preview-wizard.sh ./retrolinux-menu dist/wizard-preview` (HOME temporário, SDL dummy, backend de produção; não altera seu perfil).

Em CI, veja [GitHub Actions](github-actions.md). Antes de distribuir, confira [licenças](licencas.md).
