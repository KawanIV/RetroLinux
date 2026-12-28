# RetroLinux R12.6 — validação de uso estilo console

## Compilar
Windows: execute GerarISO.cmd (Docker Desktop iniciado).
Linux: execute `bash GerarISO.sh` (Docker instalado e autorizado).
A saída padrão é RetroLinux-0.1-R12.6-amd64.iso. O pacote de atualização utiliza 0.1.12.6.

## Roteiro em hardware real (testar sem copiar ROMs de terceiros)
- Inicie em modo Live e instalado, com teclado/mouse, touch e controle USB. Verifique todas as opções de Início, Apps e Configurações. Abra e retorne de cada categoria.
- Wi-Fi: selecione uma rede usando controle; digite símbolos, letras maiúsculas, espaço e apague caracteres. Misture teclado físico, mouse e controle sem fechar o teclado virtual. Confirme e cancele; teste falha de senha e desconexão de controle. Repita em nome do perfil, busca, URL e senha de RetroAchievements.
- Jogos: conecte P2 após P1. Deve começar como visitante. Crie/associe perfil pelo menu Perfis e verifique outro controle idêntico, desligar/reconectar e voltar ao menu após jogo de dois jogadores. Use Start+Select de cada controle para selecionar o perfil durante a partida. Não permita que dois jogadores usem o mesmo perfil local. Teste outros emuladores.
- Perfis: selecione um perfil; X/F abre edição, Y/F7 abre estatísticas. No editor, nome, emblema, estatísticas e conta de conquistas referem-se ao perfil selecionado, inclusive P2.
- RetroAchievements: usuário, senha, Hardcore e Conquistas. Teste offline, senha inválida, autenticação correta e mudança de usuário. Senhas não são gravadas. O token é local. A API Web oficial exige chave própria para consultar conquistas; está no submenu Conquistas > Configurar consulta. Teste a listagem por jogo, desbloqueadas/bloqueadas e a opção do site oficial. O reconhecimento e desbloqueio em jogo continuam dependendo do núcleo e da ROM compatível.
- WebKit: inicie dois downloads autorizados simultaneamente; verifique progressos e velocidades separados, cancelamento de um, término de outro, erro de rede e tentativa de usar mesmo destino. Abra Central de downloads pelo menu Apps e confirme a lista. Firefox: arquivos .part indicam bytes disponíveis, não uma porcentagem inventada.
- BIOS: copie arquivos próprios para Downloads; arquivos de nome/tamanho reconhecidos vão para RetroLinux/BIOS sem perguntar console, originais preservados. Teste ZIP misto ROM e BIOS, duplicata, arquivo com nome conhecido mas tamanho errado e BIOS desconhecida (confirmação manual). Nome/tamanho não são garantia de integridade: confira o checksum do núcleo. Firmware PS3 continua a exigir instalação no RPCS3 quando aplicável.
- Diagnóstico: Gerar diagnóstico completo; depois Enviar relatório. Autorize uma vez, confira status e entrega. Mais opções mantém exportação ZIP, histórico, destino externo e preferências. Verifique envio somente após autorização, sem dados pessoais.
- Em caso de falha, exporte o diagnóstico completo após reiniciar. Não execute benchmark enquanto estiver jogando.

## Envio remoto
Atualize Código.gs com integrations/google-apps-script/RetroLinux_R12_Relatorios.gs e publique a nova versão da implantação existente, mantendo a URL. O receptor anterior pode aceitar a estrutura básica e eliminar os campos novos de versão e métricas.
Não publique tokens/contas, BIOS, ROMs, saves ou outros dados privados.

## Limites da validação desta entrega
Os testes automatizados Python utilizam as rotinas reais e diretórios isolados, com respostas de rede simuladas. Testes Cairo usam o renderer existente quando disponível. A compilação SDL C++ e a geração da ISO exigem os headers/dependências e Docker do ambiente de build. Teste físico e login/consulta no serviço real devem ser validados no computador de referência. Não foi executada uma ISO nesta sessão.
