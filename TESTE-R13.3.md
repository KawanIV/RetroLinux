# R13.3 — aceitação e regressão do instalador

O erro reproduzido na R13.2 era:
`E: Internal Error, Pathname to install is not absolute 'ucf_3.0052_all.deb'`.

Antes do build, execute `python3 -B tests/test-offline-installer.py`.
O teste é seguro: usa pacotes sintéticos e bancos dpkg isolados, sem
montagem de disco ou acesso à rede. Deve aprovar as duas transações
reais (BIOS/UEFI), além das verificações de dependências e integridade.

Gere a ISO R13.3 e confira o SHA-256, installer-check.txt e boot-report.txt.
A verificação deve apresentar apenas URIs file: do conjunto local,
e o arquivo installer-check.txt deve confirmar ambos os modos no SquashFS.

Execute a matriz de instalações em VMs descartáveis de TESTE-R13.2.md:
- BIOS Legacy com a rede desconectada;
- UEFI x64 com a rede desconectada;
- BIOS com rede;
- UEFI x64 com rede.

Em todos os casos, confirme que o Calamares conclui a instalação, remova
a ISO e reinicie no mesmo firmware. Confira o primeiro acesso e
/boot/grub/grub.cfg. O teste sem rede é o prioritário.

Caso surja erro, registre a etapa exata e a mensagem completa antes de
reiniciar a sessão Live. Exporte o diagnóstico completo se possível.
Não utilize discos físicos com dados até a validação em VMs. Secure Boot
e UEFI de 32 bits não fazem parte desta matriz.
