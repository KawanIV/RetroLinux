# Histórico de versões

## R13.6 — configurações simplificadas
- Reorganiza Sistema, informações, idioma e horário, desempenho e opções avançadas.
- Agrupa detalhes de hardware e drivers, com letreiros e barras de rolagem nos menus e na biblioteca.
- Separa restaurar preferências de reset de fábrica com confirmação padrão Não.
- Adiciona suspensão configurável, indicador de bateria opcional e terminal Ctrl+Alt+T (opt-in).
- Reorganiza Vídeo e Áudio, acrescenta reversão de vídeo em 10 segundos, slider de volume e seleção da saída.
- Aplica escala por console Libretro e por jogo, move o medidor de FPS para Jogos e emuladores e acrescenta HUD opcional.
- Mantém Retro64 0.5.1, calibração, instalador e atualização assinada.
- Validação de backend concluída; compilação SDL, ISO e teste de hardware pendentes.

## R13.5 — teste do atualizador
- Letreiro sob o cursor em nomes longos do cabeçalho e perfis, utilizando texturas existentes.
- Retro64 0.5.1 (candidato RGBA16) como terceiro núcleo de N64, sem alterar o padrão Mupen64Plus-Next.
- Compila o código-fonte fixado pelo projeto Retro64 e empacota núcleo e metadados no componente cores; publica as fontes correspondentes.
- Saves/estados do Retro64 são isolados dos outros núcleos; diagnóstico identifica o novo núcleo.
- Mantém o instalador funcional da R13.4; validação completa da atualização em hardware pendente.

## R13.4 — correção da limpeza do modo Live
- Substitui a lista fixa de remoção do Calamares pela lista de pacotes Live realmente presentes no banco dpkg.
- Simula a transação offline antes de particionar, durante a montagem da ISO e antes da remoção efetiva; bloqueia alterações fora da lista permitida.
- Regera initramfs e valida GRUB após a remoção; preserva o diagnóstico da etapa.
- Reproduz o erro 100 original com índices vazios e confirma a remoção efetiva em raiz descartável com pacotes sintéticos.
- Teste de instalação/boot em disco real ou VM ainda pendente.

## R13.3 — hotfix do instalador offline
- Corrige o erro 100 do APT (pathname relativo, incluindo ucf_3.0052_all.deb): permite aquisição local de arquivos .deb sem habilitar repositórios de rede.
- Inspeciona as origens da transação e rejeita URIs fora do conjunto offline validado.
- Inclui teste efetivo APT/dpkg em raízes descartáveis, além da simulação; reproduz a falha da R13.2 nos dois modos.
- Revisa dependências e versões, conflitos de pacotes GRUB, ferramentas obrigatórias, diretório de logs, ordem de jobs e a cópia real do auxiliar no SquashFS.
- Falhas de limpeza/diagnóstico não invalidam uma configuração GRUB já bem-sucedida.
- Instalação real em disco e boot instalado ainda pendentes de validação.

## R13.2 — correção do instalador
- Empacotamento offline dos conjuntos GRUB BIOS e UEFI amd64, versões coerentes e verificação SHA-256.
- Apt isolado de repositórios e índices externos durante a instalação; remoção do refresh de rede obrigatório.
- Preflight de dependências antes de particionar, validação do SquashFS final, diagnóstico local do bootloader e remoção da cópia dos arquivos .deb após configuração.
- Mantém o módulo de bootloader do Calamares e o disco/ESP escolhido pelo usuário; ID EFI compatível com Debian.
- Testes de resolução APT offline com pacotes sintéticos; smoke BIOS/UEFI no CI manual. Instalação completa ainda necessita validação em VM/hardware.

## R13.1 — em desenvolvimento
- README, licença GPLv3 ou posterior e documentação estruturada.
- Assistente de primeiro acesso instalado com 14 etapas, estado persistente até conclusão, retomada após reboot incompleto, nome e emblema locais, conquistas e configuração opcional.
- Abertura animada original de primeiro acesso, telas dedicadas com progressão visual e transições SDL temporizadas; sem vídeo embutido.
- Geração da ISO pelo Actions sob disparo manual; testes e publicação assinada permanecem separados.
- Testes e prévias SDL do assistente; instalação real pendente de validação.

## R13
- Instrumentação real da cadência dos núcleos Libretro, diagnóstico e testes ampliados.
- Ajustes N64, comparações de benchmark e memória; atualização assinada por componentes.
- Smoke test BIOS QEMU com correções de seleção de boot e retenção de artefatos.
- Migração R12.7 e validação de hardware em andamento.

## R12–R12.7
Perfis/jogadores, rede, monitores, importação, atalhos web, diagnóstico remoto, organização dos submenus, centro de conquistas nativo e melhorias de experiência.

## R11–R11.5
Identidade Horizonte, transições, som, galeria de emblemas, menus nativos, Apps, perfis e integração de emuladores modernos experimentais.

## R02–R10.3
Base Debian Live, instalação, núcleos clássicos, navegador/arquivos, retomada, artes, diagnóstico e benchmarks.

Veja o [README histórico original](docs/historico/readme-ate-r13.md), preservado sem reescrever as notas de versões anteriores.
