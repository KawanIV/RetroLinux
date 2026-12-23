# RetroLinux R11.4 — roteiro de teste em hardware real

Referência: Celeron J1800, 2 núcleos, Intel HD Bay Trail, 7823 MiB. R11.3:
benchmark sintético 9,45 ms médio, 11,44 ms p95, 13,18 ms p99; durante
navegação real houve picos de 112 ms. Mario 64: Mupen64Plus-Next, execução
de 146 s com saída normal; 40 FPS informados manualmente (não medidos
pelos logs). Não confundir FPS de renderização com velocidade de emulação.

## Testes funcionais
1. Submenus: A/Enter ou clique abre lista; navegar sem alterar; confirme e volte.
2. N64: Super Mario 64; setas para movimento analógico; apertar F deve
   deixar imagem intacta. F10 abre menu rápido, não silencia. F9 não silencia.
   Verifique som, texturas e velocidade (%). Escape duas vezes sai.
3. Configurações > Desempenho: Resolução dos jogos (original/ajuste/inteira/
   esticar), testar no ultrawide; Y/F7 na biblioteca abre opções por jogo.
4. USB: reconectar controle; Auto ou perfil USB genérico experimental em
   Controles. Se botões não corresponderem, RetroArch > Mapeamento avançado.
5. Controle em cadastro de app, busca e configurações de texto: teclado virtual;
   Start confirma, B cancela. Teclado físico continua funcionando.
6. Apps: Navegador abre Firefox completo, Jogos abre o catálogo de sites externos de ROMs/homebrew, incluindo ROMsGames. Adicionar app: nome/URL/motor Firefox ou WebKit; confirmar registro, abrir e verificar janela sem abas/endereço, retornar e conferir login independente. Testar a exclusão e a recriação do bloco, downloads e alternância entre Firefox comum e webapps. WebKit exibe progresso de downloads; WhatsApp/Netflix podem exigir Firefox/DRM. Não prometemos compatibilidade de todos os sites.
7. Perfis: editor original de corpo inteiro, pixel art 64×64, 31 atributos em categorias. Navegar toda a lista (setas ou rolagem), confirmar opção, salvar e reabrir. Conferir perfil, menu rápido e migração de avatar anterior. A escolhe, F/X salva; B retorna. Itens gratuitos; veículos/companheiros estáticos. Não utiliza assets comerciais.
8. Navegador/Arquivos: painel permanece visível atrás durante abertura no
   modo borderless; fallback fullscreen ainda pode minimizar sem animação.
9. PCSX2, RPCS3 e Xenia: identificar hardware compatível; validar ISO contendo
   os binários pelo manifest. J1800 não tem AVX; PS3/Xbox 360 devem ser
   rejeitados antes do lançamento. No PS2, compatibilidade não garante FPS.
   Xenia por Wine é experimental; BIOS/firmware de origem legal são externos.
10. Steam e atualização: somente instalado, autorização administrativa.
    Steam não é empacotada; app oferece instalar ou abrir. No Live, recusa.
11. Instalação e primeiro boot: hardware.json em /var/lib/retrolinux;
    parâmetros conservadores; firmware/drivers/kernel genérico preservados.
12. Boot: observar Plymouth, tela de carregamento e animação; o loading permanece até o primeiro quadro. A animação deve tocar desde o início sem janela preta intermediária. Conferir se o fundo do painel permanece imóvel enquanto Início, Apps e Configurações se alternam; verificar animação de expansão de tile e modo leve.
13. Benchmark antes/depois nas mesmas condições. Enviar logs interface,
    desempenho, emuladores, sistema, falhas, resumo, benchmark.

## Validação e limitações
- A compilação da ISO, download de releases modernos e instalação real precisam
  ser executados no ambiente Debian 13 do usuário. A compilação interrompe antes
  do live-build se um artefato moderno não estiver disponível com SHA256.
- Os emuladores independentes ainda não compartilham a retomada automática,
  menu rápido, configuração de controles e RetroAchievements do RetroArch.
- O teclado virtual do painel não é um teclado global de aplicações externas.
- A apresentação por regiões usa upload parcial GPU e saída software nativa;
  em saída software escalonada conserva apresentação completa para evitar artefatos.
- O modo automático usa capacidade e benchmark disponível, não testa FPS de
  todos os jogos sozinho. Não há promessa de ganho até medir em hardware real.
