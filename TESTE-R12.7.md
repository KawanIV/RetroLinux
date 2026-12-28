# RetroLinux R12.7 — roteiro de validação

Versão cumulativa: pode substituir a R12.6 diretamente no diretório do projeto. Não é necessário compilar ou instalar a R12.6 antes.

## Compilar
- Windows: execute `GerarISO.cmd` (Docker Desktop em modo Linux).
- Linux: execute `bash GerarISO.sh` (Docker).
- ISO gerada: `RetroLinux-0.1-R12.7-amd64.iso`.

## RetroAchievements
1. Entre em Conquistas → Configurar conta. Informe usuário e senha. Confira a indicação de conectado. Não há chave Web API. Confira o seletor Hardcore e teste a senha inválida.
2. Abra Ver conquistas. Aguarde a consulta ou selecione Sincronizar. Confira pontos com o site oficial, lista de jogos, quantidade desbloqueada/total e emblemas; selecione um jogo. As cifras da conta são globais; a contagem de conquistas consultadas cobre os consoles do sistema.
3. Use D-pad, A, B, teclado e mouse. Confira descrições e pontos; bloqueado, desbloqueado casual e Hardcore. Em jogos com conjuntos bônus, confira os conjuntos.
4. Após sincronizar, desconecte a rede e reabra as telas: os dados em cache devem permanecer disponíveis com data da última consulta. Uma falha não apaga o cache.
5. Jogue uma ROM legalmente obtida e reconhecida, com um núcleo que suporte RetroAchievements. Teste conquista real, notificação e som e menu rápido START+SELECT → Conquistas. O menu rápido usa a conta P1 da sessão, inclusive se o P2 abrir.
6. Ao sair normalmente, aguarde sincronização do console em segundo plano e confira o novo progresso. A primeira consulta geral complementa os consoles restantes. Jogos sem identificação ou suporte não exibem progresso inventado.
7. Crie outro perfil, vincule outra conta; confirme que não compartilha cache, senha ou token. Retorne ao primeiro. Desconecte a conta.
8. Em modo visitante, confira que não é possível vincular uma conta. Em Hardcore, teste que ações incompatíveis de savestate permanecem bloqueadas.

## Testes e limites
- Compilação C++ real e teste SDL headless, inclusive prévias nativas com backend real e dados artificiais.
- Testes unitários do protocolo oficial com respostas simuladas; não houve login com uma conta real ou envio de conquistas pelo RetroLinux.
- Validação final de rede, núcleo, áudio, tela física e instalação/ISO completa depende da compilação e teste no hardware.
- As versões dos emuladores não foram alteradas. Se um núcleo não suportar RetroAchievements, selecione um núcleo que declare suporte.
- É possível atualizar o Google Apps Script incluído em integrations/google-apps-script para identificar a release R12.7 nos relatórios. A URL de envio e o esquema principal foram mantidos.
