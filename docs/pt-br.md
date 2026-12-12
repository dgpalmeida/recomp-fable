# Português do Brasil

As edições consultadas de *The Lost Chapters* para Xbox não listam português. O catálogo da edição europeia Classics registra inglês e francês, e o da edição norte-americana Platinum Hits registra inglês e espanhol. O suporte do Steam também marca PT-BR como indisponível na edição clássica de Windows. [Redump Europa](https://redump.info/disc/29622) · [Redump EUA](https://redump.info/discs?dumper=h0lylag) · [Steam](https://help.steampowered.com/pt-br/wizard/HelpWithGameTechnicalIssue?appid=204030)

A GameVicio publicou uma tradução dos menus e das legendas para Windows. A compatibilidade dos arquivos com o Xbox ainda precisa ser verificada. A página de *Fable Anniversary* no Steam lista interface e legendas oficiais em PT-BR. [GameVicio](https://www.gamevicio.com/traducoes/) · [Ficha da tradução](https://g.ggames.com.br/files/file/555-traducao-fable-the-lost-chapters-ptbr/) · [Anniversary no Steam](https://store.steampowered.com/app/288470/Fable_Anniversary/)

Na imagem disponível, o texto de Xbox usa `text.biz`. Confirmei que o banco descompacta para `BIGB` e que o executável inglês referencia `Data/eang`. Veja os caminhos, hashes e resultados em [Análise da imagem de Xbox](analise-da-imagem-xbox.md).

## Teste de localização

1. Inventariar a árvore `data/` do Xbox com `tools/Inspect-Game.ps1`. Procurar `text.big`, fontes e configuração de idioma. Identificar qual pasta é lida na revisão escolhida.
2. Comparar o `text.big` do Xbox com o formato documentado para PC. Confirmar se a ferramenta consegue ler registros e reconstruir uma cópia idêntica antes de editar. O FableDecomp documenta UTF-16LE para as strings do PC e inclui `tools/text_build.py`. [Formato e ferramenta](https://github.com/BuffJesus/FableDecomp/blob/3a03a83e406951c6c3d87b0ba03946b02676ad71/docs/formats/TEXT.md)
3. Alterar uma entrada de menu e uma legenda de teste numa cópia de trabalho. Preservar identificadores e marcadores. Conferir `á`, `ã`, `ç` e `ê`, largura de linha e reprodução da voz original no XRecomp. Repetir no `.nro` quando o port chegar ao mesmo trecho.
4. Se os formatos forem compatíveis, avaliar o aproveitamento das strings da tradução comunitária e confirmar a autorização de redistribuição antes de publicar um patch. Se os bancos diferirem, mapear as entradas pelos identificadores antes de gerar o arquivo para Xbox.
