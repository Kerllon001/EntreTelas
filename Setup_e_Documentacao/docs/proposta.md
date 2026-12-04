# EntreTelas

Projeto de Computação Gráfica de **Luis Fernando Correa Teixeira**, **Kerllon Leonardo Costa Pinto** e **Thiago Souza Lima e Lima**.

Uma pessoa que testa uma interface precisa conferir se uma atualização alterou a aparência de algum componente. A tarefa do EntreTelas é localizar diferenças em duas capturas da mesma tela, com dimensões, rolagem e zoom iguais. Uma pessoa decide se a mudança era esperada.

O protótipo usa um método clássico de visão computacional. Compara cores, transforma a diferença em uma máscara e agrupa pixels próximos. A saída esperada é uma imagem anotada e uma lista de regiões em coordenadas da captura. O processamento ocorre no computador do usuário.

O teste planejado usa uma interface de estoque fictícia, capturada antes e depois de alterações conhecidas. As caixas dos componentes alterados servem de referência independente para avaliar o detector. Também entram no teste um par sem alteração e mudanças de difícil detecção.

O trabalho se organiza em quatro marcos verificáveis no histórico Git: proposta, motor de visão, interface com dados de demonstração e avaliação final. O README registra a equipe, o apoio de IA e o teste manual apresentado.
