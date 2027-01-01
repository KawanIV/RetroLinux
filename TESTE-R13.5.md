# R13.5 — teste do atualizador

Esta revisão contém somente as duas mudanças solicitadas e sua integração:
letreiro nos perfis longos e novo núcleo Retro64 0.5.1 experimental.
O instalador R13.4 permanece funcionalmente inalterado.

## Atualizar o sistema instalado (R13.4 → R13.5)
1. Aplique o ZIP ao checkout Git R13.4; preserve a configuração e a chave pública do atualizador.
2. Faça commit e push no main. Abra Actions → RetroLinux build → Run workflow.
3. Aguarde a compilação e os testes BIOS/UEFI existentes. Copie o ID da execução bem-sucedida.
4. Execute Actions → Publish approved packages manualmente, informando o ID e o canal configurado na R13.4 instalada. A chave de assinatura já configurada é usada no workflow. O novo código não muda a chave.
5. No RetroLinux R13.4 instalado, conecte à internet, abra Configurações → Atualizações RetroLinux, verifique e instale. Reinicie a sessão ou o computador.
6. Confirme que a versão mudou para 0.1.13.5+<número do build>, sem criar outro perfil nem perder jogos/saves.
7. Passe o mouse sobre um nome longo no cabeçalho e nos cartões da tela Perfis; o nome deve deslizar após uma breve pausa, pausar no fim, retornar, e parar ao sair do alvo. Nomes curtos ficam parados.
8. Em Configurações → Emuladores → Nintendo 64, escolha Retro64 0.5.1 (experimental). Mupen64Plus-Next continua padrão e ParaLLEl continua disponível. Teste jogo próprio, áudio, controles, FPS e save/retomada. Os novos saves/estados ficam separados em Saves/Retro64-0.5.1 e States/Retro64-0.5.1, por perfil.
9. Se houver erro, gere diagnóstico completo e confira o histórico da atualização. Não reinstale antes de coletar o erro.

A geração da ISO segue manual. A publicação também continua manual e assinada.
Nenhuma ROM é adicionada. RetroAchievements para Retro64 ainda não foi validado.
