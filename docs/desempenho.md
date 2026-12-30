# Desempenho

Prioridades: evitar regressões, reduzir overhead da interface, manter drivers e segurança, medir no mesmo hardware. A sessão usa renderer por software com alternativa acelerada, cache de imagens/textos, transições com fundo fixo, opções de modo leve e otimização PGO na compilação quando disponível. Calibração conservadora mantém fallback; não recompila kernel para cada PC.

## Benchmark

Execute no sistema instalado, mesmo perfil, monitor, temperatura aproximada, sem downloads. Faça três repetições, use mediana e P95. Registre boot, tempo até quadro, consumo de RAM, renderizador, CPU e I/O. Não compare VMs e PCs diferentes como se fossem o mesmo hardware.

## Jogos
Em R13, a instrumentação Libretro mede cadência `retro_run`, callbacks, intervalos, 1% low aproximado, lacunas longas, vídeo e áudio. FPS do núcleo não equivale a FPS da animação interna nem a frames efetivamente exibidos; emuladores independentes não são instrumentados. Desative a medição se causar incompatibilidade e registre esse estado. Para N64 compare a mesma ROM autorizada, mesma área e duração, entre resolução e núcleo/plugins; não misture estados de núcleos diferentes.

Não alegue ganho ou redução de RAM sem dados comparáveis.
