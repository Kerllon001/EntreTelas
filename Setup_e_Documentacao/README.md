# EntreTelas

O EntreTelas ajuda quem testa interfaces a responder uma pergunta simples: **onde a tela mudou depois de uma atualização?** A aplicação compara duas capturas alinhadas, destaca as diferenças sobre a imagem atual e mostra as coordenadas de cada região. Quem revisa a interface decide se a mudança é esperada.

Projeto de Computação Gráfica de **Luis Fernando Correa Teixeira**, **Kerllon Leonardo Costa Pinto** e **Thiago Souza Lima e Lima**.

## Como abrir

Na pasta **EntreTelas**, no Windows, clique duas vezes em **Iniciar_EntreTelas.cmd**. O atalho procura primeiro o ambiente virtual do projeto e também pode usar um Python com as dependências instaladas. Mantenha o terminal aberto durante o uso. Se precisar preparar o ambiente, execute os comandos abaixo na pasta do projeto.

**Windows, com Python 3.12 instalado** (Prompt de Comando ou PowerShell):

```console
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py --abrir
```

**Linux e macOS, com Python 3.12 instalado**:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py --abrir
```

O endereço padrão é `http://127.0.0.1:8765`. A opção `--porta 8766` permite trocar a porta caso esteja ocupada. Use **Ctrl+C** no terminal para encerrar. A instalação inicial precisa de internet. Com as dependências instaladas, a comparação funciona offline. O ambiente verificado foi Windows 11, Python 3.12.14, NumPy 2.3.5 e Pillow 13.0.0.

## Primeira comparação

1. Em **Referência**, selecione a captura de antes. Em **Captura atual**, selecione a de depois. Clique em **Analisar capturas**.
2. Alterne entre **Lado a lado**, **Máscara** e **Resultado anotado**. Abra **Coordenadas das regiões** para relacionar cada número à caixa na resolução original.
3. Para usar suas próprias capturas, mantenha tamanho da janela, zoom, tema e rolagem iguais. Escolha PNG ou JPEG estáticos, até 4 milhões de pixels, 8.192 pixels em cada lado e 32 MiB por arquivo na interface. PNG preserva as cores originais.

| Parâmetro             | Intervalo            | O que muda                                                                                                                   |
| --------------------- | -------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Limiar de diferença   | 1 a 255              | Diferença mínima, em níveis de cor, no canal RGB mais alterado após a suavização. Um valor baixo aceita variações discretas. |
| Área mínima da região | 1 a 4.000.000 pixels | Quantidade mínima de pixels que atingiram o limiar dentro de cada componente. Aumentar o valor suprime grupos pequenos.      |

## Como o detector funciona

1. **Aquisição e validação.** O navegador envia duas imagens ao servidor Python no próprio computador. O Pillow verifica o formato pelo conteúdo, decodifica a imagem e confere seus limites. O servidor informa erros de arquivo, tamanho e parâmetros. Imagens de dimensões diferentes exigem novas capturas alinhadas.
2. **Preparação.** A orientação EXIF é aplicada quando presente. A transparência é composta sobre branco, evitando diferenças causadas por cores invisíveis. A conversão para RGB de 8 bits coloca os arquivos na mesma representação. Um filtro gaussiano de raio 0,8 px atenua pequenas oscilações nas bordas.
3. **Segmentação.** Para cada posição, o NumPy calcula o maior valor absoluto das diferenças entre os canais R, G e B. A subtração usa inteiros com sinal. O teste `diferença >= limiar` produz a máscara inicial. Usar o máximo entre canais permite perceber trocas de cor mesmo quando o brilho é parecido.
4. **Agrupamento.** Um fechamento de 5 × 5 pixels (dilatação seguida de erosão) conecta traços próximos. A rotulagem agrupa pixels por oito vizinhos, incluindo diagonais. O filtro de área conta os pixels efetivamente detectados antes do fechamento. Cada componente aceito gera uma caixa e seus pixels entram na máscara final.
5. **Exibição.** O servidor devolve a imagem anotada, a máscara binária, as caixas, o total de pixels e o tempo do motor. A interface oferece as três vistas e uma tabela para inspecionar as coordenadas. Zero regiões significa que nenhum grupo satisfez os parâmetros aplicados.

### Relação com Computação Gráfica

| Elemento               | Implementação visível                                                                                                                                                                                                                          |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Coordenadas e escala   | A origem é o canto superior esquerdo da imagem orientada. Uma caixa `(x0, y0, x1, y1)` inclui a primeira coluna/linha e exclui a última. Na imagem exibida com escala `s`, o ponto está em `(s·x, s·y)` em relação ao canto da própria imagem. |
| Proporção              | O navegador ajusta a largura da imagem ao espaço disponível e preserva sua proporção. As caixas já desenhadas sofrem a mesma escala da captura.                                                                                                |
| Composição por camadas | A máscara controla uma sobreposição rosa com opacidade de 38% nos pixels de mudança. O conteúdo continua visível sob a cor.                                                                                                                    |
| Primitivas gráficas    | O Pillow desenha retângulos e etiquetas numéricas sobre cada região, vinculados às linhas da tabela.                                                                                                                                           |
| Máscara e comparação   | A máscara mostra em branco os pixels aceitos. A vista lado a lado permite conferir a referência e a versão atual sem as anotações.                                                                                                             |

## Avaliação

A avaliação controlada usou **oito pares reais de capturas da mesma página fictícia**, com dois controles sem mudanças. O gabarito usa as caixas dos elementos alterados, obtidas do navegador antes de executar o detector. O pareamento associa uma detecção a no máximo uma caixa de referência, em ordem decrescente de interseção sobre união (`IoU`), com corte de 0,50.

| Conjunto        | Pares | Acertos | Extras | Perdidas | Precisão | Revocação |    F1 |
| --------------- | ----: | ------: | -----: | -------: | -------: | --------: | ----: |
| Desenvolvimento |     3 |       2 |      0 |        0 |     100% |      100% |  1,00 |
| Reserva         |     5 |       3 |      0 |        2 |     100% |       60% |  0,75 |
| Todos           |     8 |       5 |      0 |        2 |     100% |     71,4% | 0,833 |

A IoU média das cinco caixas pareadas foi **0,969**. Em **56 medições** do motor a 880 × 560 pixels, a mediana foi **152,7 ms** e o percentil 95 foi **434,2 ms**. Cada caso teve um aquecimento descartado e sete repetições. O tempo inclui a análise e o desenho, sem leitura do arquivo, codificação para transporte ou renderização do navegador.

Os dois erros foram o realce discreto de uma linha e um ponto de 4 × 4 pixels CSS. Após identificar os erros, testar o limiar 5 isolou a primeira mudança. Reduzir a área mínima para 4 com limiar 24 recuperou a segunda. Esses ensaios exploratórios ficam fora das métricas da configuração padrão. Os oito pares vêm da mesma página, com layout fixo. Animações, mudanças de zoom, fonte e rolagem, ou ruído de JPEG, podem gerar marcações sem interesse. O fechamento também pode unir elementos muito próximos.

**Para rodar os testes do aplicativo**, use o Python do ambiente preparado (nos comandos abaixo, substitua `python` pelo executável do ambiente virtual se ele não estiver ativo):

```console
python -m unittest discover -s tests -v
```

O método e as métricas da avaliação controlada estão na página 7 do [relatório em PDF](Documentacao_EntreTelas.pdf#page=7). Na demonstração com os dois prints do Mercado Livre, o EntreTelas marcou 13 regiões e 67.247 pixels com limiar 24 e área mínima de 40 pixels. A execução registrada levou 969,3 ms. Confira as capturas, a máscara e a interface nos [slides da demonstração](docs/Apresentacao_EntreTelas.pdf#page=2).

## Estrutura

| Caminho                       | Conteúdo                                                                  |
| ----------------------------- | ------------------------------------------------------------------------- |
| `app.py`, `interface/`        | Servidor HTTP local, seleção de imagens, controles e visualização         |
| `src/visao.py`                | Aquisição, pré-processamento, segmentação, componentes, máscara e desenho |
| `tests/`                      | Testes automatizados                                                      |
| `docs/`                       | Proposta, apresentação em PDF, roteiro de defesa e relatório editável     |
| `Documentacao_EntreTelas.pdf` | Relatório com método, avaliação, capturas e créditos                      |

## Repositório da equipe

As contribuições individuais ficam registradas no histórico de commits. [EntreTelas no GitHub](https://github.com/Kerllon001/EntreTelas)

## Fontes, créditos e privacidade

- **Dados.** A avaliação controlada usou a página fictícia Oficina Sete. A demonstração usa capturas de um anúncio do Mercado Livre fornecidas pela equipe. O programa analisa os arquivos em memória e mantém o servidor ligado ao endereço de loopback.
- **Pillow 13.0.0.** Leitura e composição de imagens, filtros e desenho. A distribuição declara licença MIT-CMU. [Documentação dos filtros](https://pillow.readthedocs.io/en/stable/reference/ImageFilter.html) · [Licença](https://github.com/python-pillow/Pillow/blob/13.0.0/LICENSE).
- **NumPy 2.3.5.** Matrizes e operações numéricas. Licença principal BSD de três cláusulas. [Operação de valor absoluto](https://numpy.org/doc/stable/reference/generated/numpy.absolute.html) · [Licença](https://numpy.org/doc/stable/license.html).
- **Python 3.12.** Biblioteca padrão para o servidor local, testes e cronometragem. [Documentação do servidor HTTP](https://docs.python.org/3.12/library/http.server.html) · [Licença da PSF](https://docs.python.org/3/license.html).
- **Playwright e Chrome.** Usados durante a avaliação controlada para capturar a página de estoque e testar a interface. [Playwright e licença Apache 2.0](https://github.com/microsoft/playwright/blob/main/LICENSE) · [Condições do Chrome](https://www.google.com/chrome/terms/).
- **Critérios acadêmicos.** Enunciado de Computação Gráfica fornecido pelo professor Pedro Cândido. A solução usa visão clássica, sem modelo treinado, pesos, serviço externo de inferência ou VLM.

## Equipe e uso de IA

Equipe de Computação Gráfica formada por **Luis Fernando Correa Teixeira**, **Kerllon Leonardo Costa Pinto** e **Thiago Souza Lima e Lima**.

A equipe preparou a documentação do projeto. O Codex também auxiliou na implementação e nos testes automatizados. A validação incluiu testes do código e uma comparação manual no navegador.

O roteiro está em [docs/roteiro.md](docs/roteiro.md).
