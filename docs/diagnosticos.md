# Diagnóstico, telemetria e privacidade

Em Configurações → Diagnóstico, gere o relatório completo antes de enviar. Ele combina hardware, drivers, boot, serviços, memória, armazenamento, áudio, logs da sessão, métricas dos emuladores e benchmark quando disponível. O supervisor registra falhas e persiste amostras locais, com limites; se o disco estiver cheio ou houver queda de energia, dados recentes podem não sobreviver.

O coletor R13 observa callbacks Libretro (sem ler pixels). FPS médio ativo não é a frequência visual interna de um jogo; frames duplicados, lacunas longas e interrupções não observadas são distintos. Métricas indisponíveis devem permanecer marcadas como tais.

O envio remoto é opcional e requer consentimento. O relay filtra informações para evitar divulgar ROMs, saves, senhas, tokens e URLs privadas. O destino do projeto é relatorios.retrolinux@gmail.com via serviço configurado. A autorização pode ser revogada. Consulte e exporte os relatórios localmente mesmo quando offline. Não publique logs brutos sem revisar informações pessoais. O integrador deve republicar a versão atual de `integrations/google-apps-script/RetroLinux_R12_Relatorios.gs` na implantação existente.

Na R13.5, o diagnóstico local identifica a revisão e o transporte remoto mantém a família R13 para compatibilidade. O receptor Apps Script incluído também aceita o campo de pacote `0.1.13.5` e seu sufixo de execução. O endpoint antigo pode omitir esse campo novo, sem impedir os dados de diagnóstico já compatíveis.

A seção local “installer” informa o firmware atual, os pacotes GRUB instalados e a última etapa registrada pelo instalador (pré-verificação ou configuração do bootloader). Não envia logs brutos do Calamares. No Live sem persistência, exporte o diagnóstico antes de reiniciar.

Na R13.6, o medidor em jogo é opcional e independente dos relatórios. FPS do núcleo representa chamadas Libretro por segundo, não FPS apresentados pela GPU. Dados sem sensor/driver compatível são exibidos como N/D. O receptor Apps Script incluído aceita também o pacote 0.1.13.6.
