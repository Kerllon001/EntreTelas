# Roteiro de apresentação e defesa do EntreTelas

Equipe de Computação Gráfica formada por **Luis Fernando Correa Teixeira**, **Kerllon Leonardo Costa Pinto** e **Thiago Souza Lima e Lima**.

Reserve cerca de **10 minutos para a exposição e 3 minutos para a demonstração**. Se a aula permitir apenas 12 minutos no total, mostre o caso do ponto diretamente na discussão dos limites e abrevie a descrição das bibliotecas. Antes de começar, deixe o aplicativo aberto e os dois prints do Mercado Livre à mão.

## Problema e público · 1 minuto

Mostre os dois prints do anúncio no Mercado Livre. Peça para a turma localizar a mudança no banner e na quantidade selecionada. Uma pessoa que testa uma interface faz esse tipo de revisão depois de atualizar o sistema. O EntreTelas recebe a referência e a captura atual e indica onde concentrar essa revisão. A decisão sobre a mudança ser desejada cabe a quem conhece a aplicação.

## Dados e arquitetura · 1 minuto e 15 segundos

A avaliação controlada usou uma página de estoque fictícia renderizada no Chrome em 880 × 560 pixels. Para a demonstração, use os prints do anúncio de notebook em 1.365 × 767 pixels. Os dados da oficina foram criados para a demonstração. Para cada variante, o navegador registrou a posição dos componentes modificados, produzindo um gabarito independente do detector.

Mostre a relação entre três arquivos. `interface/controles.js` envia o par e os parâmetros ao servidor local de `app.py`. O servidor valida os arquivos e chama `analisar` em `src/visao.py`. O motor devolve máscara, captura anotada, coordenadas e tempo. A análise não precisa de conexão com um serviço de IA.

## Do arquivo à caixa · 2 minutos e 15 segundos

1. **Preparar a entrada.** O Pillow decodifica os PNGs ou JPEGs, aplica a orientação EXIF quando necessário, compõe transparências sobre branco e converte as imagens para RGB. Isso evita, por exemplo, comparar a cor interna de um pixel totalmente transparente que aparece branco nas duas entradas. Uma suavização gaussiana de raio 0,8 pixel reduz oscilações finas, com o custo de atenuar detalhes pequenos.
2. **Decidir quais pixels mudaram.** Na mesma posição das duas imagens, subtraia os valores de cada canal e tome o maior valor absoluto. Se apenas o vermelho passar de 100 para 140, a diferença será 40. Com limiar 24, esse pixel será marcado. Na implementação, a subtração usa inteiros com sinal para representar também diferenças negativas antes de aplicar o valor absoluto.
3. **Transformar pixels em regiões.** Um fechamento de 5 × 5 reúne traços próximos. A rotulagem usa oito vizinhos, inclusive diagonais. A área mínima exige uma quantidade suficiente de pixels que passaram pelo limiar no componente. A região aceita recebe uma caixa definida pelos extremos desses pixels.

Para defender a escolha do método, volte à pergunta inicial. A localização de mudanças em duas capturas alinhadas pode ser obtida diretamente pela comparação de cores. No anúncio, a marcação indica onde apareceram os efeitos da troca da quantidade de 1 para 5.

## Coordenadas e representação gráfica · 1 minuto e 15 segundos

Na vista **Máscara**, branco representa os pixels aceitos. Em **Resultado anotado**, esses pontos recebem uma camada rosa de 38% de opacidade. Ao redor de cada grupo há um retângulo numerado. Abra **Coordenadas das regiões** para relacionar os números à posição na imagem.

A origem fica no canto superior esquerdo. Em uma caixa `(10, 20, 30, 45)`, a largura é 20 e a altura é 25, pois os limites finais são exclusivos. A caixa inclui as colunas 10 a 29 e as linhas 20 a 44. Se uma imagem de 880 pixels de largura aparecer com 440 pixels, uma coordenada horizontal de 100 aparecerá a 50 pixels do canto da imagem exibida. Captura e anotações usam a mesma redução, com proporção preservada.

## Evidência de qualidade e desempenho · 2 minutos

Explique o que é contado antes de dar os percentuais. Há oito pares, sete regiões realmente alteradas e dois controles sem mudanças. Uma caixa prevista acerta quando sua interseção sobre união (IoU) com uma caixa de referência chega a 0,50. Cada caixa participa de até um par.

O resultado padrão foi **cinco acertos, dois alvos perdidos e zero caixas extras**. Isso dá precisão de 5/5, revocação de 5/7 e F1 de 10/12, ou aproximadamente 0,833. Os controles permaneceram sem alerta. Nos cinco casos de reserva, o detector encontrou três das cinco mudanças, com F1 de 0,75. Todas as imagens pertencem à mesma página e ao mesmo navegador, o que limita a generalização.

A mediana de processamento foi aproximadamente **152,7 ms** e o p95 foi **434,2 ms** em 56 execuções, após um aquecimento por par. Esse tempo cobre o motor em memória, do preparo até a anotação. O tempo exibido na apresentação pode variar conforme a máquina e a carga do sistema.

## Evolução e limites · 1 minuto e 30 segundos

Aponte os marcos no histórico Git: planejar o caso de uso, construir e testar o motor, integrar a interface e registrar os resultados. Explique duas decisões visíveis no código. O fechamento conecta trechos de um mesmo elemento, mas pode unir mudanças próximas. A área mínima reduz alertas de pontos isolados, mas também filtrou o pequeno indicador do caso 06. Para verificar uma alteração de página inteira, seria preciso investigar o alinhamento das capturas antes de interpretar dezenas de marcações.

## Autoria e fechamento · 45 segundos

Identifique o apoio efetivo do OpenAI Codex no código, nos testes, nas capturas e na documentação. Descreva em primeira pessoa somente as ações que você realizou e que consegue demonstrar. Se já fez o exercício pessoal abaixo, mostre o novo par, o gabarito anotado antes da análise, o resultado e o commit. Encerre voltando às duas mudanças iniciais e ao motivo de uma inspeção humana ainda ser necessária.

## Demonstração sugerida · 3 minutos

1. Selecione os prints de antes e depois do anúncio nos campos **Referência** e **Captura atual**.
2. Execute a comparação com **limiar 24** e **área mínima de 40**. Mostre as 13 regiões e os 67.247 pixels. O slide registra 969,3 ms na execução da equipe.
3. Alterne entre **Lado a lado**, **Máscara** e **Resultado anotado**. Mostre a troca do banner e as alterações na coluna de compra.
4. Mantendo o limiar em 24, aumente a área mínima para **500** e execute de novo. Com o mesmo par, restam cinco regiões.

## Perguntas para ensaio

**Por que duas imagens com a mesma resolução podem gerar muitas caixas?** A comparação ocorre pixel a pixel. Uma tela rolada, uma fonte diferente ou o conteúdo deslocado altera a posição das bordas. O tamanho em comum permite a operação matricial, mas o detector depende também de enquadramento, rolagem e zoom correspondentes.

**O que significa IoU 0,50?** A área comum às duas caixas ocupa metade da área que elas cobrem juntas. Por exemplo, duas caixas de área 150 com interseção de 100 têm união de 200 e IoU de 0,50. Essa caixa se qualifica para o pareamento.

**Como a precisão chega a 100% com dois erros?** Os cinco alertas emitidos corresponderam a regiões anotadas. As duas mudanças perdidas diminuíram a revocação. O F1 combina ambas as medidas pela média harmônica. Pelas contagens, F1 = 2VP/(2VP + FP + FN) = 10/12.

**É sempre melhor baixar o limiar e a área?** O limiar baixo admite pequenas variações de cor, inclusive as causadas por compressão ou antialiasing. A área pequena preserva indicadores como o do rodapé e também pode aceitar ruído isolado. A escolha depende do tamanho e contraste das mudanças relevantes e deve ser avaliada em novos pares.

**De onde veio a verdade de referência?** Do retângulo do elemento HTML que o roteiro modificou, medido pelo navegador antes da inferência. Por isso é possível avaliar uma falha mesmo quando a máscara prevista fica toda preta.

## Exercício pessoal antes da entrega

1. Faça duas capturas da mesma janela, com o mesmo tamanho e zoom. Entre as capturas, altere um detalhe visível, como uma palavra num editor de texto.
2. Anote onde espera ver a mudança. Selecione os arquivos nos campos **Referência** e **Captura atual** e clique em **Analisar capturas**.
3. Compare a caixa e a máscara com a sua previsão e registre o resultado. Repita mudando um parâmetro por vez.
