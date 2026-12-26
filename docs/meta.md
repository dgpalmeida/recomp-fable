# Meta do Recomp Fable

Levar a edição europeia de Xbox de *Fable: The Lost Chapters* ao Switch 1, mantendo uma versão de referência no Windows. Escopo de idioma limitado a PT-BR e inglês.

**[Etapa atual · 1 de 8](https://github.com/dgpalmeida/recomp-fable/issues/1)** · [Acompanhar todas as etapas no GitHub](https://github.com/dgpalmeida/recomp-fable/issues/9)

Registrar tarefas e decisões nas [Issues](https://github.com/dgpalmeida/recomp-fable/issues). Atualizar esta página depois de cada validação. Registrar a versão, a medição, o resultado percebido e as pendências na [retomada](retomada.md). Avançar na ordem abaixo quando houver evidência de conclusão.

| Etapa | Objetivo | Como validar | Estado |
| --- | --- | --- | --- |
| [1](https://github.com/dgpalmeida/recomp-fable/issues/1) | Eliminar travadas recorrentes | Repetir a rota de Oakvale, verificar se os picos periódicos desapareceram no jogo e na janela e confirmar a fluidez com Doug. | Em teste |
| [2](https://github.com/dgpalmeida/recomp-fable/issues/2) | Estabilizar 30 FPS | Verificar intervalos próximos de 33,3 ms durante movimentação, câmera e interação, sem alterar a velocidade do jogo, o áudio ou os comandos. | Pendente |
| [3](https://github.com/dgpalmeida/recomp-fable/issues/3) | Corrigir a inicialização do controle | Testar controle e teclado desde o menu em aberturas consecutivas, sem reiniciar para recuperar a entrada. | Pendente |
| [4](https://github.com/dgpalmeida/recomp-fable/issues/4) | Finalizar PT-BR e inglês | Alternar os bancos, conferir interface, acentos, ícones, falas e legendas após reiniciar e carregar um save. | Pendente |
| [5](https://github.com/dgpalmeida/recomp-fable/issues/5) | Preparar modificações externas | Carregar uma textura de teste, desativá-la e recuperar a original sem modificar os arquivos do jogo. | Pendente |
| [6](https://github.com/dgpalmeida/recomp-fable/issues/6) | Iniciar o port para Switch | Gerar um .nro reproduzível e verificar inicialização, leitura dos dados, vídeo, áudio e entrada. | Pendente |
| [7](https://github.com/dgpalmeida/recomp-fable/issues/7) | Validar no Switch 1 | Testar no aparelho em modo portátil, medir memória e tempo de quadro, conferir saves e comandos e comparar com o Windows. | Pendente |
| [8](https://github.com/dgpalmeida/recomp-fable/issues/8) | Melhorar os gráficos opcionalmente | Comparar um pacote gráfico ligado e desligado, medir o custo no PC e no console e preservar o modo original. | Pendente |

## Próxima comparação

Usar o [procedimento da oak20kernel](retomada.md) com o controle conectado. Repetir cerca de um minuto de exploração, girar a câmera e interagir com um personagem. Fechar pela janela para gravar os tempos. Separar menu e carregamento do trecho medido. Se as durações variarem, comparar os picos por minuto.

| Indicador em Oakvale | oak19quietB | oak20kernel |
| --- | ---: | ---: |
| Duração | 53,90 s | A medir |
| FPS médio | 28,59 | A medir |
| Tempo de quadro no percentil 99 | 111,90 ms | A medir |
| Maior intervalo entre quadros | 235,04 ms | A medir |
| Intervalos acima de 100 ms no jogo | 19 | A medir |
| Intervalos acima de 100 ms por minuto no jogo | 21,15 | A medir |
| Inícios desses intervalos na faixa de 200 ms mais frequente do ciclo de 2 s | 16 de 19 | A medir |
| Intervalos acima de 250 ms no jogo | 0 | A medir |
| Intervalos acima de 100 ms no retorno da janela | 28 | A medir |

## Organização local

- O código de preparação e análise fica em [tools/windows](../tools/windows/). Os binários, dados privados e medições ficam em `work/`, fora do Git.
- Preservar a mídia e a extração de origem, os saves, as traduções, os objetos de compilação em uso e as pastas referenciadas pelos scripts. A pasta `game` de um teste pode ser uma junção para dados compartilhados.
- A referência jogável é `oak19quietB`. As cópias antigas de `game` em `oak17o2`, `oak18smooth` e `oak19quiet` eram idênticas à referência e foram removidas em 26/12/2026. Cada pasta manteve um inventário SHA-256, os registros e os saves. O cache de shaders de `oak17o2` continua em uso.
