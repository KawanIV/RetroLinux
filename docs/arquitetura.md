# Arquitetura

```text
Debian 13 + live-build
  → kernel, drivers, serviços essenciais
  → sessão X11 / Openbox / supervisor
  → dashboard C++17 + SDL2 (tema Horizonte/clássico)
    → backend Python retrolinux-native (ações allowlisted)
    → RetroArch / núcleos Libretro ou executáveis independentes
    → PCManFM, Firefox/WebKit
    → perfis, biblioteca, diagnóstico e atualização assinada
```

| Local | Responsabilidade |
|---|---|
| `src/main.cpp`, `dashboard.hpp`, `r113.hpp` | Interface, navegação, renderer, submenus, assistente |
| `src/libretro_meter.c` | Wrapper ABI e métricas de jogo |
| `config/includes.chroot/usr/local/bin/` | Backends e sessão |
| `config/hooks/live/` | Preparação da imagem, instalador, validação |
| `scripts/` | Núcleos, compilação, pacotes, testes QEMU |
| `tests/` | Regressões unitárias, integração e prévias |
| `.github/workflows/` | Build manual, qualidade e publicação aprovada |

Preferências ficam no HOME, logs locais em `~/.local/state/retrolinux`. Serviços privilegiados ficam separados dos menus; os programas não devem executar como root sem necessidade. O primeiro acesso usa marcador do skeleton, não um serviço residente. Ao adicionar um submenu, reutilize protocolo tabular do backend, validações e ações explícitas.
