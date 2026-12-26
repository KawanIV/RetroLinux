# Validação local — R12 (candidato de teste)

- 23 suítes Python, total de 94 testes: aprovados no ambiente de desenvolvimento.
- 7 scripts de validação shell (login, sessão, imagem, squashfs, tema, regressão R11.1 e watchdog): aprovados.
- Receptor Apps Script: testes Node com serviços simulados, aprovados.
- Sintaxe: 72 arquivos Python e scripts shell de compilação/teste, aprovados.
- A URL do aplicativo web foi confirmada pelo usuário. O envio real não foi executado neste ambiente.
- Não há Docker Engine nem cabeçalhos de desenvolvimento SDL2/SDL2_ttf/SDL2_image neste ambiente. A compilação C++, os testes SDL, o boot da ISO e a verificação visual real precisam ser executados no Docker. Não equivale a uma ISO já validada.
- Testar hardware real conforme TESTE-R12.md: monitor, touchpad, controles e portas dos emuladores, importação RAR/7Z, música, navegador, diagnósticos e atualização. A migração de pacotes e rollback transacional não foram validados ponta a ponta.
- O ZIP contém o código-fonte e geradores da ISO; não contém ROMs proprietárias, BIOS, tokens, senhas ou ISO pré-compilada.
