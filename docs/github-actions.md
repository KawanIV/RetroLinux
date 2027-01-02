# GitHub Actions

## Compilação e validação são operações diferentes

A geração pesada da ISO deve ser disparada **manualmente**: Actions → RetroLinux build → Run workflow, selecione main. O workflow de qualidade pode continuar acionado por alterações em código/testes, sem gerar ISO. Commits de documentação não precisam reconstruir uma imagem. Depois que o build terminar, abra a execução e faça download do artefato `retrolinux-<SHA>`.

O teste de smoke QEMU inicializa a ISO em VM isolada, envia Enter ao menu Live e procura o dashboard por OCR. Se a ISO foi compilada mas o teste falhou, os artefatos devem permanecer acessíveis para diagnóstico manual; não promova o resultado como atualização oficial. Preserve os hotfixes de checkout compatível com o repositório e de metadados de emuladores aplicados na R13. O modelo de workflow da distribuição completa R13.6 usa checkout v6.0.3 e consulta os metadados de releases pelo runner antes do Docker; copia somente o JSON público dos ativos, nunca o token. O aplicador de atualização conserva a implementação já funcional do repositório existente.

## Publicar um canal
1. Gere build em main e confirme o status bem-sucedido e os testes em hardware.
2. Mantenha a chave privada de assinatura apenas no secret `RETROLINUX_SIGNING_KEY` do GitHub Actions, com backup seguro fora do repositório.
3. No workflow **Publish approved packages**, informe run ID da compilação e canal development, beta ou stable.
4. O workflow valida execução aprovada, assina o manifesto e publica os pacotes e assinatura na release do canal. Não confunda a ISO de teste com a publicação de pacotes.
5. Teste atualização em máquina instalada antes de promover stable.

Não inclua tokens, chaves privadas, ROMs ou BIOS comerciais no Git. Verifique as obrigações de código-fonte correspondente antes de distribuir binários/ISO publicamente.

Para migrar o código de uma cópia Git R13.5 já funcional, use o aplicador que acompanha o ZIP R13.6, revendo o diff antes do commit. Não substitua toda a pasta nem as chaves de atualização. A configuração e a chave pública confiável existentes em `config/includes.chroot/etc/retrolinux/` precisam permanecer.

Na R13.4, a compilação verifica os pacotes offline contra o banco dpkg extraído do SquashFS final e simula a remoção dos componentes Live antes de gerar installer-check.txt. Depois, o workflow testa o boot Live em QEMU (BIOS e UEFI/OVMF, sem rede; nenhum disco físico é anexado). Testes de boot Live não comprovam ainda a instalação em disco: execute a matriz manual descrita em TESTE-R13.4.md.

O teste do instalador agora executa APT/dpkg efetivamente em raízes isoladas com pacotes sintéticos, não apenas apt-get -s. A validação do SquashFS compara e executa o auxiliar que realmente foi empacotado.

## Retro64 0.5.1 (R13.5)
O build compila somente candidate-fbconv do ZIP de fontes fixado em scripts/vendor,
no commit upstream 8623e490a8773fcb6c10f424cebbdb0ac44e88ea. Não depende de um
binário baixado com nome semelhante nem do profiler. O pacote cores inclui
retro64_fbconv_libretro.so e seu próprio .info. O workflow também valida e
publica o arquivo de fontes correspondente (com os avisos de licença), seus
hashes e o procedimento para recompilar offline em um ambiente Debian 13 com
as dependências instaladas. O build pode levar mais tempo por compilar o núcleo.
