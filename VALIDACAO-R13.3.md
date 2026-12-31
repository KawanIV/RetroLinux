# Validação local da R13.3

## Reproduzido
O auxiliar original da R13.2 foi executado em dois testes de instalação
real APT/dpkg, usando raízes descartáveis e uma dependência sintética
chamada ucf_3.0052_all.deb. Ambos produziram exatamente:
`E: Internal Error, Pathname to install is not absolute 'ucf_3.0052_all.deb'`.
O erro ocorria após a simulação e antes de dpkg instalar os pacotes.

## Corrigido e testado
- APT/dpkg real: os mesmos dois testes aprovados com a R13.3; todos os
  pacotes sintéticos e seus arquivos foram efetivamente instalados nas
  respectivas raízes isoladas.
- 12 testes de instalação offline aprovados, incluindo pacote ausente,
  dependência ausente e versão incorreta, arquivo corrompido, arquivo
  extra, modo inválido, origem de rede e conflito de versões que
  exigiria remoção de outro pacote.
- Verificador final do SquashFS executado com extração simulada e APT
  real; rejeita auxiliar desatualizado e sequência sem unpackfs.
- APT utiliza fontes e índices vazios, inspeção das URIs file: e
  caminhos absolutos. Não usa --no-download com arquivos locais.
- Revisão estática: ferramentas, logs, fases de Calamares, configuração
  e sintaxe do GRUB, preservação das fontes oficiais para pós-instalação,
  limpeza, diagnóstico e helper realmente empacotado.
- Testes de sintaxe, relay e regressões aplicáveis: primeiros acessos (9), envio remoto (9), diagnóstico (6), R13 (6, incluindo 1 teste omitido por dependência local). Aplicador e ZIP verificados.

## Limites
O APT/dpkg foi executado de verdade, mas os pacotes eram sintéticos e
não executavam os scripts de manutenção reais do GRUB. Não houve
instalação do Calamares nem boot em disco virtual/físico neste ambiente,
que não dispõe de Docker/QEMU e privilégios de montagem. A ISO precisa
ser gerada e testada em VMs BIOS/UEFI, conforme TESTE-R13.3.md.
