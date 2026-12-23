# R11.3 — roteiro de validação
## Alterações desta revisão
- Início / Apps / Configurações, páginas deslizantes com quadros em cache.
- Configurações nativas SDL com operações fora da thread gráfica.
- Editor de avatar original, 12 categorias, dados por perfil.
- WebKitGTK para navegação e catálogo de jogos autorizados; atalhos de vídeo pelo Firefox, com barra de retorno.
- Janela fullscreen-desktop como primeira estratégia, fallback borderless; timeout de boot de 25 s e recuperação clássica mantida.
- Plymouth personalizado na fase initramfs; loader gráfico da sessão continua até o primeiro quadro.
- Benchmark de renderização estática e animada; diagnósticos com CPU por núcleo, VM, swap, ZRAM, I/O e context switches.
## Teste local
1. Boot Live e instalado (BIOS/UEFI), tempo até splash e primeiro quadro. Plymouth/GRUB dependem do firmware e do driver; não há splash durante a inicialização do firmware.
2. Sem rede, rede cabeada, Wi-Fi com senha, Bluetooth, áudio, controle USB e resoluções; confirmar resolução ou verificar rollback em 15 s.
3. Abrir cada console; testar savestate, screenshot, retomada, imagens; testar energia e retorno dos utilitários.
4. Abrir Apps, adicionar/editar/reordenar/excluir atalhos personalizados (F/X para editar, F2 excluir, F5/F8 mover); testar WebKit, downloads e Firefox.
5. Criar perfil, ajustar avatar e reiniciar. Verificar menu rápido e tema clássico.
6. Rodar benchmarks no mesmo hardware, resolução, modo live/instalado e renderer. Exportar diagnósticos; em Live sem persistência, usar mídia externa.
## Limitações da validação atual
Prévia renderizada pelo C++/SDL no driver dummy, com adaptador Cairo de fonte/decodificação BMP e dados de resolução simulados. Não é uma ISO testada. O menu rápido e as barras de retorno de PCManFM, Firefox e WebKit agora usam o mesmo renderizador Cairo para a janela real e para a exportação PNG. Não foi possível iniciar uma sessão X11 neste ambiente; por isso os PNGs não capturam o conteúdo dos aplicativos nem validam o compositor, o WebKit ou o RetroArch em execução. As operações de hardware, WebKit e Plymouth aguardam validação em Debian 13 real.

## Menu rápido e aplicações (finalização)
- Ativar Menu rápido em Configurações > Tema; F9 ou Start + Select. Continua opcional por perfil.
- Navegar entre Jogo/Perfil, acionar estados, testar Hardcore, captura, volume e retorno; a lista de conquistas detalhada permanece no RetroArch.
- PCManFM: verificar barra fixa, Jogos, Downloads, compactados e fechar a última janela; Firefox: verificar retorno sem fechar downloads e fechamento explícito.
- WebKit: testar página inicial local, pesquisar, URL, histórico, atualizar, downloads e retorno; YouTube/Netflix seguem pelo Firefox, sujeitos a DRM e suporte de vídeo.
- Em monitores 640×480, 800×600 e widescreen, verificar que a barra não cobre o conteúdo.
- Capturas reproduzíveis: `retrolinux-quick --render quick.png`, `retrolinux-app files --render files.png`, `retrolinux-app browser --render firefox.png`, `retrolinux-webapp --render webkit.png`.

## Verificação do pacote
Os testes Python e shell passaram (os testes de hardware usam mocks quando previstos). O código C++ foi recompilado e passou pelo smoke test com SDL em modo dummy, utilizando o adaptador de testes de fontes descrito acima. A compilação integral com as bibliotecas Debian 13, a geração da ISO e os testes no hardware ficam para a validação local.
