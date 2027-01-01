# R13.4 — validação do instalador

Correção direcionada ao erro 100 no job de remoção dos pacotes Live. Não altera o particionamento.

## Antes de construir
Aplique a revisão no checkout Git que contém R13.3; preserve sua chave pública,
configuração de CI e ROMs locais. Rode `python3 -B tests/test-offline-installer.py`.
A compilação também valida o banco de pacotes e os auxiliares do SquashFS final.

## Teste em máquina virtual
1. Inicie a ISO R13.4 em BIOS Legacy, com disco virtual novo e rede desativada.
2. Entre em Configurações → Energia → Instalar no computador. Confirme somente a destruição do disco virtual descartável.
3. Complete o Calamares. Reinicie sem ISO e confirme a entrada no assistente de primeiro uso.
4. Repita com UEFI x64 (OVMF, Secure Boot desativado), disco virtual novo e rede desativada.
5. Confira no instalado `cat /var/lib/retrolinux/install-status`. O resultado da limpeza deve ser `stage=cleanup` e `result=configured`.
6. Confira o boot, a interface, emuladores, perfis e o atualizador.

Se falhar, mantenha a sessão Live aberta e copie o log do Calamares e
`/run/retrolinux-install-status`. O código 100 sozinho não identifica a causa.
