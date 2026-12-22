# R11.1 — revisão visual e validação

## Antes de compilar
Extraia o ZIP em uma pasta nova e execute GerarISO.cmd no Windows, com Docker Desktop iniciado no modo Linux. A ISO final chama-se RetroLinux-0.1-R11.1-amd64.iso.

## Verificações sugeridas (live e instalado)
- [ ] Boot: logo, animação, som original de inicialização e tempo até o menu.
- [ ] Tela A: mosaico, foto do último jogo, artes, slides e retomada; selecionar pelo controle, teclado e mouse.
- [ ] Tela B: todos os atalhos, incluindo instalação apenas em live.
- [ ] Biblioteca: alternar lista/capas, busca, filtro por console, favoritos, rolagem e abrir jogo.
- [ ] Perfis: criar, editar avatar, trocar via Start + Select; verificar isolamento de saves e preferências.
- [ ] Sons: navegação, confirmação, voltar, troca de página, notificação e boot; testar volumes 0, 50 e 100 e opção de desativar. O dispositivo de áudio é liberado antes de jogos e aplicativos; o som pode ser interrompido nesses casos.
- [ ] Menu rápido (experimental, opt-in): F9 / Start + Select, pausa, salvar/carregar, captura, volume, perfil e sair. Hardcore deve impedir save/load manual pelo menu.
- [ ] Configurações próprias e barra de retorno: mesma paleta; Firefox, PCManFM e Calamares mantêm controles nativos.
- [ ] Energia: confirmar reinício/desligamento ou cancelar; evitar testar em trabalho não salvo.
- [ ] Clássico: alternar tema e verificar retorno à interface anterior.
- [ ] Rodar benchmark no mesmo hardware e resolução da R10.3; exportar logs completos.

## Feito antes do pacote
Capturas aprovadas das telas reais do launcher em 1280 × 720, com dados fictícios. A prévia foi compilada com SDL2 real e uma camada temporária Cairo para fontes e PNGs (pacotes SDL_ttf / SDL_image não estavam instalados neste ambiente). A camada temporária não integra o ZIP. Testes de regressão do projeto e síntese dos seis sons executados no ambiente de desenvolvimento. O teste de SquashFS usa mock quando as ferramentas não estiverem presentes; o build Docker valida a imagem real.

## Limites
Ainda não foi gerada/testada a ISO nesta sessão; a compilação Docker faz a validação com as bibliotecas oficiais. Áudio real, janelas GTK, animações, controle físico, emuladores, instalação e desempenho precisam de confirmação em VM/hardware real. A tela de conquistas não inventa pontuações e não sincroniza catálogo local: a lista detalhada continua no RetroArch/serviço online. As notificações de conquistas durante jogo continuam sob responsabilidade do RetroArch. O menu rápido é experimental e desativado por padrão.

## Revisão dos menus secundários
Foram executados os diálogos GTK reais numa sessão X11 virtual: guia rápido em modo de prévia, personalização de avatar, emuladores, interface, RetroAchievements, retomada, biblioteca/artes, desempenho, hardware e diagnóstico. As barras reais de PCManFM e Firefox foram renderizadas isoladamente; os executáveis dos aplicativos, os núcleos e o gerenciador Openbox não estão presentes no ambiente de desenvolvimento. A integração completa e os comandos do guia em uma partida ainda exigem teste da ISO. O navegador mantém controles nativos, página inicial local e atalhos; o PCManFM mantém seus controles nativos. Os sons originais do launcher foram validados por testes de síntese, não por audição nesta sessão.

### Avatares refinados
Sprites originais de 48×48 com seis cortes, seis tons de pele/cabelo/roupa e quatro estilos de óculos. Valores antigos 0/1 permanecem compatíveis. O launcher usa cache limitado de 12 texturas e o editor GTK usa os mesmos sprites, sem Pillow na ISO. Testes de paridade RGB C++/Python passaram; captura real GTK e prévia SDL executadas no ambiente de desenvolvimento (compatibilidade temporária Cairo para texto/imagens, não incluída na ISO).
