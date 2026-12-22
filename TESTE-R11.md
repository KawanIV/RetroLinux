# R11 — validação de integração

## Ambiente de referência, R10.3
VirtualBox Live, 1 vCPU i5-10300H, 1973 MiB, software/llvmpipe.
Linux 26,060 s; primeiro quadro 118,143 s desde boot. Menu 87,623 s,
dos quais ~87,345 s entre criação e exibição da janela.
90 quadros: média 7,26446 ms, p95 12,0696 ms, máximo 17,5784 ms.
Pico de RSS observado do menu: 26,5 MiB; Firefox: 669,2 MiB.
Swap total 0. Não confundir benchmark em Live/cache com desempenho de disco real.

## Compilar Windows
Extraia a pasta RetroLinux em um local novo, execute GerarISO.cmd com Docker Desktop
em funcionamento e siga as instruções do script. O build real executa make test
antes de live-build. Não substitua a R10.3 funcional antes de testar.

## Testes manuais prioritários
- [ ] Boot Live (3 vezes a frio): tempo do kernel, criação/exibição da janela,
  primeiro quadro; repetir no hardware real; verificar logs de recuperação.
- [ ] Instalação e boot do disco; confirmar ZRAM em /proc/swaps e logs da unidade.
- [ ] Tela A, B, emuladores; verificar alinhamento e navegação D-pad/teclado/mouse.
- [ ] Jogos, lista/capas, seleção e retorno. Checar contagens após alteração de ROMs.
- [ ] Repetir savestate e captura para NES e SNES; verificar imagem no carrossel.
- [ ] Criar dois perfis, personalizar avatar, alternar jogador, perfil visitante;
  confirmar isolamento de saves, histórico e contas.
- [ ] Conquistas: verificar login, modo Hardcore, notificações nativas do RetroArch.
- [ ] Ativar menu rápido experimental somente em jogo de teste; testar F9,
  Start+Select, pause/resume, salvar/carregar slot, captura, volume e saída;
  se falhar, desativar e usar F1/ESC como na R10.3.
- [ ] Firefox e PCManFM: voltar sem matar download, abrir ZIP/RAR/7z,
  fechar navegador voluntariamente e verificar RSS.
- [ ] Energia: confirmar/rejeitar desligamento e reinício.
- [ ] Modos completo, leve, máximo; sons, slideshow, tema clássico.
- [ ] Benchmark R11, mesma VM e resolução, exportar arquivo JSON e todos os logs;
  repetir antes/depois das animações e nos sete consoles em hardware real.

## Limites desta entrega
A imagem ISO e a execução com SDL/Gtk reais precisam ser verificadas no build
do Windows/Debian. A prévia metálica de boot foi substituída por transição 2D
curta provisória; arte final e sons de conquistas não estão prontos.
O menu experimental ainda não tem categorias LB/RB e galeria de slots.
Notificações do launcher são básicas; conquistas em jogo continuam sendo
notificadas pelo RetroArch, sem posição/estilo R11 garantidos.
As preferências de tema são globais; preferências de sons/avatares e slideshow
são individuais. Histórico TSV existente foi preservado (sem migração SQLite).
