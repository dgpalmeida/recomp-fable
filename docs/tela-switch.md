# Tela do Switch 1 e teste oak27wide · 28/12/2026

Experimento de Windows para [#14](https://github.com/dgpalmeida/recomp-fable/issues/14), ligado a [#12](https://github.com/dgpalmeida/recomp-fable/issues/12). A [oak26depth](oak26.md) continua preparada em 4:3. A etapa 1 segue aberta. [Resultado da oak27wide](switch.md) em PC com boa avaliação da câmera, textos esticados e ursinho invisível.

## Área visível

O [Switch 1](https://www.nintendo.com/pt-br/gaming-systems/switch/tech-specs/) usa tela de 1280×720 e permite saída até 1920×1080 na TV. Ambos os formatos são 16:9. Ajustar ao tamanho real da saída, incluindo TV em 720p, sem presumir 1080p só porque o aparelho está na base.

| Destino | Cena com câmera 16:9 | Conteúdo 4:3 | Margem por lado em 4:3 |
| --- | --- | --- | --- |
| Portátil ou TV 720p | 1280×720 | 960×720 | 160 px |
| TV 1080p | 1920×1080 | 1440×1080 | 240 px |
| Monitor 1024×768 | 1024×576 | 1024×768 | Cena ampla com 96 px acima e abaixo |

O renderizador do teste ainda produz 640×480. O tamanho de apresentação não mede a resolução interna. Em duas capturas de exploração a variação de cor ocupa as linhas 0 a 479. No diálogo PT-BR vai de 53 a 438 e no tutorial e na captura do Ursinho, de 53 a 420. O levantamento amostrou o canal verde a cada 13 colunas a partir de x=2 e considerou ativa a linha com amplitude acima de oito. Um corte central para 640×360 preservaria apenas as linhas 60 a 419, inclusive. Evitar zoom automático por faixas escuras.

## Câmera e apresentação

O [trabalho de câmera do XRecomp](https://github.com/MisterAlex95/Xrecomp/commit/4f0bb874362bc4afe3909c3d131f736dbfb36e70) identifica as funções de projeção e das faixas cinematográficas. Conferi ambas nos módulos europeus locais. A versão Windows herdada ignora a notificação de tela ampla e a contagem de triângulos.

Na oak27wide a projeção de uma câmera de tela cheia 640×480 em 4:3 multiplica o coeficiente horizontal por 0,75, mantém o vertical e informa 16:9. O exemplo de campo horizontal original de 60° passa a cerca de 75,18° com a mesma altura. A alteração só se aplica à cópia de compilação. Nenhum ponteiro de memória do jogo é substituído. O alvo das faixas de cenas 3D originalmente em 16:9 passa a 4:3 antes da apresentação anamórfica. Filmes pré-gravados não usam esse ajuste.

O apresentador aguarda a primeira câmera elegível. Segue a heurística de 5.000 triângulos com duas confirmações da política de proporção do XRecomp. Vídeo detectado usa 4:3. A janela salva até 256 mudanças em display.csv ao fechar. Menus com cena 3D ao fundo podem ser classificados como jogo. Textos, ícones e minimapa compostos no mesmo quadro ainda podem ficar mais largos. A captura F8 guarda a imagem interna antes do ajuste da janela. Para conferir as proporções, capturar também a janela apresentada.

## Custos e limites

Uma cena elegível troca a propriedade dos buffers sob a trava de apresentação e evita uma cópia de 1.228.800 bytes. A 30 FPS, são 36,864 MB/s de dados que deixam de ser copiados caso todos os quadros sejam elegíveis. A conversão anterior e a transferência para a GPU permanecem. No microteste local de uma thread, dois ensaios com dez rodadas de 240 entregas por caminho mediram medianas de 73,55 e 74,46 µs para cópia e menos de 1 µs para troca. Isso economiza menos de 0,1 ms por quadro nesse ensaio. Não explica pausas de 100 ms. A câmera mais larga pode aumentar a quantidade de objetos desenhados.

No Switch, priorizar o caminho de apresentação direto da GPU. A [documentação da NVIDIA para Tegra](https://docs.nvidia.com/jetson/l4t/Tegra%20Linux%20Driver%20Package%20Development%20Guide/graphics_opengl.html) explica o risco de interromper o paralelismo ao ler a imagem de volta pela CPU. Medir no console antes de escolher o backend.

## Política portátil de resolução

Os cabeçalhos em tools/display separam destino, proporção e escala. O adaptador usa [libnx](https://switchbrew.github.io/libnx/applet_8h_source.html) após appletMainLoop. A integração deve sinalizar retomada e mudança de resolução, fornecer o tamanho real do desenho e recriar buffers somente em um ponto seguro. O código ainda não foi compilado com devkitA64 nem ligado a um renderer do console.

- Em clocks padrão, começar em 640×480 no portátil e 960×720 na TV. Teto proposto de 960×720 e 1280×960 respectivamente, reduzido conforme a saída. A câmera é anamórfica. Cada degrau interno acrescenta 160×120 às dimensões. O teto de TV tem quatro vezes os pixels da base e só deve ser usado se houver margem.
- A 30 FPS, reduzir após três amostras consecutivas de GPU acima de 30 ms e subir após 60 abaixo de 24 ms. Pausa de 12 amostras após trocar. Ignorar menus, carregamentos, vídeo, falta de medição e situações limitadas pela CPU. Com medição indisponível, usar perfil fixo. Os parâmetros são hipóteses. A escala dinâmica não foi ativada no Windows.
- Testados em C com MinGW os retângulos, transições de cena, limites e estabilização da escala. Simulação de libnx com encaixe, redimensionamento posterior, menu, falha de consulta, recuperação e retirada. O ensaio não valida o hardware.

## Reprodução e validação

Com a build local oak26depth e as dependências descritas em [oak26.md](oak26.md), gerar a variante em diretório separado. Não repetir o preparo de sessão existente.

```powershell
$py = './work/toolchain/python/tools/python.exe'
& $py tools/windows/build-wide.py
& $py tools/windows/test-wide.py
./tools/windows/Run-NativeTest.ps1 -Variant oak27wide-repeat -Executable work/recomp/windows-mingw/oak-wide/fibers-wide.exe -WideBuild -ShaderCatalog oak-depth26 -Seconds 600 -PrepareOnly
```

Os testes test-display.c e test-switch-output.c são programas C11 independentes. O teste Windows confirmou pelo estado do D3D11 os seis retângulos da tabela em duas configurações de apresentação. Exercitou também a fórmula da câmera, repinturas, quadros omitidos e a propriedade dos buffers. Não abriu o jogo.

Combinar o teste com Doug antes de retirar -PrepareOnly. Usar a mesma rota nas duas builds, incluindo giro de câmera, vegetação nas bordas, diálogo, Ursinho e chocolates. Conferir nitidez, enquadramento, formato de ícones redondos e p99. Em caso de regressão, manter oak26depth como controle. A validação no Switch exige abertura completa, menus, intro, saves e campanha nas duas modalidades.
