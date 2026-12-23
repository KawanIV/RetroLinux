# Validação local R11.4

- 15 suítes Python executadas com Python do sistema, inclusive Cairo e os 4 testes novos R11.4: sucesso.
- Scripts de teste de login, sessão, tema, verificador SquashFS (fixture), watchdog e sons: sucesso.
- Launcher compilado e executado com biblioteca SDL2 real disponível no ambiente, adaptadores locais temporários de headers e fontes Cairo para preview (SDK SDL2/SDL_ttf não disponível aqui); smoke-test e scan dos dez consoles, incluindo filtro EBOOT.BIN: sucesso. A build Debian usa SDL_ttf original.
- Prévia de 19 telas gerada pelo renderer do launcher; não representa teste em hardware real.
- Não foi compilada a ISO completa; dependências de rede, releases oficiais, instalação Calamares, emuladores independentes, hardware USB e navegador real dependem de teste externo. PGO será aplicado no ambiente de compilação Debian e tem fallback baseline.
- Não há comparação de desempenho pós-R11.4 no Celeron; usar benchmark e logs em hardware real.

## Revisão WebApps
- Testes de registro .desktop, exclusão, perfis, classes de janela, validação de URLs e barras: aprovados. Launcher recompilado e smoke-test aprovado no adaptador SDL local. A experiência em Firefox ESR e WebKitGTK e o download real aguardam teste na ISO.

## Revisão final de boot e transições
- Launcher recompilado com adaptador SDL local, smoke-test de pixels: o fundo transparente deixa um fundo de outra cor intacto, enquanto o bloco permanece visível. 
- Teste real do processo SDL em driver dummy: primeiro quadro -> marcador ready -> confirmação released -> início da animação/menu. A integração visual de Plymouth, LightDM e GTK precisa de boot em VirtualBox e hardware real.
- Benchmark sintético local da transição de mosaico: média 2,26 ms, p95 2,63 ms (ambiente de desenvolvimento, não Celeron; variação de execução).

## Revisão de avatares 16-bit
- Compilação do launcher e smoke-test local novamente aprovados.
- 31 atributos, testes de variação por categoria e transparência, persistência/migração; GTK obtém o sprite do mesmo rasterizador C++ e guarda cache limitado. Prévia da tela principal e seletor produzidas pelo launcher real em modo headless (adaptador SDL/TTF local).
- Testes de menu rápido, WebApps e handshake de boot passaram; ROMsGames adicionado ao catálogo como site externo, sem garantia de disponibilidade ou autorização dos catálogos.
- Itens de avatar livres nessa versão; sem pagamentos, integração de desbloqueios ou veículos/companheiros animados. Validação visual e desempenho no hardware alvo aguardam a ISO.
