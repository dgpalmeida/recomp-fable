# Oakvale · 28/12/2026 · oak25snapshot e oak26depth

Etapa 1 aberta. Acompanhar [travadas](https://github.com/dgpalmeida/recomp-fable/issues/1), [cache](https://github.com/dgpalmeida/recomp-fable/issues/11) e [itens](https://github.com/dgpalmeida/recomp-fable/issues/13).

## Medições de oak25snapshot

Saída 0, controle respondendo nos contadores, sem captura F8. O marcador de 30 FPS após o áudio de Oakvale delimita uma amostra aproximada que inclui conversas. Dados de frames.csv em ms.

| Quadros | Tempo | FPS | p99 produção | Máximo | Produção acima de 100 ms | Janela acima de 100 ms |
| --- | --- | --- | --- | --- | --- | --- |
| 664–2277 | 53,988 s | 29,88 | 48,07 | 174,37 | 1 | 2 |
| 664–7736 | 236,406 s | 29,91 | 46,35 | 174,37 | 3 | 7 |

Nos 11 limites de 600 quadros a mediana foi 32,89 ms, máximo 44,81. Em oak23catalog os 19 limites excederam 85 ms. Em oak24preview os dez limites no trecho manual antes de F8 ficaram abaixo de 50 ms. Manter desativado o relatório longo. Os percursos não são idênticos.

Na amostra estendida, os picos de produção ocorreram nos quadros 1686, 4333 e 7026. O p99 do intervalo entre retornos da janela foi 61,16 ms. Para 7.057 quadros pareados, a mediana entre produção e coleta pela janela foi 0,33 ms e o p99 foi 28,49 ms. Da coleta até o retorno, mediana 30,07 ms e p99 31,07 ms. Esses relógios não medem a exibição física. Não há causa confirmada para as três pausas.

O cache aceitou 123 binários no quadro 244, com maior lote de 5,952 ms. Quatro compilações adicionais não registraram omissões nem espera. A APU informou quatro faltas de dados na abertura. As janelas de 60 s subsequentes não mostraram novas faltas. O controlador USB precisou de atendimento pela thread do jogo em alguns atrasos. O registro de observação tem buffer, portanto a proximidade temporal não prova causalidade.

## Mudanças experimentais em oak26depth

- A análise das oito capturas de oak24preview identificou um lote de 1.057 triângulos nas cinco telas de Ursinho e ausente nas três seguintes. O lote desenha no alvo principal com teste de profundidade ativo. Ainda não há prova de que seja o modelo. A comparação de Xbox na mesma tela continua pendente.
- Adaptação para o caminho OpenGL de programas de vértice do [XRecomp c71b7b787](https://github.com/MisterAlex95/Xrecomp/commit/c71b7b787). Consultar o pedido de limite de profundidade no executor síncrono, respeitar o intervalo válido e preservar a regra anterior nos demais desenhos. Não alterar CPU ou Vulkan. Não identificar itens por endereço fixo.
- Consultar amostras que passaram nos testes do OpenGL em lotes de estado semelhante. Aguardar disponibilidade sem bloquear, sem sobrepor a consulta do jogo. Até 256 resultados, espaçados por pelo menos 15 quadros. Salvar item-samples.csv no fechamento normal. Ausência de linhas pode significar filtro sem correspondência. A contagem positiva não garante que o objeto ficou visível após as demais passagens. Ver [glGetQueryObject](https://docs.gl/gl4/glGetQueryObject).
- A apresentação D3D11 tenta dois buffers e FLIP_DISCARD, com retorno ao modo legado se a criação falhar. A cena continua com VSync e o mesmo ritmo solicitado pelo jogo. Ver [orientação da Microsoft](https://learn.microsoft.com/windows/win32/direct3ddxgi/for-best-performance--use-dxgi-flip-model). FABLE_LEGACY_PRESENT=1 força o caminho antigo para uma sessão de controle.
- Reduzir relatórios USB de rotina preservando o contador de cinco segundos, o monitor de inicialização e o processamento do controle. FABLE_USB_VERBOSE=1 recupera os detalhes. Ajustar armazenamento local por thread no decodificador DXT do MinGW e inicializar os vetores temporários ao restaurar o estado USB.

## Verificações e reprodução

A RTX 3060 Ti vinculou 127/127 programas pelo código e pelo cache regenerado. Restauração em 43,78 ms somados, sem disco nem desenho. Foram conferidos fonte por fonte, ordem de abertura, cabeçalhos e hash do executável preparado. test-present.c criou uma janela oculta, enviou seis quadros e redimensionou a janela em cada modo. Não mede fluidez em jogo.

Com os objetos locais de oak25snapshot e sessões concluídas, usar nomes de catálogo e sessão inéditos para reproduzir. Os comandos abaixo documentam a sessão já preparada.

```powershell
$py = './work/toolchain/python/tools/python.exe'
& $py tools/windows/shader-catalog.py oak-union26 oakvale oak20kernel oak22buffer oak23catalog oak24preview oak25snapshot
& $py tools/windows/check-shaders.py oak-union26 --depth-output oak-depth26
& $py tools/windows/check-shaders.py oak-depth26
& $py tools/windows/build-depth.py
./tools/windows/Run-NativeTest.ps1 -Variant oak26depth -Executable work/recomp/windows-mingw/oak-depth/fibers-depth.exe -DepthBuild -ShaderCatalog oak-depth26 -Seconds 600 -PrepareOnly
```

Combinar o teste antes de retirar -PrepareOnly. Repetir a rota, parar na tela de cada item por três segundos e fechar pela janela. Não é necessário usar F8. Verificar item-samples.csv, frames.csv, comportamento do controle e possíveis defeitos em céu, terreno, sombras e interface. Comparar com o modo legado em outra sessão se necessário. Várias mudanças na mesma build impedem atribuir um ganho a uma mudança isolada.
