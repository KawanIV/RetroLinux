# RetroLinux R12.5 — roteiro de validação

R12.5 inclui R12.4. Testar em hardware real e, quando possível, também em VM.
Compilar usando GerarISO.cmd (Windows) ou bash GerarISO.sh (Linux).

1. Iniciar o sistema, testar hover, setas, touch, teclado e controle; conferir
   as abas Início/Apps/Configurações centralizadas e os arcos P1–P4.
2. Criar P1 e P2. Trocar perfis, tentar associar o mesmo perfil duas vezes,
   criar perfil a partir de P2, usar visitante e reiniciar. Conferir que o
   perfil P1 e os saves permanecem separados. Testar Start+Select no P1 e P2.
3. Em RetroAchievements, testar senha incorreta, sem rede, login real,
   verificação do token, logout, mudança de perfil e Hardcore. Conferir que
   não há senha nova no arquivo retroarch.cfg, relatórios ou saída da UI.
4. Apps > Downloads: baixar arquivo autorizado pelo Firefox e WebKit; observar
   parcial/concluído, falha/cancelamento, importação pendente, ZIP/RAR e
   arquivo comum que não deve virar jogo. Reabrir a central para atualizar.
5. Na biblioteca, Y/F7/botão direito: iniciar, retomar, favoritar e remover
   apenas um jogo de teste (cancelar primeiro). Confirmar os saves intactos.
6. No gerenciamento de saves, conferir captura, exportação, restauração com
   backup e confirmação de exclusão. Hardcore deve impedir retomada.
7. Testar NES com dois jogadores associados; registrar apenas o segundo
   participante identificado. Desconectar/reconectar controle. Confirmar que
   o jogo só atribui conquistas ao dono e não misture dados entre perfis.
8. Testar controlador genérico e analógicos na tela de teste e calibração.
   A ordem de associação no menu é independente da porta física do núcleo.
9. Apps personalizados: Y, editar motor, endereço, nome, ícone, ordem,
   limpar dados com confirmação, remover. Testar Firefox e WebKit.
10. Configurações: verificar todos os menus, suspensão (se disponível),
    informações, sistema, avançado, diagnóstico completo, reinstalação/energia.
11. Repetir o teste da R12.4 com saída de jogo confirmada e alternância do
    menu rápido entre controles, Wi-Fi via teclado virtual e monitor duplo.

## Limites da validação desta entrega

- Testes Python e relay JavaScript executados localmente; login usa respostas
  simuladas. Não foi feito login numa conta real de RetroAchievements.
- O ambiente de desenvolvimento desta entrega não tem SDL2/TTF/Image de
  desenvolvimento (SDL.h ausente). Portanto o executável C++ e as novas
  capturas SDL serão validados pela compilação Docker do usuário; não se
  trata de uma ISO pronta ou de uma versão homologada em hardware.
- Firefox: central mostra bytes e parciais, não a porcentagem exata interna
  do navegador. WebKit: percentual quando disponível; atualizar lista.
- A recuperação de controle no menu rápido é específica do RetroArch;
  PCSX2, RPCS3 e Xenia não ganham esse mecanismo nesta revisão.
- Reordenar associações de jogador não altera automaticamente portas
  físicas dos emuladores. Mapeamento avançado permanece no RetroArch.
- Dados de visitante são temporários até novo boot. Biblioteca, apps e
  hardware são compartilhados. Não distribui ROMs privadas ou novas ROMs.
