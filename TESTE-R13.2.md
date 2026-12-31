# R13.2 — roteiro de aceitação do instalador

A correção atende BIOS Legacy x86-64 e UEFI x64 padrão (Secure Boot desativado para esta validação). Preserve dados reais: inicie em VMs descartáveis, sem discos físicos anexados, com 2 GiB RAM ou mais e disco virtual vazio de tamanho suficiente para a ISO descompactada.

## Compilação
- Gere a ISO R13.2 pela rotina Windows, Linux/Docker ou GitHub Actions manual.
- Confira SHA-256, boot-report.txt e installer-check.txt.
- O último deve confirmar ambas as transações APT offline no SquashFS final.
- O CI também deve iniciar o painel no boot BIOS e UEFI sem NIC.

## Quatro instalações (VMs separadas)
| Firmware | Rede | Disco |
| --- | --- | --- |
| BIOS Legacy | Desconectada | MBR |
| UEFI x64 | Desconectada | GPT + ESP FAT32 |
| BIOS Legacy | Conectada | MBR |
| UEFI x64 | Conectada | GPT + ESP FAT32 |

No VirtualBox, desligue a VM antes de alterar EFI e remova os adaptadores de rede nas duas primeiras. Não altere o firmware escolhido após instalar. UEFI de 32 bits e Secure Boot não fazem parte desta matriz. Para BIOS sobre GPT, teste também uma partição bios_grub adequada.

Para cada execução:
1. Inicie a ISO Live e abra Configurações > Energia > Instalar.
2. Aguarde a pré-verificação do pacote; não deve haver erro antes da tela de instalação.
3. Selecione apagar disco apenas na VM descartável (dados serão eliminados).
4. Complete localização, teclado, usuário e confirmação.
5. Confira que a etapa de GRUB termina sem buscar pacotes na internet.
6. Remova a ISO/pendrive, reinicie no mesmo firmware e confira se o sistema entra no primeiro acesso.
7. Desligue, volte a iniciar e valide sistema instalado, saves e atualização do sistema quando a rede estiver disponível.
8. Em terminal, verifique apenas o modo escolhido:
   - BIOS: `dpkg-query -W grub-pc grub-pc-bin`
   - UEFI: `dpkg-query -W grub-efi-amd64 grub-efi-amd64-bin`
   - Ambos: `test -s /boot/grub/grub.cfg && echo OK`
9. Confira a seção installer no diagnóstico completo.
10. Caso falhe, mantenha a sessão Live aberta e exporte o diagnóstico. Anote o modo de firmware, etapa, estado da rede e erro mostrado pelo Calamares. Revise logs brutos antes de compartilhar.

Teste adicional: com instalação manual/dual boot ou criptografia, valide em VM separada, preservando a configuração da ESP / bios_grub e outras partições. Não presuma compatibilidade com todas as combinações antes desse teste.
