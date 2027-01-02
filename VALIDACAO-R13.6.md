# Validação R13.6

- Sete regressões específicas passaram: hierarquia dos menus, terminal e preferências, reset isolado e recusa de links, precedência de escala, associação de drivers, confirmação/reversão de vídeo e seleção de áudio, cálculo de FPS/intervalo e instalação opcional do HUD.
- Os testes Python anteriores foram executados separadamente. Testes Cairo foram repetidos com o Python do sistema; o teste de persistência de vídeo foi ajustado para criar uma transação pendente, e os anteriores de escala foram ajustados para o novo contrato de proporção explícita.
- O teste do relay JavaScript passou. A montagem de pacotes .deb com dados sintéticos e telemetry Libretro foram exercitadas pelos testes anteriores. A integração RetroArch real foi pulada no ambiente sem essa dependência.
- Há um teste SDL de regressão para confirmação e barra de rolagem adicionado ao smoke, mas neste ambiente faltam os headers SDL2/TTF/Image. Compilação SDL, validação visual real das alterações, build integral da ISO, instalação, atualização, áudio, vídeo, suspensão e HUD sobre jogos em hardware real estão pendentes. O GitHub Actions executará as verificações de build existentes.
- Não é uma promessa de aumento de FPS; o HUD é uma sobreposição X11 opcional, desativada por padrão, com amostragem espaçada e métricas indisponíveis explicitamente identificadas.
