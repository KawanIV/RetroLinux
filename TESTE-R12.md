# R12 — versão em desenvolvimento, não distribuir ainda

## Compilação e atualizações
- Executar `bash GerarISO.sh` no Linux com Docker Engine disponível, ou GerarISO.cmd no Windows; o contêiner tem privilégios para live-build, portanto use somente código confiável.
- GitHub Actions cria artefatos em pushes; a publicação por canal é manual. Configurar environments com aprovação e segredo RETROLINUX_SIGNING_KEY. Não colocar chave privada no Git.
- Antes de ativar o atualizador, criar /etc/retrolinux/update.json root-owned (ex.: {"repository":"DONO/PROJETO","channel":"beta"}) e /etc/retrolinux/update-key.gpg com a chave pública autenticada exportada via GPG. O atualizador rejeita repositórios não configurados, hashes inválidos, downgrade e mídia Live.
- O pacote local é versão 0.1.12, builds de CI acrescentam o número de execução. As alterações são comparadas por hash de conteúdo; ainda não há rollback transacional validado.
- ROMs fornecidas para testes privados: roms-test/NES e roms-test/N64. O Git e Docker ignoram essa pasta. Para ISO exclusivamente privada, use GerarISO.cmd -PrivateTestRoms (Windows) ou bash GerarISO.sh --private-test-roms (Linux); o build insere somente os arquivos locais fornecidos e marca a ISO PRIVATE-TEST. Nenhuma ROM incluída no ZIP.

## Hardware
- Testar seleção de layout, resolução, frequência e orientação com dois monitores, confirmar e deixar expirar a reversão; testar desconexão durante reversão.
- Testar notebook, touchpad, bateria, teclado virtual e cursor em PCManFM/Firefox/WebKit.
- Verificar quatro controles, reconexão e combinação Start + Select de um único controle. A associação P2–P4 ainda é local à sessão do menu; não equivale ao roteamento de portas do emulador.
- Testar áudio original, volume, desativação e pausa durante jogos; a emenda do MP3 precisa ser avaliada em hardware.
- Testar backup local com pouco espaço, garantindo que credenciais e ROMs não entrem no ZIP.

## Importador inteligente
- Ativado por padrão em Configurações > Biblioteca e artes. O monitor usa inotify na pasta ~/RetroLinux/Downloads; apenas eventos e uma conciliação limitada na inicialização, sem varrer a biblioteca em loop.
- Firefox: testar downloads com sufixo .part e renomeação final na pasta padrão. WebKit: testar também salvamento explícito fora da pasta padrão. Outros destinos do Firefox podem ser importados pelo botão Importar jogos em Arquivos.
- O PCManFM permanece integralmente disponível. O seletor de console aparece ao retornar ao dashboard; pode-se adiar ou cancelar sem perder o download.
- Importação preserva o arquivo original por padrão, inclusive compactados. É necessária folga para a cópia/extração; arquivos grandes e compactados com expansão excessiva são rejeitados. Não elimina os downloads automaticamente.
- Validação de formatos, assinaturas e DATs já armazenados localmente. Sem tentar adivinhar o sistema de .iso/.chd genéricos. BIOS/firmware: verifica nomes de arquivos/metadados dos núcleos instalados, não garante que sejam autênticos ou funcionais.
- ZIP, RAR e 7z: extração em staging privado via libarchive. Testar RAR/7z reais e com senha (protegidos não são importados); links, caminhos absolutos/travessia e arquivos especiais são recusados.
- Jogos multi-CD: playlists M3U/CUE/CCD existentes e conjuntos numerados no mesmo compactado; agrupamento de discos baixados separadamente depende de playlist ou organização manual. Pastas complexas de PS3 não são reconstruídas automaticamente.
- Artes via preferência existente de busca automática; somente metadados e imagens, nenhuma ROM é buscada pelo sistema.
- Validação local: testes Python, ZIP artificial e evento de rename/close no inotify. Compilação integral C++/Docker, boot em VM, RAR e integração real dos navegadores ainda requerem validação.

## Diagnóstico remoto (opcional)
- Em Configurações > Diagnóstico > Diagnóstico remoto, autorize explicitamente o envio. O sistema envia JSON filtrado por HTTPS ao aplicativo Google Apps Script, que envia o ZIP para relatorios.retrolinux@gmail.com. O destino e a URL são pré-configurados; não há SMTP, senha, token ou envio ao GitHub na ISO.
- O código do receptor está em integrations/google-apps-script/RetroLinux_R12_Relatorios.gs. Implantar como aplicativo web executado pelo proprietário e acessível sem login. URL /exec deve retornar {"ok":true,"code":"ready"} em aba anônima. A nova URL foi confirmada pelo usuário; o primeiro envio real ainda precisa ser validado.
- Testar conexão faz somente GET, sem relatório. Enviar agora exige autorização e usa POST; o cliente só remove da fila após confirmação "sent" ou "duplicate" com ID exato do relatório. A resposta HTML, redirecionamentos para login, cotas e falhas mantêm o relatório pendente.
- Envio em segundo plano, fila de 20 relatórios, retry com backoff, falhas agrupadas em 15 minutos. A alteração de URL exige nova autorização; itens antigos não são redirecionados automaticamente. Limites do receptor: 50 envios/dia e 5 por identificador/dia; endpoint público não autentica instalações.
- Relatório remoto filtrado contém métricas selecionadas e identificador aleatório persistente; não inclui logs brutos, URLs, nomes de jogos, perfis, tokens, ROMs, screenshots nem saves. O diagnóstico completo permanece local. Em modo Live sem persistência, a fila pode desaparecer no reboot.
- Validação: testes locais do cliente e receptor com mocks. Falta confirmar implantação remota e envio real antes de distribuir.

## Wi-Fi e Bluetooth
- Rede e Wi-Fi: intensidade real de 0 a 100% informada pelo NetworkManager, redes ordenadas por conexão/sinal e botão Atualizar redes (força nova busca).
- Bluetooth: Atualizar dispositivos inicia descoberta por 6 segundos, lê RSSI durante a busca e encerra sua própria sessão de descoberta. O nível é expresso em dBm, com indicação aproximada de qualidade; alguns dispositivos conectados/pareados não expõem RSSI e são exibidos como Sem leitura.
- Ambas as operações usam o backend assíncrono das configurações; não há varredura periódica extra. Testar no notebook com Wi-Fi e Bluetooth reais, inclusive descoberta em adaptadores antigos.


## Revisão pós-R12 — pendente de teste real
- Passe o mouse sobre blocos/linhas: o foco deve seguir o ponteiro, sem abrir nada até clicar.
- Conecte uma TV: resolução preferencial do monitor (EDID), sem corte de interface. Teste somente 1/2, espelhar e estender (Apps no segundo monitor). Após aplicar, confirme em até 30 segundos por F2 ou pela linha Manter resolução. Reinicie e confira o modo lembrado (modo instalado ou Live com persistência).
- Conecte ao Wi-Fi com senha correta/incorreta: confira Caps Lock, animação durante autenticação, resultado e atualização das redes. Senha não deve aparecer em relatório.
- Feche navegador ou Arquivos: retorno animado ao bloco selecionado (desabilitado no modo máximo desempenho).
- ROMs próprias em roms-test/NES e/ou roms-test/N64: confirme geração PRIVADA no compilador interativo ou use a opção explícita; a versão pública e o CI não incluem ROMs.
