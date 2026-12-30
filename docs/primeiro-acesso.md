# Assistente de primeira inicialização

A R13.1 abre um assistente SDL após a animação inicial, somente para novas contas de uma instalação em disco. A marca em `/etc/skel/.config/retrolinux/first-run-pending` é herdada na criação da conta; a sessão Live é excluída e o pacote de atualização não injeta a marca em perfis existentes. O progresso fica no arquivo correspondente da conta local, com gravação atômica. Ao concluir, a marca é removida. Se houver reinício antes da conclusão, o assistente retoma a etapa salva.

| Etapa | Ação |
|---|---|
| 1 | Bem-vindo — introdução |
| 2 | Idioma, layout de teclado e fuso |
| 3 | Resolução, monitores e disposição |
| 4 | Saída, volume e teste de som |
| 5 | Controles, jogadores e Bluetooth |
| 6 | Wi-Fi/Ethernet; pode avançar offline |
| 7 | Nome do perfil local |
| 8 | Galeria de 64 emblemas |
| 9 | Entrar no RetroAchievements, criar conta no site oficial ou Agora não |
| 10 | Recomendação de desempenho e ajustes existentes |
| 11 | Retomada automática compatível com o núcleo |
| 12 | Consentimento de diagnóstico remoto, separado de diagnóstico local |
| 13 | Como importar jogos e abrir o menu rápido |
| 14 | Conclusão personalizada e acesso ao painel |

A apresentação é renderizada diretamente pelo SDL, sem vídeo, 3D ou janela adicional. A animação de boot entrega uma sequência original de boas-vindas (5,2 s no modo completo, 4 s no modo leve). A tela inicial é preparada antes de terminar o boot para evitar a passagem pelo painel. Enter/A, Esc/B ou clique pulam somente a apresentação, sem confirmar uma etapa. A marca local `first-run-intro-seen` impede a repetição após a apresentação ser concluída ou pulada. No modo de máximo desempenho a apresentação é suprimida, mas a configuração permanece disponível. As etapas usam transições curtas de deslocamento e opacidade, com o fundo fixo e sem uma animação permanente durante o jogo.

O assistente tem uma composição própria de configurações e reutiliza os serviços e submenus nativos, com A/Enter para abrir, B/Esc para voltar (sem apagar preferências) e teclado virtual para controle. A etapa anterior permite revisar escolhas. Ao sair do assistente incompleto, o progresso continua disponível no próximo boot. O perfil inicial mantém o identificador e diretórios existentes; alterar seu nome não move saves. Outros perfis são criados pela tela Perfis. Os ajustes de idioma de programas não representam tradução integral do dashboard.

Não é obrigatório conectar à internet, autorizar relatórios ou vincular uma conta online. O assistente não recompila o kernel, não inicia benchmark pesado e não realiza login online automaticamente. A primeira inicialização precisa ser validada na ISO instalada.

## Capturas reais da interface SDL

![Saudação animada](assets/primeiro-acesso-saudacao.png)

![Bem-vindo](assets/primeiro-acesso.png)

![Criação de perfil](assets/primeiro-acesso-perfil.png)

![Galeria](assets/primeiro-acesso-emblemas.png)

![Conclusão](assets/primeiro-acesso-conclusao.png)

Capturas do teste automatizado com perfil fictício e renderização SDL por software; não representam uma instalação completa em hardware real.
