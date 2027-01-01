# Validação R13.5

- 5 regressões novas passaram: arquivo 0.5.1 e lock/patch, seleção e argumentos do launcher, resolução e separação de saves e estados, montagem real de .deb com payload sintético e metadata, lógica temporal em C++ compilada e executada.
- Testes de emuladores (4), retomada (3), qualidade R13 (5 aprovados, 1 pulado) e relay de diagnóstico passaram.
- O código inclui teste de hover no smoke SDL, que será executado pelo build. Este ambiente não fornece headers de desenvolvimento SDL2 nem checkout upstream do núcleo; a interface SDL alterada e a compilação integral de Retro64 0.5.1 para Debian 13 não foram executadas aqui.
- Não foi gerada uma ISO nova nem executado o atualizador em um sistema real nesta revisão; a publicação e o teste R13.4 → R13.5 são pendentes.
- O arquivo correspondente de fontes Retro64 é produzido pelo build e publicado junto dos pacotes. O patch é a candidata RGBA16 do ZIP original do projeto, não uma versão reconstruída.
