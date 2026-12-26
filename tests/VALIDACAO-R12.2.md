# R12.2 – revisão de submenus e diagnóstico

- Tela B: oito categorias; hierarquia de páginas e seletor de opção única.
- Diagnóstico completo sob demanda, histórico local de até 15 execuções,
  exportação e envio remoto autorizado de dados filtrados.
- O benchmark completo integra o diagnóstico; executar antes de enviar manualmente.
- Os sensores e comandos indisponíveis são registrados como indisponíveis.
- Restaurar preferências não apaga redes, credenciais, jogos, estados ou perfis.
- A versão atual do Apps Script deve ser reimplantada para receber a extensão
  do relatório; o endpoint anterior permanece compatível com o formato básico.
- As imagens de revisão foram geradas pelo teste preview-r12_2-backend.py:
  backend efetivo, hardware de exemplo e renderizador Cairo, não captura SDL.
- A compilação C++ e o teste SDL tests/preview.sh ainda precisam ser executados
  no ambiente Docker com as dependências de desenvolvimento.
- FPS/frametime em jogos não é medido diretamente; SMART/sensores dependem do
  hardware, permissões e ferramentas instaladas.
