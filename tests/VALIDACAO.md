# Validação local

- Compilação C++17 com SDL2/SDL2_ttf em Debian amd64.
- Teste automatizado: lista os quatro diretórios e ignora .bin isolado no PS1.
- Smoke test da renderização SDL em backend de vídeo dummy.
- Download dos quatro núcleos x86-64 oficiais, teste ZIP, verificação ELF e dependências dinâmicas.
- Carregamento dos quatro arquivos .so via API libretro: versão 1, identificação dos núcleos e extensões retornadas.
- Perfis oficiais de entrada udev: 441 arquivos extraídos.
- Verificação sintática bash/sh dos scripts.

Não testados: montagem ISO, boot BIOS/UEFI, login automático, sessão gráfica real, detecção física de controles, rede, áudio, desempenho e jogo real.

## Revisão do gerador Windows e do instalador
- Validação sintática dos scripts shell, XML PolicyKit e JS da regra.
- Configuração Calamares comparada com o arquivo oficial do pacote Debian calamares-settings-debian 13.0.13-1 e transformação YAML testada localmente, incluindo resumo antes da instalação e ordem dos jobs.
- Revisão estática do PowerShell e do Dockerfile, sem rodar Docker ou PowerShell neste ambiente.
- Não testado: geração completa por Docker Desktop, montagem e inicialização da ISO, fluxo Calamares, configuração da conta instalada, particionamento e boot posterior. Não utilize o instalador em disco real antes de testar uma VM descartável.

## R02: login Live
- Inspecionado o código do live-config 11.0.5: o componente 0030-user-setup não executa se o pacote user-setup não estiver instalado.
- Adicionado user-setup explícito; hook verifica dependência e executável no chroot antes de gerar ISO.
- Teste com mock de conta inexistente, conta existente e boot instalado: aprovado. Não modifica usuários do ambiente de testes.
- Ordenamento explícito do serviço Live antes do LightDM e log privado da sessão.
- A ISO ainda deve ser recompilada no Docker Desktop e testada no VirtualBox; não foi validado o boot desta revisão.

## R03: ZIP e retorno ao menu
- Testes unitários da identificação de desktops e janelas de aplicações pelo wmctrl: aprovados.
- Validação sintática de scripts e importação GTK/GdkX11: aprovada.
- Hook de build verifica Xarchiver, ZIP, GTK e os utilitários antes da criação da ISO.
- Não testados nesta revisão: comportamento visual real da barra no Openbox, continuidade de downloads, boot de ISO e extração no gerenciador completo. Validar no VirtualBox.
