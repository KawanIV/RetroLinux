# Validação R13.4

- Suíte offline: 18 testes passaram, incluindo o erro 100 com APT sem índices
  e pacotes ausentes, instalação efetiva sintética de GRUB BIOS/UEFI, remoção
  real de pacotes Live sintéticos em raiz descartável, proteção de kernel,
  systemd e GRUB sintéticos, dependência reversa, estados parciais e resíduos.
- A validação da imagem final (extração simulada no teste) exige os auxiliares
  corretos, verificação de dependências e ordem de jobs, sem o job genérico
  de pacotes.
- O usuário não tinha mais o log da sessão Live; a reprodução demonstra uma
  fragilidade concreta, não confirma a causa única da falha relatada.
- Não foi executada instalação completa em Calamares, BIOS/UEFI/QEMU, nem
  montagem de uma ISO nova neste ambiente. Estes testes são pendentes.
