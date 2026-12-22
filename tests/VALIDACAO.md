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

## R04: inicialização da interface
- Removida chamada xdg-mime durante a sessão; associação ZIP declarativa.
- Teste de regressão da sessão com auxiliares falhando e xdg-mime simulado como bloqueante: aprovado.
- Testes de criação de conta Live e identificação de janelas: aprovados.
- Inicialização no VirtualBox e causa exata da tela preta ainda não confirmadas. O teste de regressão usa mocks e não substitui o boot real.

## R05: seleção de emuladores

- Testes Python aprovados: padrões da R04, gravação e leitura de preferências, permissões locais, rejeição de valores inválidos, chamada de RetroArch com o núcleo escolhido e erro quando indisponível.
- Os quatro novos arquivos ZIP x86-64 foram localizados no índice oficial Libretro; downloads e verificação binária ficarão a cargo do build.
- A interface GTK, compilação SDL2 e a nova ISO ainda precisam ser validadas no ambiente Debian/VirtualBox (SDL2 de desenvolvimento indisponível neste ambiente).

## R06: integração consolidada

- 10 testes Python aprovados: identificação de janelas, estrutura sem troca de desktops, seletores, configuração RetroAchievements, conservação do token, troca de conta, logout e permissões/validação.
- Testes de login Live e inicialização simulada aprovados; verificam que auxiliares que falham não impedem o menu e configuração de conquistas começa desativada.
- Validação sintática dos scripts de shell aprovada.
- Verificação de dependências de desenvolvimento SDL2 indisponíveis neste ambiente; não executada compilação C++ nem renderização dummy da R06. Esses testes serão executados no build Docker antes da montagem da ISO.
- O build verifica dicionário de senhas e bindings GTK/Wnck; a instalação real e o login/uso real de conquistas dependem de teste em VirtualBox com rede.
- A melhoria de tempos ainda não foi medida, pois não houve boot real nesta revisão.

## R07: instalador, arquivos e hardware

- 13 testes Python aprovados, incluindo dependências explícitas, MIME/seleção RAR e 7z e diagnóstico. Testes simulados de login, sessão e verificação da imagem aprovados.
- Verificador da árvore SquashFS comprovou em mock que uma imagem sem unsquashfs é recusada. No build real, confere o arquivo compactado após a limpeza do live-build.
- Hook do chroot testa presença do unsquashfs e ferramentas de arquivos/sistemas de arquivos, decodificador RAR e extração de arquivo 7z. Outro hook regenera initramfs e registra microcódigo.
- A compilação da ISO, extração real de RAR/7z, pareamento Bluetooth, aceleração gráfica e instalação em VM ou PC ainda não foram executados neste ambiente. Ferramentas e dispositivos reais serão validados quando o usuário gerar e testar a ISO.

## R07.1: correção do build observado no log do usuário

- A versão do unsquashfs foi impressa e o hook 0910 abortou imediatamente em R07. A invocação de versão isolada foi eliminada.
- Novo teste simulado passou mesmo com unsquashfs -version retornando 1 e rejeitou conteúdo extraído incorreto.
- No Docker, o teste com SquashFS real roda antes do live-build e novamente no chroot. Este ambiente não tem as ferramentas reais; geração da ISO permanece pendente.

## R08: energia, retomada e novos consoles

- 16 testes Python passaram (RetroAchievements, aplicativos, emuladores, regressões R07 e retomada).
- Testes de sessão, criação das sete pastas, login Live e verificadores de imagem/SquashFS com mocks passaram. A extração real de SquashFS permanece obrigatória no Docker.
- Sintaxe dos scripts shell validada.
- O índice oficial Libretro x86-64 contém os quatro novos núcleos: mupen64plus_next, parallel_n64, yabause e mednafen_saturn. Binários e dependências serão verificados no build, sem alegar execução de jogos.
- O menu C++ e seu teste headless não puderam ser executados neste ambiente, pois faltam os headers SDL2/SDL2_ttf. O build Docker executa make test antes de montar a ISO.
- Não foram executados o build integral, a reinicialização real nem os jogos nesta revisão.

## R08.1: metadados dos núcleos
- A configuração R08 não definia libretro_info_path; a configuração padrão do Debian indica /usr/share/libretro/info/. A descrição do FCEUmm no pacote Debian declara suporte a savestates.
- Testes automatizados verificam correção de perfil antigo, preservação das preferências, caminho explícito na execução do RetroArch e rejeição de imagem sem metadados.
- A causa no código é compatível com a mensagem do usuário, mas ainda não foi confirmado o resultado do hotfix no RetroArch real.

## R08.2: acesso a Hardware e drivers
- A R08.1 aguardava todas as consultas antes de abrir o Zenity. A R08.2 usa uma janela GTK com coleta em thread, resultados parciais e limites por comando.
- Testes Python verificam sucesso, tempo limite, ferramenta ausente e emissão parcial antes das consultas.
- O menu registra as fases de inicialização. A redução do tempo de boot não foi medida; a instrumentação não altera a sequência de boot.
- Teste gráfico do menu e da nova janela pendente no ambiente Windows/VirtualBox.

## R08.3: renderização direta do menu
- Usuário mediu 51,651 s entre criação da janela e criação do renderer em R08.2.
- Desativada a aceleração do framebuffer via hint local ao SDL do launcher. Renderer de software agora associado ao canvas de RAM, não à janela. Apresentação via superfície nativa.
- O teste de sessão verifica ausência de variável SDL_RENDER_DRIVER imposta pelo launcher e o registro da seleção software direto. Smoke test C++ acrescenta verificação de proporção, mouse e quadro após redimensionamento.
- Testes Python e shell executados. Compilação e smoke test C++ pendentes por ausência de cabeçalhos SDL2/SDL2_ttf; desempenho deve ser medido em VM após geração da ISO.

## R09: tema Horizonte e tema Clássico
- R08.3 confirmada pelo usuário em hardware real.
- Seleção de tema: testada com Zenity simulado (padrão, seleção persistida, cancelamento e escolha inválida). O menu recarrega a preferência quando retorna das configurações.
- Smoke test C++ amplia cobertura para os dois temas, rolagem da biblioteca, proporção, redimensionamento, sete consoles e energia. A compilação Docker gera prévias do canvas real.
- Não há novos pacotes de runtime; capas BMP locais com limites de tamanho e um único objeto de textura em cache.
- Teste real C++/SDL e verificação visual pendentes neste ambiente.

## R10 — dashboard, biblioteca e perfis
- Testes Python: perfis temporários, migração do caminho padrão, isolamento de configuração/saves, credenciais não copiadas, histórico e miniatura de estado simulados; regressões de emuladores, retomada, conquistas, hardware e barra de retorno.
- Testes shell: login Live, sessão, tema, SquashFS (mock quando ferramenta ausente), manifestos do Live. 
- Teste C++ ampliado no build Docker: navegação pelas páginas, biblioteca lista/capas, perfis, tema clássico e energia. O ambiente de preparação permite apenas checagem de sintaxe C++ com declarações substitutas; não comprova compilação/link/renderização SDL.
- Testes físicos e integração: ver TESTE-R10.md.

## R10.1
- Testes unitários novos: CRC com/sem cabeçalho NES e catálogo DAT/XML, variante/mirror com downloads simulados, associação de captura a novo estado, preservação das opções de retomada, backup de configuração, logs/rotação/ZIP e proteção do watchdog contra encerramento de aplicativos filhos.
- Teste de supervisor real em processo com menu simulado: recuperação após três falhas e tema clássico temporário. Teste de sessão atualizado.
- SDL indisponível nesta preparação; verificação sintática C++ não substitui a compilação do Docker. Sem validação gráfica, rede real, emulador ou hardware. Ver TESTE-R10.1.md.

## R10.2
- 30 testes Python, testes shell com mocks e supervisor, checagem sintática C++ com stubs. Não houve build SDL/ISO, renderização real ou benchmark. Roteiro em TESTE-R10.2.md.

## R10.3
- 33 testes Python aprovados, teste sintático C++ com declarações substitutas e scripts shell de regressão. Validação real da ISO/SDL, perfil de desempenho e benchmark no equipamento alvo pendente.

## R11 — integração
- Regressões Python existentes e quatro testes novos executados.
- Regressões shell de sessão, login, tema, verificador Live (mock), supervisor e SquashFS (mock) executadas.
- C++: análise sintática com declarações SDL auxiliares; não equivale a compilar e executar com SDL real.
- ISO não compilada neste ambiente. Build Debian/Docker, smoke-test SDL, GTK, menu rápido e medições em hardware são pendentes.
