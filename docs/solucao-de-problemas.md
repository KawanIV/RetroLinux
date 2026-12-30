# Solução de problemas

- **Tela preta / boot lento:** aguarde a carga inicial, confira o modo Live e a entrada do boot; exporte diagnóstico. Se instalado, tente modo seguro/Clássico. Não desligue durante instalação ou atualização.
- **Calamares falha:** preserve o log, confira espaço e validação squashfs. Não repita particionamento destrutivo sem backup.
- **Wi-Fi ou áudio:** atualize redes/dispositivos e confira sinal; não informe senha em logs. Teste Ethernet e a saída de áudio padrão.
- **Controle não reconhecido:** verifique Bluetooth/USB, tela de teste e mapeamento. Controle genérico pode precisar de configuração.
- **Lentidão N64:** teste modo legado, resolução interna baixa e núcleos alternativos; faça backup de saves.
- **Artes ausentes:** confirme rede e nome do arquivo; nem todo título ou mod está catalogado.
- **Atualização recusada:** não desabilite assinatura/hash. Confirme canal, chave pública, data/hora, espaço e release aprovada.
- **Build conclui mas QEMU falha:** baixe artefato de teste se disponível e registre a última captura, não publique stable.

Ao abrir issue, informe versão, hardware, comportamento esperado, passos e relatório filtrado. Não envie credenciais, ROMs ou saves.
