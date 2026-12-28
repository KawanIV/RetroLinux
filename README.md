# RetroLinux 0.1 R12.1 — candidato de teste para computadores antigos

## R12.1 — correções após os testes da R12

- Foco pelo mouse e página Apps em um monitor secundário estendido, com atualização sob demanda.
- Vídeo usa o modo preferencial anunciado pelo monitor, confirma alterações por 30 segundos e salva o layout por conjunto de monitores. No Live sem persistência, as preferências não sobrevivem ao reinício.
- Wi-Fi assíncrono, indicador de Caps Lock e mensagens de conexão, sucesso ou falha.
- Retorno animado de aplicativos; confirmação explícita de desligamento e reinício, música interrompida, assinatura sonora original e animações de despedida. Desativar efeitos sonoros silencia a despedida, e o modo máximo desempenho omite a animação.
- Compiladores perguntam se ROMs locais devem integrar uma ISO privada. As ROMs não fazem parte deste ZIP, dos pacotes de atualização nem das builds públicas. O build privado verifica os arquivos na imagem comprimida.
- Versão dos pacotes: 0.1.12.1. Protocolo de envio de diagnósticos permanece R12 para manter o Google Apps Script já implantado compatível.
- Consulte TESTE-R12.1.md. A compilação integral da ISO, SDL em hardware real, Wi-Fi e TV devem ser validados no ambiente de destino.

## R12 — distribuição, manutenção e experiência de console (candidato de teste)

- Música ambiente original, volume independente e pausa durante jogos; animação de surgimento dos novos Apps.
- Até quatro jogadores identificados com emblemas e indicação de bateria quando disponível. Start + Select seleciona o perfil do controle; P2–P4 são associações do menu e ainda não garantem roteamento das portas do emulador.
- Monitores: somente 1/2, espelhar, estender, resolução, frequência, orientação e reversão automática; suporte a touchpad, bateria e cursor/teclado virtual por controle.
- Wi-Fi/Bluetooth: barras de intensidade, conexão e busca manual; RSSI indisponível em alguns dispositivos.
- Importador de downloads: detecção de console, extração segura ZIP/RAR/7Z, conjuntos multi-CD, duplicatas, busca de artes e seletor manual; PCManFM preservado.
- Recuperação: modo seguro, exportação/importação de perfis, backup de saves, restauração e reset sem excluir ROMs.
- GitHub Actions: build da ISO, pacotes por componente, manifesto com hashes, teste de boot QEMU e publicação controlada por canal com assinatura GPG. Atualizador no sistema instalado; configuração de chave e repositório é necessária.
- Diagnóstico remoto opcional via Google Apps Script, destinatário fixo relatorios.retrolinux@gmail.com, sem senhas na ISO; fila persistente quando instalada e reenvio automático. Não envia logs brutos ou ROMs.
- Compilação Docker em Windows e Linux. ROMs de teste privadas somente mediante opção explícita e arquivos do próprio usuário; não estão incluídas neste pacote.
- Consulte TESTE-R12.md para critérios de validação. A compilação integral e o boot/driver/envio real ainda precisam de teste.

## R11.5 — usabilidade e regressões (candidato de teste)

- Perfis com galeria de 64 emblemas próprios em pixel art; clique no nome/ícone no cabeçalho abre o perfil ativo. Arquivos antigos de avatar são preservados; os perfis usam o novo arquivo `emblem`.

- Estatísticas por perfil: duração registrada, sessões, jogos distintos, favoritos, ranking, histórico mensal a partir da R11.5 e resumo no menu rápido. Sincronização manual opcional de conquistas e pontos via Web API RetroAchievements; dados em cache, sem serviço residente.
- Seletores de opção única sobre o submenu, com confirmação explícita e cancelamento.
- Destaque persistente de mosaicos e transição por cartão central claro.
- No modo borderless, o cartão permanece durante a abertura do processo, até o foco passar à janela externa (timeout de 15 s); comportamento de terceiros depende do gerenciador de janelas.
- Apresentação parcial de faixas redimensionadas, com limites alinhados à escala; benchmark de composição e transferência separados.
- Start + Select reservado ao menu rápido do RetroArch (F10 também); emuladores independentes mantêm seus próprios atalhos.
- Registro de tentativas de execução antes de carregar o núcleo, falhas e término, com identificador de correlação. N64: opções de resolução interna do Mupen64Plus-Next, conservando configuração automática como padrão.
- Validar em hardware real antes de promover a revisão estável.

## R11.4 — desempenho e compatibilidade (candidato de teste)
- Avatares originais de corpo inteiro, pixel art 64×64 com paleta sombreada e 31 atributos nomeados. Tipos físicos, altura, tons de pele, rosto, olhos, expressões, cabelo, roupas, calçados, acessórios, companheiros, veículos estáticos, fundos e favorito. Itens disponíveis localmente e gratuitos, sem Marketplace ou artes de franquias. O mesmo rasterizador C++ atende painel e Cairo/GTK, com cache limitado; perfis antigos migram de avatar-v2 para avatar-v3 ao salvar.
- Transições: gradiente, cabeçalho e rodapé fixos; o mosaico desliza bloco a bloco, com pequeno escalonamento temporal. A expansão usa somente a camada de conteúdo transparente. Não há captura opaca do fundo durante a transição.
- Boot: Plymouth, fundo inicial do X11 e carregador GTK usam a mesma cor clara. O launcher começa oculto, prepara o primeiro quadro e só então libera a sobreposição de loading; a animação e o som começam após a confirmação, com timeout de segurança. O watchdog considera o andamento real das fases de boot, evitando reiniciar por ultrapassar 25 s enquanto progride. A troca de modo de vídeo pelo hardware entre Plymouth e X11 ainda pode produzir branco/preto brevemente em alguns PCs.
- Submenus: Enter/A abre opções, confirmar aplica, Esc/B cancela. Resolução dos jogos e modo de controle USB genérico em Configurações.
- N64: setas mapeadas ao analógico esquerdo; F e F9 não alteram fullscreen/áudio; menu rápido F10 / Start+Select (ativação por perfil).
- Apps: Navegador abre Firefox ESR completo. Jogos abre catálogo de sites externos de ROMs/homebrew, incluindo ROMsGames por solicitação do usuário; baixe apenas conteúdo autorizado. YouTube, Netflix e atalhos personalizados abrem janelas de webapp independentes, sem barra de endereços; registro .desktop, sessões isoladas por aplicativo, escolha WebKit/Firefox e downloads. Gerenciador integrado inspirado no funcionamento do WebApp Manager, sem instalar o pacote do Mint ou alterar os repositórios Debian. Steam opcional; atualizações via apt somente após instalar. Alterar nome/URL/motor cria um perfil separado; remover um bloco preserva os dados antigos.
- Compilação PGO por padrão (fallback baseline; RETROLINUX_PGO=0 desativa). Cache de avatares pré-renderizados, apresentação parcial de linhas em saída nativa, upload parcial em GPU, fundo estático nas transições. Modo de memória reduzido quando houver pressão.
- PCSX2, RPCS3 e Xenia (Wine + Vulkan) são obtidos de releases oficiais na compilação com SHA256 do GitHub e manifest. AVX ausente no J1800 impede PS3/Xbox 360. Não inclui BIOS, firmware proprietário de consoles nem jogos. Emuladores independentes têm suas próprias telas, configurações e formatos; ainda não usam o menu rápido, retomada ou RetroAchievements do RetroArch.
- Calibração conservadora no primeiro boot instalado; mantém kernel, drivers e mecanismos de segurança. Recalibrar restaura modo automático. Sem recompilar kernel no PC.
- Testar em hardware real antes de distribuir. O emulador de Xbox 360 por Wine é experimental.

## R11.3 — menu rápido e aplicativos
A interface usa as páginas Início, Apps e Configurações. As barras de retorno são desenhadas por Cairo em janelas GTK, com o mesmo estilo do painel. O navegador WebKitGTK abre uma página inicial local, aceita URLs e pesquisas e oferece downloads; Firefox permanece disponível nos atalhos de serviços de vídeo. O menu rápido opcional (F9 ou Start + Select) usa os avatares de 12 campos e comandos privados do RetroArch. Consulte TESTE-R11.3.md para testes e limitações.


Distribuição Live baseada no Debian 13 (trixie), arquitetura x86-64/amd64, com uma sessão de jogos em tela cheia. O projeto é um gerador de ISO e não uma ISO previamente compilada. Não contém jogos, BIOS nem ferramentas para conseguir cópias não autorizadas.

## R11.2 — transições e adaptação de tela
- Carregamento gráfico da sessão até a primeira apresentação do launcher; animação original de 3,2–3,6 s, desativável.
- Quadrados com expansão e dissolução, navegação com realce temporário, transição de páginas suavizada e até 60 FPS no modo completo.
- Fundo nativo do tema estendido às bordas da tela, mantendo proporções e mapeamento do mouse em 16:9, 4:3 e ultrawide.
- Tema GTK2/GTK3 compartilhado entre menus internos e utilitários de configuração; programas não GTK preservam controles nativos.
- Sem alterações nos núcleos ou parâmetros de emulação.
Consulte TESTE-R11.2.md para validar a ISO e o hardware.

## R11.1 — acabamento visual

- Layout de início, configurações, consoles, biblioteca, perfis e energia revisados conforme as capturas aprovadas. Canvas de 1280 × 720, renderização SDL por software, sem navegador embutido nem compositor novo.
- Identidade original: mosaico verde, fundo claro, logo geométrica, ícones próprios e avatares pixelados. Tema Clássico preservado.
- Diálogos GTK próprios e barras de aplicativos com a paleta da interface; o Firefox, PCManFM e o instalador mantêm suas interfaces nativas.
- Seis sons originais sintetizados: navegação, seleção, retorno, troca de página, inicialização e notificação. Preferências por perfil, incluindo volume e silêncio. Sem arquivos de áudio de consoles comerciais.
- Editor de avatar de 48×48 pixels com seis cortes, seis tons de pele, cabelo e roupa, quatro opções de óculos, e representação idêntica no launcher e menu rápido experimental.
- Não foram acrescentados consoles ou serviços residentes. Conquistas detalhadas continuam no RetroArch/serviço online.
- Menus secundários GTK revisados e barras próprias para arquivos e navegador; presença de Firefox ESR, PCManFM e Xarchiver verificada no build da ISO.
- Consulte TESTE-R11.1.md para a validação; ainda é necessário testar a ISO no computador real.

## R11 — primeira compilação de integração visual

Interface clara original: mosaico verde, seleção por console, avatar pixelado,
biblioteca em lista/capas, painel central de energia com confirmação e transições
de página. Preferências em Interface e personalização; o tema Clássico continua
disponível. Os sons de navegação são sintetizados originalmente pelo SDL.

Menu rápido experimental: habilite por perfil em personalização e use F9 ou
Start + Select durante jogos RetroArch. A integração usa o pipe stdin privado,
sem abrir porta de rede; o menu nativo do RetroArch (F1) permanece disponível.
Não habilite em sessões importantes até validar pausa, retomada e compatibilidade.
O modo Hardcore permanece respeitado; não forçamos a gravação de estados.
A lista detalhada de conquistas continua no RetroArch/serviço online.
Perfis removidos são arquivados, não apagados definitivamente.

O boot usa janela borderless já visível, espera limitada pelo WM e recuperação
mais rápida para travamentos antes do primeiro quadro. ZRAM automática em
máquinas até 2 GiB se não houver swap; retrolinux.zram=0 opt-out.
Nenhuma garantia de redução até novo teste no mesmo hardware.
O Firefox mantém downloads ao voltar; a barra oferece fechamento voluntário.
A consulta de artes prioriza o espelho bem-sucedido no teste da R10.3.

Consulte TESTE-R11.md para os testes pendentes. A animação metálica final,
notificações integradas de conquistas e acabamento dos mockups permanecem
pendentes; esta é uma compilação de integração, não uma distribuição validada.

## R10.3 — desempenho, benchmarks e correção de miniaturas

- Screenshot nativo: busca direta em States do perfil ativo, inclusive subdiretórios por núcleo e sufixo .state.auto.png, com fallback para a pasta configurada no RetroArch. O histórico não precisa ter registrado uma imagem anteriormente. Miniaturas de estados anteriores continuam disponíveis; X11 permanece como fallback de captura ao sair. Não altera datas, saves ou configurações de retomada.
- Criação e exibição da janela instrumentadas separadamente. O SDL não tenta inibir o protetor de tela do menu (a sessão já configura o X11). Ambiente de ativação D-Bus atualizado em segundo plano; supervisor registra canal de espera do menu durante boot. Hipóteses, sem garantia de eliminar os 25 s identificados na R10.2.
- Índice persistente por console, revalidado por timestamps dos diretórios, incluindo subpastas. F5/Y força nova varredura. Índice limitado a 16 MiB por console, gravado atomicamente, descartável; não contém ROMs. Alterações externas sem atualização de timestamp podem exigir F5.
- Modo jogo: reduz prioridade dos workers próprios, evita processamento de imagens/índice no thread de interface enquanto o filho estiver aberto. Novos downloads de artes aguardam a saída do jogo por até 60 s; uma transferência já em andamento pode terminar. Nenhum processo externo é suspenso ou morto. Áudio, rede, Bluetooth e controles preservados.
- Configurações > Desempenho: recomendação automática por CPU/RAM, perfil Hardware antigo opt-in aplica overrides temporários (sem mudar núcleos/saves/Hardcore), Equilibrado/Alta performance/Personalizado preservam preferências e permitem ajuste manual. No perfil antigo, alterações no RetroArch durante o jogo não são salvas automaticamente. Sugestões de núcleos por console; não há tuning específico comprovado para todos os núcleos.
- Interface: apresentação experimental via SDL acelerada, opcional no próximo login; canvas 2D continua por software. Fallback se inicialização falhar; supervisor mantém fallback Clássico/software em falhas repetidas.
- Benchmark sob demanda em Configurações > Desempenho: SHA-256, cópia de memória, 90 quadros do menu (média/p95/máximo, backend), teste de arquivo regular temporário de 16 MiB opcional (leitura com cache, escrita sincronizada), informações do hardware, GPU e energia quando disponíveis. Histórico dos últimos 30 e exportação JSON, resultados nos logs. Não é um teste de FPS da emulação nem teste bruto do HD; não usa ROMs.
- Auditoria de serviços e pacotes em Diagnóstico, CPU governor e swap quando disponíveis. ZRAM da R10.2 continua experimental, opt-in no boot. Não força governor, não remove firmware ou desabilita drivers/segurança. -LTO opcional no GerarISO.cmd; padrão -O2 genérico.
- Mesmos sete consoles, layout e tema Clássico. Fase visual R11 posterior. Validação gráfica e benchmarks reais após compilação.

## R10.2 — desempenho e captura (histórico)

- Janela principal sem bordas na resolução da tela, evitando a negociação fullscreen do X11. Se falhar, tenta fullscreen anterior; supervisor usa modo anterior junto com Clássico na recuperação. Para teste manual: `RETROLINUX_WINDOW_MODE=legacy retrolinux-menu`.
- Biblioteca indexada em worker único e cache em memória; F5/Y atualiza explicitamente, retornar do navegador/arquivos invalida o índice. Busca normaliza os nomes uma vez. Sem I/O pesado de indexação no thread de renderização.
- Imagens decodificadas em worker único, com limite de dimensão e cache LRU de 24 MiB (12 MiB em máquinas até 1,5 GiB). Texturas de texto em cache limitado a 4 MiB/128 entradas. Menu sem redesenho enquanto o jogo está aberto; espera de 200 ms pelo encerramento.
- Painel principal: alternância automática a cada seis segundos, pré-decodificação da próxima imagem, atualização de artes recebidas em segundo plano a cada dois segundos, pontinhos continuam interativos. Sem animação pesada e sem alterar o layout.
- Capturas: miniatura nativa primeiro; se ausente, helper X11 independente captura a janela do RetroArch em foco ao pressionar Esc, sem modificar atalhos. Só associa com novo estado até seis segundos da captura. Não grava teclas, não captura outras janelas, não funciona em Hardcore quando retomada estiver desativada. Saída só por controle ainda depende da miniatura nativa. A captura X11 é próxima do estado, não necessariamente o quadro exato. Pode depender do driver gráfico.
- Diagnóstico inclui Xorg e supervisor; coleta inicial de systemd/journal após primeiro heartbeat (ou 60 s se não responder). Evita consulta duplicada no startup. BlueZ e todos os drivers mantidos; Blueman passa a sob demanda apenas se sua ativação D-Bus for identificada na imagem. Não desabilita live-config ou ldconfig.
- ISO usa SquashFS zstd por padrão. Alternativas: `GerarISO.cmd -Compression xz` ou `GerarISO.cmd -Compression lz4`. Linux: `RETROLINUX_COMPRESSION=xz sudo -E ./build.sh`. Zstd normalmente favorece descompressão; tamanho final e boot dependem do hardware. Nenhuma instrução CPU específica (compilação -O2).
- ZRAM experimental na R10.3, **desativado por padrão naquela versão**. Acrescente `retrolinux.zram=1` à linha de boot para testar; usa LZ4, metade da RAM até 512 MiB (sem substituir swap existente).
- Renderer CPU-only permanece padrão. Aceleração do menu fica para avaliação isolada para não reintroduzir o gargalo anterior; a aceleração dos jogos não foi alterada.
- Não há mudança visual de tema, novos consoles, retirada de drivers ou redução de controles de segurança. Veja TESTE-R10.2.md.

## R10.1 — estabilidade e diagnóstico persistente (histórico)

- Mantém a interface e os sete consoles da R10. Nenhum serviço de emulação novo, nenhuma alteração no mecanismo de autosave/auto-load.
- Capturas: primeiro procura o PNG nativo junto ao estado realmente salvo. Para a saída em dois Esc com retomada ativa, usa um hotkey de screenshot temporário do próprio RetroArch no primeiro Esc, sem captura contínua, associando o PNG apenas se houver um novo estado a até 4 segundos da captura. A imagem é próxima do estado, não necessariamente o quadro exato. Configuração temporária restaurada ao encerrar. A saída exclusivamente por controle ainda depende da miniatura nativa. Hardcore não usa esse fallback.
- Artes: procura nome exato, aliases específicos (inclusive o Tetris Tengen), origem Libretro e repositório oficial por console no GitHub; se necessário, CRC32 local e DAT do Libretro (cartuchos/ZIP de até 64 MiB, NES com/sem cabeçalho). Não envia ROM nem CRC para serviços externos; baixa apenas o índice de metadados. Não escolhe uma variante ambígua. Verifica o PNG e limita dimensões/tamanho. Cache de tentativas por 24 h na busca automática; busca manual ignora esse prazo. A disponibilidade das imagens não é garantida pelo catálogo.
- Monitor independente do launcher com heartbeat por pipe não bloqueante, intervalos de 10 s (detalhado: 2 s). Mede etapas do boot, operações da interface, leitura/decodificação de imagens, renderização, eventos, troca de telas/perfis, biblioteca e retorno de aplicativos. Calcula média, máximo e p95 em janelas amostradas (até 200 eventos por operação). Tempo de entrada mede do processamento do evento à apresentação, não a latência elétrica do controle. Primeiro mapa de janela de Firefox/PCManFM é registrado. Emulação registra início/fim, núcleo, driver configurado, categorias de erros e resultado observado do save/captura; no modo detalhado registra a primeira mensagem de vídeo quando disponível. FPS real não é medido nesta revisão.
- CPU, memória disponível e swap, RSS/pico de memória por processo, CPU por processo, disco livre, pressão de CPU/memória/I/O e temperatura quando exposta. Consultas de boot, hardware e avisos do kernel são limitadas; journal depende das permissões do usuário. Journal persistente limitado a 32 MiB (runtime: 8 MiB).
- Watchdog: alerta após 45 s sem resposta do menu (180 s durante inicialização); tenta reiniciar após mais 30 s apenas se não houver aplicativo filho. Após três falhas consecutivas, usa Clássico temporariamente, sem alterar a preferência. Não mata emuladores nem instalador. Falhas de apresentação consecutivas provocam reinício supervisionado. Configuração retroarch claramente ausente/corrompida pode ser recuperada a partir de backup privado válido, preservando a versão danificada. Não restaura configurações sem backup válido.
- Logs em `~/RetroLinux/Diagnosticos/`: sistema, interface, desempenho, emuladores, falhas e artes. Cada categoria tem 512 KiB por arquivo e até três anteriores (até aproximadamente 12 MiB de registros locais). Eventos críticos sincronizados em disco; os outros são sincronizados periodicamente. Em disco sem espaço a gravação é interrompida para preservar dados. Sem conteúdo de ROMs, arquivos de credenciais ou argumentos de processos no ZIP. Informações de hardware e nomes de jogos podem aparecer.
- Configurações > Diagnóstico: atualizar, ativar coleta detalhada, escolher destino externo montado e exportar diagnóstico completo ZIP. No modo instalado e Live com persistência, logs locais sobrevivem ao reboot; no Live comum selecione mídia externa **antes** da falha. Em reinício sem persistência, remonte a mesma mídia e selecione o destino novamente para incluir seus registros anteriores. Perda abrupta de energia pode perder eventos ainda não sincronizados; disco físico com defeito pode impedir gravação.
- Testes Python e shell (incluindo supervisor simulado) executados no ambiente de preparação; C++ checado sintaticamente com declarações substitutas, sem compilação/renderização real SDL. Captura, download real e overhead do monitor precisam de validação na ISO compilada.

## R10 — Horizonte, biblioteca e perfis (histórico)

- Tela A: seis atalhos empilhados (Jogos, Emuladores, Conquistas, Perfis, Arquivos e Navegador) e painel do último jogo do perfil ativo. Cada atalho abre uma tela independente; o painel percorre as imagens locais a cada cinco segundos. Clique no jogo para abrir novamente e nos pontos para mudar a imagem.
- Tela B: configurações em blocos de tamanhos variados; inclui todos os ajustes da R09, biblioteca e artes, energia e instalação em modo Live. Tema Clássico restaurável.
- Jogos: lista de todos os consoles ou de um console selecionado em Emuladores, com detalhes e imagem; segunda página com grade de capas. A seleção é mantida ao alternar. Filtro de console, busca textual, ordem por nome, recentes ou mais jogados (tempo acumulado), favoritos por perfil e atualização manual.
- Perfis locais: Jogador é o padrão (preserva o caminho de saves e a configuração anteriores); perfis adicionais têm conta RetroAchievements, núcleos, preferências RetroArch, estados, saves, histórico e favoritos próprios. Jogos, BIOS, downloads e artes são compartilhados. O perfil ativo é lembrado. Não são contas Linux isoladas por segurança, nem exigem senha.
- Artes: PNG ou BMP em `RetroLinux/Capas/<console>/<nome do jogo>.png`, `Artes` (captura/snapshot de catálogo) e `Titulos`. Até 8 MiB e 2048 x 2048 para PNG (BMP: 1024 x 1024). A busca opcional usa as miniaturas oficiais Libretro, corresponde pelo nome exato e não baixa ROMs. Busca em lote nas configurações ou automática após jogar, desabilitada por padrão. Sem busca de rede no boot.
- O RetroArch recebe `savestate_thumbnail_enable = "true"`. O menu registra a miniatura real quando o núcleo/RetroArch a grava ao salvar um estado; se não houver miniatura, usa artes ou marcador genérico. A geração no autosave e a retomada precisam ser testadas no hardware, especialmente em Hardcore.
- Conquistas: a tela mostra a conta do perfil e permite configurar ou consultar suas conquistas no site RetroAchievements via Firefox com barra Voltar. Não há sincronização nativa de placar no launcher nesta revisão.
- Controles: setas/D-pad/analógico; A/Enter abre, B/Esc volta; LB/Q e RB/E alternam páginas; X/F marca favorito; Y/F5 recarrega. Start/F10 abre energia (Start ao soltar); Start+Select/F8 abre perfis. Busca textual e criação de nomes usam teclado. Mouse: clique em abas ou atalhos; clique duas vezes em um jogo para abrir.
- Continua CPU-only, SDL2 canvas da R08.3, com cache limitado de imagens e redesenho sob demanda. Inclui SDL2_image para PNG/BMP; sem browser embutido, novos serviços no boot ou remoção de drivers/segurança. PCManFM, Firefox ESR e ZIP/RAR/7z mantidos.
- O build gera prévias `dist/preview/{horizonte,classic,configuracoes,biblioteca,capas}.bmp` com nomes fictícios para os testes. Não há jogos incluídos.
- Testes unitários e scripts podem ser rodados separadamente. A compilação real SDL/ISO e a validação visual precisam ocorrer no Docker Debian do Windows; o ambiente de desenvolvimento desta entrega não tem os cabeçalhos SDL2/SDL2_ttf/SDL2_image.

## Otimização R08.3

- Diagnóstico R08.2 no VirtualBox Live: 44,674 s para o boot do Linux e 52,809 s para o menu. A criação do renderer demorou 51,651 s, ou 97,8% do tempo do menu.
- O menu agora usa um canvas SDL2 de 1280 x 720 em RAM com renderer por software, apresentado na superfície nativa da janela. A aceleração 3D do framebuffer do SDL fica desativada exclusivamente no processo do menu; o RetroArch e os demais aplicativos mantêm seus drivers e configurações.
- Escala proporcional, barras pretas quando necessário e mapeamento de mouse para a resolução lógica preservados. O teste headless do build inclui redimensionamento e coordenadas.
- O diagnóstico registra a criação da superfície nativa e do renderer separadamente. Compare o tempo no mesmo VirtualBox, sem mudar suas configurações. A melhoria ainda precisa ser medida; não foi possível compilar SDL neste ambiente.
- A retomada dos jogos e a tela Hardware e drivers são mantidas.

## Correção R08.2

- Hardware e drivers agora abre uma janela GTK imediatamente, com botão Voltar, resultados progressivos e tempo limite individual em cada comando. Uma ferramenta ausente ou uma consulta lenta não impedem as demais. Nenhuma consulta requer root e nenhuma roda durante a inicialização.
- Diagnóstico: o menu registra separadamente SDL, TTF, janela, renderer, fontes/controles e primeiro quadro. O usuário mediu 67 segundos até o primeiro quadro no VirtualBox Live da R08.1; a R08.2 instrumenta essa demora, sem alegar uma redução de tempo ou modificar os serviços do sistema.
- Retomada automática de NES confirmada pelo usuário na R08.1; comportamento preservado.
- Teste: abra Configurações > Hardware e drivers, confira o botão Voltar e as seções PCI/USB, módulos e OpenGL. Compare o novo Diagnóstico e envie os tempos das fases. A interface gráfica ainda precisa ser validada em VM.

## Correção R08.1

O usuário recebeu a mensagem de que o núcleo NES não suporta save states. A investigação encontrou uma provável causa: a configuração criada pelo RetroLinux não incluía o diretório de metadados dos núcleos (`libretro_info_path`). O FCEUmm fornece suporte a estados, indicado também pelo arquivo .info do Debian. A R08.1 configura explicitamente o diretório, corrige perfis existentes ao abrir RetroArch, garante que a mesma configuração seja carregada pelo launcher e inclui o pacote libretro-core-info explicitamente. O build confere os metadados e binários dos 12 núcleos na imagem. A configuração de retomada permanece opcional e o modo Hardcore não é alterado. A retomada real precisa ser confirmada em VM; não foi reproduzida aqui.

Teste sem recompilar (R08): em Configurações > Controles e RetroArch, nas configurações de Diretórios, configure o diretório de informações dos núcleos para /usr/share/libretro/info e salve a configuração atual. Saia do RetroArch, confirme Retomar jogos ativado e teste Esc duas vezes e reabertura do mesmo jogo, sem reiniciar o Live.

## Novidades R08

- Menu **Energia** com Cancelar, Reiniciar e Desligar, operável por teclado, mouse e controle.
- Configurações > Retomar jogos: opção de salvar o estado ao sair normalmente (Esc duas vezes) e restaurá-lo ao abrir o mesmo jogo com o mesmo núcleo. Desativada para novos perfis; os existentes mantêm suas preferências até serem alteradas. Não deixa o jogo rodando em segundo plano.
- Exige espaço de armazenamento e suporte do núcleo a save states. Hardcore do RetroAchievements impede a retomada. A opção não apaga saves internos ou estados existentes. No modo Live sem persistência, os arquivos somem após reiniciar; no sistema instalado são mantidos.
- Master System, Nintendo 64 e Saturn incluídos no menu e em Configurações > Emuladores. Master System reutiliza os núcleos do Mega Drive (sem duplicar downloads); N64 e Saturn possuem dois núcleos cada.
- N64: Mupen64Plus-Next por padrão; ParaLLEl N64 como alternativa, com plugins gráficos legados disponíveis nas opções do núcleo. Saturn: Yabause (renderização por software) por padrão e Beetle Saturn como opção de maior precisão, mais exigente. Não há garantia de desempenho em PCs antigos; o suporte gráfico pode limitar especialmente N64 e Saturn.
- Saturn: Yabause aceita `saturn_bios.bin` (recomendado e necessário para M3U); Beetle Saturn requer BIOS da região, como `sega_101.bin` (Japão) ou `mpr-17933.bin` (EUA/Europa). Arquivos legalmente obtidos em RetroLinux/BIOS. Não são distribuídos na ISO.
- R07.1: instalação em disco e exclusão permanente confirmadas pelo usuário. Para excluir sem mover para a lixeira quando não houver espaço, use Shift+Delete e confirme cuidadosamente (irreversível).
- Veja TESTE-R08.md para testes da nova revisão.

## Hotfix R07.1

O log da R07 confirmou que o pacote squashfs-tools estava instalado, mas o hook de instalação abortou imediatamente após uma consulta de versão do unsquashfs. A consulta foi substituída por uma compactação e extração real de um arquivo temporário, com comparação do conteúdo. O mesmo teste é executado antes de baixar os pacotes no Docker e dentro do chroot. Permissões dos arquivos systemd também foram normalizadas para remover os avisos vistos no log do Windows. Nenhuma alteração de funcionalidade adicional foi feita.

## Novidades R07

- Corrigido o erro do Calamares na etapa unpackfs: squashfs-tools agora é instalado também no sistema Live, não apenas nas ferramentas externas de construção. A compilação confere executáveis, verifica o filesystem.squashfs após empacotamento e a interface verifica a leitura da imagem antes do particionamento. Inclui também ferramentas de ext4, Btrfs e rsync.
- Arquivos: a opção **Abrir compactado...** permite selecionar ZIP, RAR e 7z; duplo clique abre no Xarchiver. Incluídos unrar, 7zip e o codec RAR não livre do Debian (somente extração RAR, não criação). O build testa o formato 7z e verifica os decodificadores. Extraia as ROMs RAR/7z para a pasta do console antes de jogar.
- Configurações > Bluetooth abre Blueman para parear controles. BlueZ usa drivers nativos do kernel quando há adaptador compatível. Não há applet gráfico adicional lançado pelo menu de boot.
- Microcódigo Intel e AMD incluído e initramfs regenerado para hardware genérico. Firmwares adicionais Broadcom, Intel PRO/Wireless antigo, Marvell, MediaTek/Ralink, TI e Broadcom Ethernet.
- Configurações > Hardware e drivers apresenta dispositivos PCI/USB, drivers em uso, módulos, microcódigo, informações OpenGL e bloqueio de rádio. Coletado somente sob demanda.
- Não foram adicionados drivers proprietários de GPU. Os firmwares extras aumentam a imagem, mas não ficam todos em uso; o sistema carrega os dispositivos detectados.
- A R07 permanece experimental. Veja TESTE-R07.md. O tema alternativo ficou para uma revisão posterior.

## Novidades R06

- Configurações > RetroAchievements: ativação opcional, usuário, senha (oculta), modo Hardcore e notificações; Desconectar remove as credenciais da configuração principal. A validação online é feita pelo RetroArch ao abrir um jogo compatível. A configuração é privada (modo 0600, pasta 0700), mas a versão do RetroArch pode guardar senha/token em texto simples; não compartilhe essa pasta e evite reutilizar senhas. Não há serviço de conquistas rodando em segundo plano.
- Para senhas com aspas, barra invertida ou #, use Configurações > Controles e RetroArch e o menu interno de conquistas. Estas entradas são deliberadamente recusadas no formulário próprio para não corromper o formato do arquivo.
- Interface permanece SDL2. O menu minimiza/restaura a janela sem recriar a interface; aplicativos abrem no mesmo desktop, usando libwnck para receber eventos de janela. A barra Voltar minimiza o aplicativo sem encerrá-lo.
- O dicionário cracklib é gerado e verificado durante o build, com verificação novamente na abertura do instalador. A validação de senhas continua ativa. O login automático do usuário instalado permanece pré-selecionado no Calamares.
- A sessão tenta iniciar auxiliares em segundo plano; o renderer de software é escolhido diretamente no VirtualBox. Configurações > Diagnóstico mostra tempos de boot, uso de RAM e serviços mais demorados, sem exibir credenciais.
- Live sem persistência perde preferências e downloads ao desligar; instale em disco ou configure armazenamento persistente para mantê-los.
- Esta revisão ainda não foi testada integralmente no VirtualBox. Veja TESTE-R06.md.

## Novidades R05: seleção de emuladores

Em Configurações > Emuladores, selecione um núcleo por console e clique em Salvar.
A preferência é salva no perfil local e usada na próxima abertura do jogo.
Os núcleos originais permanecem como padrão: FCEUmm, Genesis Plus GX, Snes9x 2010 e PCSX ReARMed.
As alternativas são QuickNES, PicoDrive, Snes9x e Beetle PSX, respectivamente.
Beetle PSX requer BIOS compatível, obtida legalmente, em RetroLinux/BIOS.
Os save states de núcleos diferentes podem ser incompatíveis; use saves internos do jogo e faça backup antes de trocar.
O RetroAchievements pode ser configurado pelo próprio RetroArch em Configurações > Conquistas.
Para SNES e PS1, prefira Snes9x e Beetle PSX se desejar conquistas; os núcleos leves originais não são oficialmente suportados pelo serviço.
A R06 inclui a configuração dedicada de conta, revisão de transições e correção do dicionário de senhas.

## Correção R04: tela preta na inicialização

A R02 abriu corretamente no VirtualBox, mas a R03 apresentou tela preta. A R04 mantém os recursos da R03 e remove a configuração de associação de arquivos em tempo de login; a associação ZIP e o libfm são preparados na imagem. O áudio é iniciado em segundo plano e a interface usa renderização por software no VirtualBox. O log registra cada fase e mostra um aviso após três falhas do launcher. A causa específica da tela preta ainda não foi confirmada por log interno do Linux.

## Novidades R03

- Xarchiver, ZIP e Unzip incluídos. Em Arquivos, clique duas vezes em um ZIP ou use **Abrir ZIP...** na barra, depois escolha a opção de extrair no Xarchiver.
- Arquivos e Navegador recebem uma barra no topo com **Voltar ao menu**. O retorno não encerra o aplicativo: downloads e extrações podem continuar em segundo plano. Reabra o mesmo item para voltar à janela existente.
- A barra é operada com mouse; controle físico e atalho global de teclado ainda não foram testados nesta revisão.
- Recursos e correções anteriores, incluindo a instalação opcional e login Live, foram mantidos.

## Correção R02: login Live

A primeira ISO abriu o LightDM, mas não aceitou as credenciais. A revisão adiciona explicitamente o pacote user-setup, que o Debian live-config usa para criar o usuário Live, e libpam-systemd. A criação da conta é verificada na montagem da ISO e, se necessário, o serviço de inicialização cria a conta temporária retro antes de abrir a interface. Essa contingência só roda com boot=live e a mídia Live detectada; o sistema instalado não recebe essa conta automaticamente. Se excepcionalmente for exibida a tela de login, teste retro / live. Não use a mesma senha para a conta instalada.

## O que está implementado

- Menu nativo em C++17/SDL2 (sem desktop completo).
- Sete bibliotecas de jogos, varredura recursiva e navegação por teclado, mouse e controles reconhecidos pelo SDL.
- RetroArch aberto diretamente no jogo; retorno ao menu quando o processo termina.
- Acesso a arquivos (PCManFM), Firefox ESR e configurações de rede, áudio, tela e emuladores.
- Acesso opcional ao instalador gráfico Calamares, somente em sessão Live (experimental).
- LightDM/Openbox por trás do menu: sessão Live do usuário local `retro`, login automático, sem executar navegador como root.
- Configuração padrão: shaders desligados, resolução interna padrão dos núcleos, áudio PulseAudio, save states opcionais e combinação Start + Select para sair.

Os controles e o desempenho real ainda precisam ser testados em máquinas físicas.

| Plataforma | Núcleo | Pasta |
|---|---|---|
| NES | FCEUmm | Jogos/NES |
| Mega Drive | Genesis Plus GX | Jogos/MegaDrive |
| SNES | Snes9x 2010 | Jogos/SNES |
| PS1 | PCSX ReARMed | Jogos/PS1 |
| Master System | Genesis Plus GX | Jogos/MasterSystem |
| N64 | Mupen64Plus-Next | Jogos/N64 |
| Saturn | Yabause | Jogos/Saturn |

Os doze núcleos são obtidos do servidor oficial Libretro durante a compilação, utilizando cache local e registro SHA-256. O arquivo de hashes registra o conteúdo baixado, não comprova a autenticidade sozinho. O script usa HTTPS, verifica o ZIP e a arquitetura ELF. Os binários nightly podem mudar entre compilações; guarde o cache se quiser repetir as mesmas versões.

## 1. Gerar a ISO no Windows com um clique (recomendado)

**Pré-requisitos:** Docker Desktop instalado e aberto, usando Linux containers, conexão com Internet e espaço livre. Reserve cerca de 25 GB para o armazenamento do Docker durante a compilação e, de preferência, 4–8 GB de RAM para o Docker. O tamanho real pode variar.

1. Extraia o ZIP inteiro.
2. Abra o Docker Desktop e aguarde ficar disponível.
3. Clique duas vezes em `GerarISO.cmd`. Também pode executar `.\GerarISO.cmd` no PowerShell dentro da pasta.
4. Aguarde o resultado; não feche a janela nem interrompa o Docker durante a compilação.

O script constrói um ambiente Debian 13 amd64, instala as ferramentas, baixa os doze núcleos e perfis de controle, compila o menu, monta a ISO, confere suas entradas BIOS e UEFI e verifica o SHA-256 depois de copiá-la para o Windows. Cada execução salva em `dist/<data-hora>-<id>/`:

- RetroLinux-0.1-R12.1-amd64.iso
- RetroLinux-0.1-R12.1-amd64.iso.sha256
- build.log
- docker-build.log
- boot-report.txt
- live-check.txt

O script não grava pendrive nem altera outros containers. Usa um container temporário com `--privileged` porque live-build precisa montar o chroot. **Execute apenas com o Docker Desktop local e se confiar no código e nas fontes.** Não monta pastas ou unidades do Windows nem o socket Docker; a imagem é copiada ao final. O .cmd permite executar o script PowerShell apenas nesse processo, sem alterar a política global. Uma imagem de compilação própria fica no cache para acelerar novas execuções. Em caso de erro, o script salva logs se o container foi criado; a janela também permanece aberta. Se o Docker bloquear operações privilegiadas, use a alternativa Debian abaixo.

A automatização Docker e o instalador são experimentais, pois ainda não foram executados de ponta a ponta neste ambiente.

### Gerar a ISO no Linux pelo Docker

Com Docker Engine instalado e em execução (Ubuntu ou outra distribuição com Docker Linux amd64):

```bash
bash GerarISO.sh
```

O script usa o mesmo ambiente Debian 13 do Windows e verifica o SHA-256 no fim. O resultado fica em `dist/<data-hora>-<id>/`.

### ISO privada para testes com ROMs próprias

Crie `roms-test/NES` e `roms-test/N64` e coloque somente arquivos que você tem autorização para usar. Essas pastas são ignoradas pelo Git e pelo contexto Docker. Para incluí-las apenas em uma ISO privada de teste:

- Windows (PowerShell): `.\GerarISO.cmd -PrivateTestRoms`
- Linux: `bash GerarISO.sh --private-test-roms`

A saída recebe o sufixo `PRIVATE-TEST`; não a distribua. A compilação normal não incorpora ROMs.

## 2. Desenvolvimento no Windows via WSL ou VM

O editor pode ser VS Code no Windows. Para compilar, use Debian 13 amd64 no WSL2 ou uma máquina virtual Debian (a opção mais confiável para gerar a ISO). Não é necessário trocar o Windows do seu computador.

No PowerShell:
```powershell
wsl --install -d Debian
wsl -l -v
```
Após a instalação e reinicialização se solicitada, abra o terminal Debian. Confirme `cat /etc/os-release` (deve indicar Debian 13/trixie) e `uname -m` (x86_64). Se a distribuição instalada for outra versão ou as montagens falharem, use a VM Debian 13.

Extraia o ZIP com o Explorador do Windows. Copie a pasta para a área Linux, por exemplo, supondo que foi extraída em Downloads:
```bash
cp -a /mnt/c/Users/SEU_USUARIO/Downloads/RetroLinux ~/RetroLinux
cd ~/RetroLinux
chmod +x build.sh scripts/*.sh tests/*.sh
sudo bash scripts/install-build-deps.sh
```
Ajuste SEU_USUARIO e o caminho de acordo com seu Windows. Não compile a ISO dentro de /mnt/c; a árvore de compilação precisa de permissões e symlinks Linux.

Para editar os arquivos no VS Code, abra essa pasta usando a extensão WSL (no terminal: `code .`, caso o VS Code esteja configurado). Para testar apenas o menu:

```bash
make
make test
./retrolinux-menu --windowed
```
A interface gráfica precisa de WSLg ou de uma sessão X11. `make test` funciona sem monitor. O modo windowed permite sair com Esc e bloqueia o desligamento do computador. Não instala nada no Windows. Para navegar com um joystick via WSL, pode ser necessária a passagem USB; faça o teste definitivo numa VM ou no equipamento real.

## 3. Gerar a imagem sem Docker

Recomendação para a VM: Debian 13 amd64, 4 núcleos, 4–8 GB de RAM e 25 GB de disco livre. Rede durante a compilação é obrigatória. Não são requisitos para os PCs de destino.

No diretório do projeto, execute:
```bash
sudo bash scripts/install-build-deps.sh
sudo bash build.sh
```

Saídas esperadas:
- dist/RetroLinux-0.1-R12.1-amd64.iso
- dist/RetroLinux-0.1-R12.1-amd64.iso.sha256
- dist/build.log

O build usa live-build, cria uma área isolada .build e não grava nenhuma unidade física. Se o WSL não permitir montagens ou chroot, execute os mesmos comandos em uma VM Debian. O tempo e o tamanho final variam conforme downloads, drivers e hardware.

Para reconstruir, após salvar os logs que desejar:
```bash
sudo bash scripts/clean-build.sh
sudo bash build.sh
```

## 4. Teste antes de usar em PC antigo

1. Crie uma VM Linux 64-bit com 2 GB de RAM e anexe a ISO à unidade óptica virtual. Teste BIOS legado e UEFI (sem Secure Boot inicialmente).
2. Confirme a inicialização automática do menu, abertura e fechamento de Arquivos, Navegador e Configurações.
3. Selecione o disco/pendrive correto no Rufus no Windows, escolha a ISO e grave em modo DD se solicitado. **A gravação apaga os dados da unidade selecionada.** Não selecione o disco do sistema.
4. Inicialize o computador antigo pelo pendrive. Hardware x86 de 32 bits não é suportado nesta versão.
5. Teste controle USB, áudio, vídeo, Wi-Fi e um jogo próprio de cada plataforma. Teste N64 e Saturn por último, pois são mais exigentes.

A ISO é Live: inicializa o menu de jogos diretamente. Ela não altera o disco interno por padrão. O gerenciador de arquivos pode acessar discos e permitir gravações voluntárias.

### Instalação opcional (experimental)

No menu principal, abra **Configurações > Instalar RetroLinux no computador**. Essa opção aparece apenas na sessão Live. Há um aviso prévio e uma etapa de revisão/confirmação no Calamares, baseado no perfil oficial do Debian.

- Para instalar, conecte a máquina à Internet (são necessários repositórios Debian para o bootloader).
- Teste **primeiro em uma VM com disco virtual descartável**; a R08 ainda não passou por teste de instalação ponta a ponta.
- No instalador, confira o disco de destino, o particionamento e as operações listadas. Não prossiga se houver dados que precise conservar. Faça backup. Instalação em paralelo com outro sistema não foi validada.
- Crie uma conta e senha para manutenção. A opção de login automático está pré-selecionada e pode ser desmarcada.
- Após a instalação concluída com sucesso, desligue, retire o pendrive e inicie pelo disco instalado.
- Jogos, BIOS e saves adicionados ao armazenamento Live não são transferidos automaticamente para o disco instalado; copie-os posteriormente.

Não há instalação automática, seleção automática de disco ou comandos de formatação no launcher. O Calamares faz somente as operações que o usuário escolher e confirmar.

## 5. Jogos e persistência

O menu procura jogos em `~/RetroLinux/Jogos` por padrão:

```
RetroLinux/
  Jogos/
    NES/          .nes .fds .zip
    MegaDrive/    .md .gen .smd .bin .zip
    SNES/         .sfc .smc .zip
    PS1/          .cue .chd .pbp .m3u .iso
    MasterSystem/ .sms .sg .zip
    N64/          .n64 .z64 .v64 .zip
    Saturn/       .cue .chd .iso .m3u .ccd
  BIOS/
  Saves/
  States/
  Downloads/
```

Coloque jogos legalmente obtidos nas respectivas pastas e pressione Y no controle (ou F5) para atualizar. PS1: copie .cue e todos os .bin associados juntos; o menu não lista .bin isolado para evitar duplicatas. Para múltiplos discos, .m3u pode ser usado, mas os discos individuais também podem aparecer. BIOS fornecida pelo usuário deve entrar em BIOS/; consulte a documentação do núcleo quanto aos nomes e regiões. NES/FDS também pode requerer BIOS.

Por padrão, a sessão Live armazena alterações somente temporariamente. Para salvar os arquivos, configure uma partição ext4 de persistência com rótulo `persistence`, contendo na raiz o arquivo `persistence.conf` com a linha:

```
/home
```

Isso mantém os arquivos e as configurações do usuário; configurações do sistema (por exemplo, algumas redes Wi-Fi) podem não persistir. Crie essa partição usando um disco virtual separado durante o teste. A ISO está configurada com o parâmetro de boot persistence. Se não houver uma partição válida, os dados serão perdidos ao desligar. Uma segunda unidade USB para os jogos e backup também é recomendada. Não redimensione ou formate o disco interno sem backup. A instalação opcional pelo Calamares é alternativa à persistência Live; a instalação da R08 ainda precisa ser validada.

## 6. Controles

- Direcional/setas: navegar.
- A/Enter: abrir.
- B/Esc: voltar.
- Y/F5: atualizar.
- Start+Select no jogo: encerrar RetroArch e voltar ao menu (dependendo do mapeamento do controle).
- F1 no jogo: abrir menu rápido RetroArch; Esc duas vezes: sair (configuração padrão do RetroArch).
- Navegador, gerenciador de arquivos e configurações gráficas são operados com teclado/mouse.

Controles genéricos não reconhecidos pelo SDL podem exigir mapeamento adicional; os perfis RetroArch vêm da coleção oficial udev.

## 7. Limites e manutenção

- Versão experimental: o usuário confirmou compilação, boot e instalação da R07.1 e execução de NES em revisão anterior. A R08 ainda requer compilação da ISO e teste de jogos, especialmente em hardware real.
- Meta inicial: PC x86-64 com 2 GB de RAM para jogos e browser básico, preferencialmente 4 GB para navegador moderno. O consumo, espaço da ISO e tempo de boot ainda não foram medidos.
- O login é automático. Não se trata de um sistema para guardar dados sensíveis, nem de uma distribuição endurecida. Mantenha o navegador e os pacotes atualizados reconstruindo a ISO periodicamente. Não use o sistema se estiver desatualizado.
- O menu não instala programas adicionais. Para uso Live, atualizações de núcleos e do sistema são feitas recriando a imagem. Uma instalação em disco tem conta administrativa e pode atualizar os pacotes Debian pelos repositórios oficiais.
- Os núcleos e programas de terceiros têm suas próprias licenças; confira os respectivos termos, especialmente se pretende redistribuir a ISO. Os scripts não incluem as ROMs ou BIOS comerciais.

## 8. Referências técnicas

- Debian Live Manual: https://live-team.pages.debian.net/live-manual/html/live-manual/
- live-build trixie: https://manpages.debian.org/trixie/live-build/lb_config.1.en.html
- RetroArch: https://docs.libretro.com/
- Mupen64Plus-Next: https://docs.libretro.com/library/mupen64plus/
- ParaLLEl N64: https://docs.libretro.com/library/parallel_n64/
- Yabause: https://docs.libretro.com/library/yabause/
- Beetle Saturn: https://docs.libretro.com/library/beetle_saturn/
- Núcleos Libretro amd64: https://buildbot.libretro.com/nightly/linux/x86_64/latest/
- Autoconfig: https://github.com/libretro/retroarch-joypad-autoconfig

- Calamares no Debian 13: https://packages.debian.org/trixie/calamares-settings-debian
- Docker: https://docs.docker.com/engine/containers/run/

## R12.2 – organização e diagnóstico completo

A Tela B reúne Sistema, Vídeo e áudio, Conectividade, Controles, Jogos e
emuladores, Personalização, Diagnóstico e Manutenção. O botão Voltar retorna
à categoria anterior; seletores não alteram valores até confirmar a escolha.

Em Diagnóstico, execute o relatório completo (inclui benchmark), consulte o
resultado e histórico, exporte o ZIP local ou configure o envio autorizado.
Relatórios de falha automáticos incluem o último diagnóstico disponível,
sem repetir benchmarks em segundo plano. O histórico local retém até 15
execuções; o envio remoto transmite somente os campos filtrados, não os
logs brutos. Para receber os campos novos, reimplante o Apps Script atualizado
em integrations/google-apps-script. Consulte tests/VALIDACAO-R12.2.md.

## R12.3 – ergonomia, conectividade e estabilidade

- Setas clicáveis nas bordas apenas no menu principal: Início, Apps e Configurações. A biblioteca mantém seus próprios seletores.
- Q/E, PgUp/PgDn e Tab/Shift+Tab alternam páginas. Enter do teclado numérico
  também confirma; F5 atualiza submenus. O menu solicita foco após o loading
  e ao ser clicado (sem capturar teclas de aplicativos em execução).
- Horário: systemd-timesyncd e tzdata explícitos, serviço habilitado na imagem,
  autorização restrita a administrador local ativo ou sessão live e confirmação
  do resultado. O painel distingue serviço habilitado de relógio sincronizado;
  use o item de sincronização ou F5 para atualizar após conectar à rede.
- O estado do relógio entra no diagnóstico local. Testes de backend simulados
  aprovados; a validação da janela SDL, do foco real e do NTP depende do boot.
- Menu rápido: correção do PID na rotina de leitura de entrada; F10 e botão
  Guide (quando disponível) abrem o menu, Start+Select mantém o seletor de perfil.
- Perfis: clicar no cartão seleciona, sem fechar a tela; ações explícitas de
  editar, alterar emblema, ver estatísticas e usar perfil. Editar não muda o perfil ativo.
- Touchpad: tapping habilitado no libinput e na sessão X11; touchscreen
  traduzido pelo SDL para clique único. Verificação em hardware pendente.
- Teclas multimídia globais do notebook via Openbox: volume acima/abaixo,
  mudo, microfone mudo e brilho do painel interno. Ajustes em passos de 5%,
  sem serviço residente, sem sudo interativo. Brilho depende do backlight
  exposto pelo kernel; teclas controladas pelo firmware não são remapeadas.
- Envio remoto, criação/edição/arquivamento de perfil, atualização e
  recuperação usam os submenus SDL. Emblemas e estatísticas mantêm telas
  próprias, vinculadas à galeria de perfis. Os estados booleanos são
  formatados como Ativado/Desativado sem mudar o protocolo de seleção.
- Os seletores de arquivos, autorização administrativa, instalador e
  operações externas de manutenção continuam usando seus componentes
  dedicados. O envio permanece opt-in, com confirmação e filtro de dados.
- Energia voltou à página Configurações, no último bloco inferior direito. A opção
  pode ser acionada por mouse, teclado ou controle. Reiniciar e Desligar
  mantêm a confirmação, som e animação. Instalar no computador aparece
  somente no modo Live e abre o instalador existente com aviso de backup
  e particionamento. O acesso pelo menu Sistema/Manutenção permanece.

- Relógio de 24 horas no cabeçalho e no menu rápido; botões e abas
  mantêm a mesma identidade visual. Os seletores exibem textos em português
  e identificam o modo atual dos monitores.
- O relatório local usa a versão R12.3. O transporte do relatório remoto
  mantém a extensão R12.2 para compatibilidade com o Apps Script já implantado;
  não é necessário publicar uma nova URL.
- No Docker, `make test` e `make preview` executam antes de gerar a imagem.
  As prévias Cairo são apenas para revisão de layout, com dados simulados.

## R12.4 — estabilidade, interação e diagnóstico

- Cabeçalho centralizado e segmentos curvos P1–P4. Selecione o perfil
  pelo emblema correspondente no cabeçalho.
- Teclado virtual com direcional, analógico, A, Start (confirmar),
  B (cancelar), mouse/toque e caracteres especiais. Senhas não são registradas.
- Menu rápido do RetroArch: único painel GTK/Cairo, seletor de perfil e
  confirmação de saída desenhados no mesmo canvas. Start + Select de outro
  controle alterna o jogador mesmo durante seleção de perfil. P1 muda de
  perfil ao sair do jogo; associação de P2–P4 é local e imediata.
- Microanimações de teclado, seletores, energia, perfis e menu rápido;
  animação original de boot preservada.
- Telemetria de sessão com leitura de /proc e contadores DRM por processo
  quando expostos. Amostras a cada 5 s, temperatura/GPU a cada 10 s,
  intervalo de 20 s sob pressão. Sem benchmark ou rede iniciados pelo
  coletor durante jogos. FPS/frame time só quando o emulador reporta
  explicitamente medições; disponibilidade varia. Emuladores standalone
  podem iniciar subprocessos e o PID do lançador nem sempre representa o
  renderizador. Não confundir a vazão de renderização do benchmark com FPS
  de jogo. Nenhuma promessa de impacto zero sem medição em hardware real.
- Diagnóstico remoto R12.4 acrescenta métricas numéricas filtradas e
  eventos de sessões. O ZIP local mantém relatórios integrais e logs e
  inclui o JSON filtrado que pode ser enviado ao receptor. Nenhum nome
  de ROM, SSID, senha, caminho ou número de série é adicionado ao transporte.
  O usuário deve atualizar o código do Google Apps Script com
  `integrations/google-apps-script/RetroLinux_R12_Relatorios.gs`
  (editar a implantação existente como nova versão para manter a URL /exec).
  O receptor anterior continua aceitando o formato básico, mas descarta
  a extensão R12.4. Envio permanece opt-in.
- Atualizador: simulação APT sem remoção/instalação externa, verificação
  de pacote instalado, checkpoint anterior, tentativa de recuperação
  automática e histórico. Exige repositório e chave pública confiáveis;
  não altera a pasta de jogos, perfis, saves ou preferências do usuário.
- O gerador executa os testes antes do live-build e gera
  `dist/quality-tests.log` e `dist/quality-report.json`.
  Para comparar com a mesma máquina/configuração, informe uma referência
  de benchmark via RETROLINUX_QUALITY_BASELINE no ambiente de build.
  Não se usa a diferença de FPS de máquinas diferentes como regressão.
- Consulte TESTE-R12.4.md para os cenários a conferir em hardware.

## R12.5 — experiência de console

A R12.5 é cumulativa: inclui as correções de R12.4 de navegação, menu rápido,
indicadores de jogadores, animações e diagnóstico técnico. O fluxo inicia
diretamente na interface Horizonte; não requer configuração inicial.

- **RetroAchievements:** usuário + senha, autenticação explícita, token local,
  estado da última verificação, modo Hardcore e opção de desconectar. A chave Web
  API é opcional e fica em Estatísticas avançadas; não é necessária para jogar
  com conquistas. Sem serviço adicional durante o jogo.
- **Apps > Downloads:** central de arquivos, estado dos downloads Firefox
  (parciais), progresso e falhas recentes do WebKit, importador e pendências.
  O WebKit grava em arquivo parcial e publica o resultado após concluir.
- **Jogos:** Y, F7 ou botão direito abre ações do jogo: jogar, retomar estado
  automático quando disponível, favoritos, estatísticas, conquistas, saves e
  ajustes por jogo. Excluir exige confirmação; jogos multidisco continuam sendo
  organizados pelo gerenciador de arquivos.
- **Saves:** data, tamanho, captura PNG nativa quando existente, cópia/exportação,
  restauração para estado automático com backup e exclusão confirmada.
- **Armazenamento:** consulta de espaço livre e estimativas limitadas por pasta.
- **Controles/perfis:** teste SDL de eixos e botões, sensibilidade, associação
  exclusiva de perfis, criação para P2–P4 sem alterar P1, visitante temporário.
  Reordenar associação não remapeia a porta física do emulador.
- **Multiplayer local:** o dono da sessão mantém saves e RetroAchievements.
  Participantes reconhecidos têm estatísticas locais separadas, sem atribuição
  artificial de conquistas. O tempo é aproximado de presença na sessão (não
  cronômetro de atividade contínua do jogador).
- **Menu rápido:** recuperação de controle desconectado, reconexão por GUID
  quando inequívoca; permitir continuar sem controle. Recursos de pausa e
  retomada dependem do emulador, e a integração é para RetroArch.
- **Aplicativos personalizados:** Y/F7/botão direito abre edição, motor, ícone,
  ordem, limpeza de dados e remoção com confirmação.
- **Sistema:** configuração inicial opcional, opções avançadas, informações
  do sistema e suspensão somente quando logind informa suporte.
- **Relatórios:** o receptor em integrations aceita as versões anteriores,
  R12.4 e R12.5. Para preservar a extensão técnica de R12.5 no e-mail, atualize
  o Google Apps Script com o arquivo incluído; mantenha sua URL implantada.

Veja TESTE-R12.5.md. As novas telas usam o renderer SDL existente; testes reais
do compilador/SDL, autenticação remota e hardware são necessários antes de
considerar a versão estável.

## R12.6 — simplificação e confiabilidade
- Central de downloads com transferências WebKit independentes, progresso/velocidade, estados finais e atualização enquanto a tela está aberta. Firefox exibe arquivos incompletos e bytes disponíveis.
- Teclado virtual retém a sessão de digitação ao alternar entre controle, mouse e teclado. Campos secretos permanecem mascarados.
- Jogadores secundários começam como visitantes; o editor de perfil reúne nome, emblema, estatísticas e conta individual.
- RetroAchievements: quatro opções principais, login real por senha com token local e Hardcore. Consulta de conquistas por jogo via Web API (chave opcional para consulta; sem ela use o site oficial).
- Importador reconhece nomes/tamanhos de BIOS e coloca firmware fornecido pelo usuário na pasta compartilhada. Importações desconhecidas permitem confirmar BIOS como destino, sem selecionar console.
- Diagnóstico completo: gerar, enviar (opt-in), consultar; ajustes e exportação em Mais opções. O receptor Google Apps Script também aceita a extensão técnica R12.6. Novos eventos de teclado e transferências não incluem texto digitado, URL ou nome de arquivo.
- Navegação de categorias com rótulos mais curtos e seleção consistente. Nenhum novo processo de coleta durante jogos.

Consulte TESTE-R12.6.md para compilação e matriz de testes.

## R12.7 — Central de conquistas nativa

Atualização cumulativa da R12.6. A integração usa o token de sessão obtido no login oficial do RetroAchievements, com os endpoints do protocolo rcheevos (`login2`, `allprogress`, `gameinfolist`, `achievementsets` e `unlocks`). Não há campo de chave Web API nem necessidade de cadastrar credenciais adicionais.

- Tela de jogos com título, console, progresso, arte oficial quando disponível e pontuação real da conta; tela individual com emblemas, descrição, pontos e estado casual/Hardcore/bloqueado, incluindo conjuntos complementares oficiais.
- Cache privado por perfil e leitura offline; resultados com cobertura parcial são identificados. A sincronização inicial consulta os consoles do RetroLinux; ao sair de um jogo compatível, atualiza o console jogado. Não é exigida autenticação do visitante.
- O menu rápido consulta o jogo que o RetroArch identificou pelo ID oficial. A consulta de rede ocorre sob demanda com o menu pausado; os demais dados são consultados fora do jogo. O emulador utiliza a conta do P1, não a dos demais controles.
- Notificação nativa de desbloqueio no canto superior direito do RetroArch e som do motor de conquistas quando suportados pelo núcleo e pelos recursos instalados. Os ajustes de sons e notificações da interface são respeitados.
- Pontos no perfil, atualização assíncrona, imagens sob demanda e condições de erro sem segredos nos relatórios. Datas de desbloqueio não são inventadas: o endpoint de unlocks retorna IDs.
- A interface apenas consulta dados de conquistas; a concessão continua exclusivamente no emulador, conforme as regras do RetroAchievements. Núcleos e jogos sem suporte não recebem conquistas fictícias.

Consulte TESTE-R12.7.md para validar em hardware real. As prévias SDL utilizam exclusivamente dados fictícios para testar a renderização.

## R13 — Estabilidade, desempenho e testes rumo à 1.0

A identidade visual, os perfis, os saves e os consoles existentes foram mantidos. A loja de jogos fica para depois da versão 1.0.

### Diagnóstico de jogos

O coletor nativo é empacotado como `/usr/local/libexec/retrolinux-libretro-meter.so`. Ele encaminha a API Libretro ao núcleo original e observa `retro_run` e os callbacks de vídeo/áudio. A coleta usa um buffer de 4.264 bytes, sem ler pixels, sem chamadas de rede e sem criar um overlay. As amostras e o resumo final entram nos diagnósticos persistentes. Os intervalos acima de 500 ms são contados separadamente (pausa ou travamento); não são escondidos nem confundidos com FPS médio ativo. FPS mínimo/máximo são calculados em janelas de aproximadamente um segundo; 1% low é uma aproximação por histograma de 1 ms. O FPS medido representa a **cadência de execução do núcleo**, não a taxa de animação interna de um jogo de N64 nem a apresentação física do monitor. Vídeos duplicados e atrasos são contadores distintos de frames perdidos. Quando o núcleo/driver não expõe uma métrica, a ausência é declarada, sem estimar frames perdidos ou interrupções de áudio não observados. PCSX2, RPCS3 e Xenia não usam a API Libretro; a instrumentação de FPS desses executáveis continua pendente.

Em Configurações → Jogos → Vídeo dos jogos é possível escolher a resolução interna de N64, o plugin gráfico do ParaLLEl e desativar a medição para contornar eventual incompatibilidade de um núcleo. O modo legado tenta 320 × 240 nos núcleos N64 disponíveis e Glide64 no ParaLLEl. A configuração explícita do usuário prevalece; não há troca automática de núcleo, alteração de saves, desativação de drivers ou supressão de áudio.

O diagnóstico manual inclui informações de áudio via pactl, espaço livre, modo Live, hashes de núcleos e cadeia crítica de inicialização. O supervisor diferencia as amostras de boot, menu e aplicativos/jogos. O relatório remoto mantém IDs anônimos e o nome técnico do núcleo, sem nomes de ROMs, senhas, tokens ou URLs privadas. **Republique o Google Apps Script** usando o arquivo `integrations/google-apps-script/RetroLinux_R12_Relatorios.gs`, editando a implantação existente (mesma URL). Não é preciso criar outra conta ou alterar o endereço configurado no RetroLinux.

### Compilação

Windows: `GerarISO.cmd` (Docker Desktop em modo Linux). Linux: `bash GerarISO.sh` (Docker). A compilação normal executa a suíte de regressão e um benchmark breve. `make stress` e `make sanitizers` são verificações separadas para desenvolvedores/CI; não são chamadas durante a execução do sistema, nem a cada compilação local. A qualidade ampliada está em `.github/workflows/quality.yml`, e o workflow de build continua usando QEMU sem discos do host. O relatório de qualidade aceita uma referência de benchmark via `RETROLINUX_QUALITY_BASELINE` em execução direta do script, comparando apenas metadados de hardware e modo compatíveis; mesmo máquinas com o mesmo modelo podem ter ruído/desempenho diferente. O workflow de qualidade usa um núcleo inventado apenas para testes, não uma ROM comercial.

### Testar atualização R12.7 → R13

1. Faça backup dos dados e mantenha a máquina R12.7 instalada. Não use o modo Live para testar atualizações.
2. Suba a pasta RetroLinux na raiz de um repositório GitHub (a branch usada para promoção é `main`), incluindo `.github/workflows`. O workflow de build gera ISO e cinco pacotes em artefatos com versão `0.1.13.0+<run_number>`.
3. Crie uma chave OpenPGP dedicada à assinatura em ambiente confiável, não sua chave pessoal. Para uso automatizado pelo workflow atual, use uma chave dedicada capaz de assinar sem solicitar senha interativamente; proteja a chave privada e configure `RETROLINUX_SIGNING_KEY` em Settings → Secrets and variables → Actions → New repository secret. Guarde uma cópia segura fora do repositório. Exporte **somente a chave pública** para configurar os aparelhos, e confira independentemente seu fingerprint. Nunca coloque o secret ou arquivo privado no Git.
4. Após um build bem-sucedido da branch main, abra Actions → Publish approved packages → Run workflow → Informe o ID da execução do build e canal development. O workflow assina o manifesto, publica os arquivos na release do canal e serializa publicações concorrentes.
5. No R12.7 instalado, transfira a chave pública e `scripts/configure-updates.sh` por armazenamento de sua confiança. Se `gpg` estiver ausente, instale o pacote gpg pelo Debian antes desse passo. Execute (substitua os quatro parâmetros):
   ```bash
   sudo bash configure-updates.sh SEU_USUARIO/SEU_REPOSITORIO development chave-publica.asc FINGERPRINT_DE_40_HEXADECIMAIS
   ```
   A configuração é root e exige fingerprint conferido. Apenas arquivos públicos são copiados. O servidor de releases deve permitir download HTTPS sem login (o atualizador não contém token do GitHub).
6. Na interface R12.7 abra Configurações → Manutenção → Atualizações RetroLinux, verifique, confirme a instalação e reinicie a sessão/sistema. O atualizador compara conteúdos, valida assinatura e SHA256/identidade dos pacotes, faz preflight das dependências e checkpoint; não atualiza Debian/kernel automaticamente nem modifica os dados pessoais. O procedimento completo precisa ser testado em uma instalação real. Em caso de falha, use Recuperação; guarde o ZIP de diagnóstico. A compilação no GitHub é automática, a publicação e instalação são autorizadas, não automáticas.

Veja `TESTE-R13.md` e `VALIDACAO-R13.md` para o roteiro e as limitações dos testes desta entrega.
