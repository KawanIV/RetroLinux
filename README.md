<div align="center">

<img src="config/includes.chroot/usr/share/retrolinux/logo.png" width="138" alt="RetroLinux">

# RetroLinux

**A experiência de um console. Uma nova vida para seu computador.**

Sistema de jogos leve para computadores convencionais, baseado no Debian GNU/Linux 13.

[![Licença: GPLv3+](https://img.shields.io/badge/licen%C3%A7a-GPLv3%2B-brightgreen)](LICENSE)
[![Build](https://github.com/KawanIV/RetroLinux/actions/workflows/build.yml/badge.svg)](https://github.com/KawanIV/RetroLinux/actions/workflows/build.yml)

[Download e builds](https://github.com/KawanIV/RetroLinux/actions) · [Documentação](docs/index.md) · [English](docs/en.md)

</div>

## Por que RetroLinux?

Um PC antigo pode continuar sendo uma boa máquina de jogos. O RetroLinux reduz a complexidade do desktop tradicional e inicia diretamente em uma interface própria, operável com controle, teclado ou mouse. O objetivo é compatibilidade, estabilidade e desempenho, sem eliminar recursos importantes como segurança, drivers e acesso aos arquivos.

> **Estado do projeto:** R13.4 é uma versão de desenvolvimento, rumo à 1.0. Esta revisão corrige a remoção de pacotes exclusivos do modo Live, preservando as correções do GRUB offline em BIOS Legacy e UEFI x64 e a configuração inicial animada. A instalação completa ainda requer teste em VM e hardware real. Não há uma classificação de compatibilidade universal nem uma promessa de FPS. Valide o hardware e faça backup antes de instalar.

## O que você encontra

- Interface Horizonte com páginas Início, Apps e Configurações; opção de tema clássico.
- Biblioteca em lista e capas, filtros por console, artes e captura do último estado compatível.
- Perfis locais, emblemas, estatísticas, controles e conquistas RetroAchievements.
- Emulação com RetroArch e núcleos selecionáveis; emuladores modernos experimentais independentes.
- PCManFM, Firefox ESR, aplicativos web, arquivos ZIP/RAR e importação de jogos autorizados.
- Sessão Live e instalador opcional em disco.
- Atualizações assinadas, backup, diagnóstico persistente e benchmarks.
- Assistente inicial após uma nova instalação: perfil, emblema, rede, controles, vídeo, áudio e preferências.

![Primeiro acesso — captura real da interface SDL em ambiente de teste](docs/assets/primeiro-acesso.png)

## Consoles

| Família | Plataformas |
|---|---|
| Clássicas | NES, Master System, Mega Drive, SNES |
| 3D retrô | PlayStation, Nintendo 64, Sega Saturn |
| Experimentais / hardware mais potente | PlayStation 2, PlayStation 3, Xbox 360 |

Os emuladores modernos têm exigências próprias, podem não executar em CPUs legadas e não compartilham todas as integrações do RetroArch. Consulte [emuladores](docs/emuladores.md).

## Comece

1. Abra [Actions](https://github.com/KawanIV/RetroLinux/actions/workflows/build.yml), selecione um build e procure o artefato `retrolinux-...`. Verifique a conclusão do teste; builds sem aprovação destinam-se somente a testes.
2. Verifique o SHA-256 da ISO. Crie uma mídia de boot ou teste em máquina virtual.
3. Inicialize a sessão Live. Para instalar, abra Configurações → Energia → Instalar no computador e siga o instalador.
4. No primeiro boot instalado, siga a configuração guiada. É possível continuar offline.

A ISO pública não inclui ROMs comerciais nem BIOS proprietárias. Importe somente arquivos para os quais você tenha autorização. Leia [instalação](docs/instalacao.md) e [primeiros passos](docs/primeiro-acesso.md).

## Compile você mesmo

**Windows:** execute `GerarISO.cmd` (Docker Desktop, containers Linux).

**Linux:** execute `bash GerarISO.sh` (Docker Engine).

A saída fica em `dist/`, acompanhada do hash da ISO, dos pacotes de atualização e dos relatórios de validação. O build é pesado; o GitHub Actions gera a ISO **somente sob solicitação manual**. Consulte [compilação](docs/compilacao.md) e [CI e publicação](docs/github-actions.md).

## Documentação

| Para usuários | Para desenvolvedores |
|---|---|
| [Instalação e requisitos](docs/instalacao.md) | [Arquitetura](docs/arquitetura.md) |
| [Primeiro acesso e perfis](docs/primeiro-acesso.md) | [Compilação](docs/compilacao.md) |
| [Biblioteca e aplicativos](docs/biblioteca.md) | [GitHub Actions](docs/github-actions.md) |
| [Controles](docs/controles.md) | [Desempenho e benchmarks](docs/desempenho.md) |
| [Conquistas](docs/retroachievements.md) | [Testes e compatibilidade](docs/testes.md) |
| [Atualizações e recuperação](docs/atualizacoes.md) | [Histórico de versões](CHANGELOG.md) |
| [Diagnóstico e privacidade](docs/diagnosticos.md) | [Roadmap](docs/roadmap.md) |

[Índice completo](docs/index.md).

## Contribua

Relatórios de hardware antigo, regressões reproduzíveis e patches pequenos são particularmente úteis. Veja [CONTRIBUTING.md](CONTRIBUTING.md) e [SECURITY.md](SECURITY.md).

## Licença e créditos

O código próprio é licenciado sob **GPL-3.0-or-later**. Debian, kernel, RetroArch, SDL, Firefox, PCManFM, Calamares, núcleos e outros componentes mantêm as respectivas licenças. Consulte [LICENSE](LICENSE), [NOTICE](NOTICE) e [licenças e redistribuição](docs/licencas.md).

Projeto idealizado por **Kawan Machado**. Obrigado às comunidades de software livre que tornam a emulação e o reaproveitamento de hardware possíveis.
