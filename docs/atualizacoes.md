# Atualizações e recuperação

O R13 permite pacotes de componentes via manifesto assinado OpenPGP e SHA-256. Configure o repositório, canal e chave pública confiável em sistema instalado. Não há instalação de atualização oficial a cada commit: o mantenedor promove uma execução de build aprovada.

Em Configurações → Manutenção → Atualizar RetroLinux, busque e confirme a atualização. O cliente verifica origem, assinatura, hashes, versão e dependências; compara componentes e registra histórico. A atualização não substitui automaticamente o kernel Debian nem apaga dados de usuário. Atualizações Debian e navegador são operações separadas de manutenção. Faça backup antes de atualizar.

R12.7 instalado: para teste, use `scripts/configure-updates.sh DONO/REPO development chave-publica.asc FINGERPRINT` com sudo, após verificar a chave por um canal confiável. Novas ISOs com chave pública configurada podem já trazer a configuração. A chave privada nunca entra na ISO ou no Git.

Use Backup/Recuperação para exportar saves e perfis, recuperar atualização interrompida ou entrar no modo seguro. Restauração de preferências não é formatação. Confira detalhes de publicação em [GitHub Actions](github-actions.md).
