/* A interface mantém originais e parâmetros locais. Cada análise usa um par completo. */
const elemento = id => document.getElementById(id);
const fontes = { referencia: null, atual: null };
const nomes = { referencia: 'nome-ref', atual: 'nome-atual' };
const modos = [...document.querySelectorAll('[data-modo]')];
const inteiro = new Intl.NumberFormat('pt-BR');
const decimal = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });
let resultado = null;
let modo = 'anotada';
let versao = 0;
let ocupado = false;

function mostrarErro(mensagem) {
  elemento('erro').textContent = mensagem;
  elemento('erro').hidden = !mensagem;
}

function limparResultado(mensagem) {
  versao++;
  resultado = null;
  ocupado = false;
  elemento('analisar').disabled = false;
  elemento('mensagem').textContent = mensagem;
  elemento('qtd').textContent = '—';
  elemento('pixels').textContent = '—';
  elemento('tempo').textContent = '—';
  elemento('dimensoes').hidden = true;
  elemento('detalhes').hidden = true;
  elemento('regioes').replaceChildren();
  mostrarErro('');
  desenhar();
}

function desenhar() {
  const palco = elemento('palco');
  palco.replaceChildren();
  palco.classList.toggle('duplo', Boolean(resultado) && modo === 'originais');
  modos.forEach(botao => {
    botao.disabled = !resultado;
    botao.setAttribute('aria-pressed', String(botao.dataset.modo === modo));
  });
  if (!resultado) {
    const vazio = document.createElement('p');
    vazio.className = 'vazio';
    vazio.textContent = ocupado ? 'Processando as imagens…' : 'Execute a análise para visualizar as imagens.';
    palco.append(vazio);
    elemento('legenda').textContent = '';
    return;
  }
  if (modo === 'originais') {
    for (const [chave, titulo] of [['referencia', 'Referência'], ['atual', 'Captura atual']]) {
      const figura = document.createElement('figure');
      const rotulo = document.createElement('figcaption');
      const imagem = document.createElement('img');
      rotulo.textContent = titulo;
      imagem.src = fontes[chave].url;
      imagem.alt = `${titulo} · ${fontes[chave].nome}`;
      figura.append(rotulo, imagem);
      palco.append(figura);
    }
    elemento('legenda').textContent = 'As duas capturas usam a mesma escala de exibição.';
  } else {
    const imagem = document.createElement('img');
    const anotada = modo === 'anotada';
    imagem.src = resultado[modo];
    imagem.alt = anotada ? `Captura atual com ${resultado.caixas.length} regiões destacadas` : 'Máscara binária das diferenças detectadas';
    palco.append(imagem);
    elemento('legenda').textContent = anotada
      ? 'A camada rosa marca os pixels alterados. Os números identificam as regiões na tabela.'
      : 'Branco indica os pixels alterados nas regiões aceitas. Preto indica o restante da imagem.';
  }
}

function preencherResultado(dados) {
  resultado = dados;
  const quantidade = dados.caixas.length;
  elemento('mensagem').textContent = quantidade
    ? 'Comparação concluída.' : 'Nenhuma região atingiu os limites escolhidos.';
  elemento('qtd').textContent = inteiro.format(quantidade);
  elemento('pixels').textContent = inteiro.format(dados.pixels_alterados);
  elemento('tempo').textContent = `${decimal.format(dados.tempo_ms)} ms`;
  elemento('dimensoes').textContent = `${dados.largura} × ${dados.altura} px`;
  elemento('dimensoes').hidden = false;
  elemento('detalhes').hidden = !quantidade;
  const linhas = document.createDocumentFragment();
  dados.caixas.forEach((caixa, indice) => {
    const linha = document.createElement('tr');
    [indice + 1, ...caixa].forEach(numero => {
      const celula = document.createElement('td');
      celula.textContent = String(numero);
      linha.append(celula);
    });
    linhas.append(linha);
  });
  elemento('regioes').replaceChildren(linhas);
  desenhar();
}

function lerArquivo(arquivo) {
  if (arquivo.size > 32 * 1024 * 1024) throw new Error('Cada arquivo pode ter até 32 MiB.');
  return new Promise((resolve, reject) => {
    const leitor = new FileReader();
    leitor.onload = () => resolve({ nome: arquivo.name, url: leitor.result });
    leitor.onerror = () => reject(new Error('Não foi possível ler o arquivo selecionado.'));
    leitor.readAsDataURL(arquivo);
  });
}

function definirFonte(chave, fonte) {
  fontes[chave] = fonte;
  const rotulo = elemento(nomes[chave]);
  rotulo.textContent = fonte ? fonte.nome : 'Selecionar imagem…';
  rotulo.title = fonte ? fonte.nome : '';
}

async function comparar() {
  if (ocupado) return;
  limparResultado('Preparando a comparação…');
  const atual = versao;
  if (!fontes.referencia || !fontes.atual) {
    elemento('mensagem').textContent = 'Aguardando imagens.';
    mostrarErro('Escolha a referência e a captura atual.');
    return;
  }
  ocupado = true;
  elemento('analisar').disabled = true;
  desenhar();
  try {
    const resposta = await fetch('/api/analisar', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        referencia: fontes.referencia.url.split(',')[1], atual: fontes.atual.url.split(',')[1],
        limiar: Number(elemento('limiar').value), area_minima: Number(elemento('area').value)
      })
    });
    const dados = await resposta.json();
    if (atual !== versao) return;
    if (!resposta.ok) throw new Error(dados.erro || 'O servidor não conseguiu analisar as imagens.');
    preencherResultado(dados);
  } catch (erro) {
    if (atual !== versao) return;
    mostrarErro(erro instanceof TypeError ? 'A conexão com o servidor local falhou. Verifique se o aplicativo está aberto.' : erro.message);
    elemento('mensagem').textContent = 'A comparação não pôde ser concluída.';
  } finally {
    if (atual === versao) {
      ocupado = false;
      elemento('analisar').disabled = false;
      if (!resultado) desenhar();
    }
  }
}

const escolhas = { referencia: 0, atual: 0 };
for (const chave of Object.keys(fontes)) {
  elemento(chave).addEventListener('change', async evento => {
    const escolha = ++escolhas[chave];
    limparResultado('Entradas modificadas. Execute a análise.');
    definirFonte(chave, null);
    const arquivo = evento.target.files[0];
    if (!arquivo) return;
    try {
      const fonte = await lerArquivo(arquivo);
      if (escolha === escolhas[chave]) definirFonte(chave, fonte);
    } catch (erro) {
      if (escolha === escolhas[chave]) mostrarErro(erro.message);
    }
  });
}

modos.forEach(botao => botao.addEventListener('click', () => {
  modo = botao.dataset.modo;
  desenhar();
}));
for (const id of ['limiar', 'area']) {
  elemento(id).addEventListener('input', () => {
    elemento('valor-limiar').value = elemento('limiar').value;
    limparResultado('Parâmetros modificados. Execute a análise.');
  });
}
elemento('formulario').addEventListener('submit', evento => { evento.preventDefault(); comparar(); });
desenhar();
