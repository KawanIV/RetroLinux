# R12.4 — roteiro de validação e restrições

## Antes de compilar
- Windows: executar GerarISO.cmd com Docker Desktop. Linux: bash GerarISO.sh.
- O build executa testes Python, testes do SDL em modo dummy, e benchmark da
  interface. O teste da ISO em CI (BIOS) continua ativo. Não há ROM proprietária
  no ZIP; arquivos privados continuam fora do Git.
- A extensão dos relatórios exige atualizar o Google Apps Script existente
  para a nova versão do código .gs sem mudar a URL. Sem isso, o receptor
  continua recebendo as informações básicas compatíveis com R12.

## Teste manual prioritário
1. Início/Apps/Configurações centralizados em 1280x720, 1920x1080 e 1024x768.
   Verificar P1–P4, arco ao redor dos emblemas e clique em cada perfil.
2. Wi-Fi: selecionar uma rede pelo direcional e analógico, digitar via A,
   letras maiúsculas, símbolos, espaço, apagar, confirmação pelo Start.
   Testar senha incorreta, cancelamento, timeout, ausência de rede. Verificar
   que nenhuma senha aparece nos relatórios. Repetir criação de perfil,
   pesquisa e cadastro de app.
3. Jogo de dois jogadores no RetroArch: P1 abre Start+Select, P2 abre enquanto
   o seletor está aberto; P1 volta, testar P3/P4 se disponíveis. Confirmar
   que apenas o controle titular navega, que o jogo fica pausado e o perfil
   exibido corresponde ao titular. Testar botões simultâneos e desconexão.
4. Sair do jogo: escolher Cancelar, depois confirmar Sair. Não deve solicitar
   uma segunda ação manual; verificar save/retomada ao reabrir.
5. Testar todas as telas, submenus, dropdowns, perfil, editar, emblemas,
   estatísticas, energia, retorno de arquivos/navegador e animações.
   Conferir interrupções, cliques rápidos e ausência de blocos brancos.
6. Rodar NES, SNES, Mega Drive, Master System, PS1, N64 e Saturn; em hardware
   suportado, PS2/PS3/Xbox360. Verificar logs e diferença de FPS real com
   coleta ativa. Onde GPU/framerate não estão expostos, a métrica fica ausente.
7. Exportar diagnóstico completo local e enviar relatório remoto autorizado.
   Verificar eventos e seção technical no JSON recebido.
8. Testar atualização assinada em VM instalada (não no Live), com pacote
   legítimo e repositório/chave configurados. Simular falha e interrupção
   apenas numa VM descartável, verificando recuperação, histórico e saves.

## Validação disponível nesta entrega
- 126 testes Python passaram, incluindo 7 novos de R12.4.
- Receptor Apps Script: testes Node passaram com dados simulados.
- Prévia do menu rápido desenhada com a função Cairo real, usando perfis
  fictícios. Não é uma captura de jogo/GTK ao vivo.
- SDL2: o ambiente de entrega não contém SDL.h nem os pacotes de
  desenvolvimento SDL2_ttf/SDL2_image. Não foi possível compilar a interface
  C++ ou validar os dispositivos reais nem gerar a ISO aqui.
- O teste de interação via SDL foi adicionado ao teste de fumaça; sua execução
  real acontece durante a compilação Docker. Ainda não validado em hardware.
- Os testes do atualizador cobrem a simulação/preflight; a instalação real
  e recuperação de pacotes assinados precisam de VM configurada.
