// ── DADOS E AUTENTICAÇÃO ──────────────────────────────────────────────────
// Bloqueia acesso se não estiver autenticado
exigirAutenticacao();

// ── VARIÁVEIS DE ESTADO ────────────────────────────────────────────────────
var pecas = [];                    // Categorias com componentes da API
var categorias = [];               // Categorias disponíveis
var selecionados = {};             // Componentes selecionados na build atual
var pecaAtiva = null;              // ID da peça com painel aberto
var idBuildAtual = '';             // ID da build atual (UUID do backend)
var nomeBuildAtual = '';           // Nome da build atual
var filtroMarca = "";              // Filtro de marca ativo
var filtroSerie = "";              // Filtro de série ativo
var carregando = true;             // Flag de carregamento inicial


// ── INICIALIZAÇÃO ASSÍNCRONA ──────────────────────────────────────────────
async function inicializarPagina() {
  try {
    carregando = true;
    
    // 1. Carrega as categorias
    categorias = await api.listarCategorias();
    console.log('Categorias carregadas:', categorias);

    // 2. Carrega todos os componentes
    const componentes = await api.listarComponentes();
    console.log('Componentes carregados:', componentes.length);

    // 3. Agrupa componentes por categoria
    pecas = categorias.map(cat => {
      const itens = componentes.filter(c => c.categoria_id === cat.id);
      return {
        id: cat.id,
        categoria: cat.nome,
        opcoes: itens.map(c => ({
          id: c.id,
          nome: c.nome,
          detalhe: c.specs || '',
          preco: parseFloat(c.preco) || 0,
          marca: c.marca || '',
          serie: c.serie || '',
          imagem: c.imagem || ''
        }))
      };
    });

    console.log('Estrutura de peças montada:', pecas);

    // 4. Tenta carregar a build atual se houver
    idBuildAtual = localStorage.getItem('byp_id_build_atual') || '';
    if (idBuildAtual) {
      try {
        const build = await api.obterBuild(idBuildAtual);
        nomeBuildAtual = build.nome;
        
        // Mapeia os itens da build para o formato local
        selecionados = {};
        build.itens.forEach(item => {
          selecionados[item.categoria_id] = {
            id: item.componente_id,
            nome: item.componente.nome,
            detalhe: item.componente.specs || '',
            preco: item.preco_unitario,
            marca: item.componente.marca || '',
            serie: item.componente.serie || '',
            imagem: item.componente.imagem || ''
          };
        });
        
        localStorage.setItem('byp_nome_build_atual', nomeBuildAtual);
        console.log('Build carregada:', nomeBuildAtual);
      } catch (e) {
        console.warn('Build anterior não encontrada, criando nova');
        idBuildAtual = '';
        nomeBuildAtual = '';
      }
    }

    carregando = false;
    renderizar();
    await atualizarCompatibilidade();
    verificarBuildInicial();
  } catch (error) {
    console.error('Erro ao inicializar página:', error);
    alert('Erro ao carregar dados: ' + error.message);
    carregando = false;
  }
} 

// ── RENDERIZAR ESTRUTURA PRINCIPAL ─────────────────────────────────────────
function renderizar() {
  var esq = document.getElementById('lista-pecas')
  var dir = document.getElementById('lista-selecionados')
  esq.replaceChildren()
  dir.replaceChildren()

  for (var i = 0; i < pecas.length; i++) {
    var peca = pecas[i]
    var sel  = selecionados[peca.id]
    var ativa = pecaAtiva == peca.id ? ' ativa' : ''

    var linhaPeca = document.createElement('div')
    linhaPeca.className = 'peca-row' + ativa
    linhaPeca.setAttribute('role', 'button')
    linhaPeca.tabIndex = 0
    linhaPeca.addEventListener('click', function(id) {
      return function() { abrirPainel(id) }
    }(peca.id))
    linhaPeca.addEventListener('keydown', function(id) {
      return function(event) {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          abrirPainel(id)
        }
      }
    }(peca.id))

    var infoPeca = document.createElement('div')
    infoPeca.className = 'peca-info'
    var categoriaPeca = document.createElement('span')
    categoriaPeca.className = 'peca-categoria'
    categoriaPeca.textContent = peca.categoria
    var nomePeca = document.createElement('span')
    nomePeca.className = 'peca-nome'
    nomePeca.textContent = sel ? sel.nome : peca.categoria
    infoPeca.append(categoriaPeca, nomePeca)
    var iconePeca = document.createElement('i')
    iconePeca.className = 'fa-solid fa-chevron-right peca-row-icon'
    linhaPeca.append(infoPeca, iconePeca)
    esq.appendChild(linhaPeca)

    var linhaSelecionada = document.createElement('div')
    linhaSelecionada.className = 'selecionado-row' + (sel ? ' preenchido' : '')
    var infoSelecionado = document.createElement('div')
    infoSelecionado.className = 'sel-info'
    var categoriaSelecionada = document.createElement('span')
    categoriaSelecionada.className = 'sel-categoria'
    categoriaSelecionada.textContent = peca.categoria
    var nomeSelecionado = document.createElement('span')
    nomeSelecionado.className = 'sel-nome'
    nomeSelecionado.textContent = sel ? sel.nome : '—'
    infoSelecionado.append(categoriaSelecionada, nomeSelecionado)

    var acoesSelecionado = document.createElement('div')
    acoesSelecionado.className = 'sel-direita'
    if (sel) {
      var precoSelecionado = document.createElement('span')
      precoSelecionado.className = 'sel-preco'
      precoSelecionado.textContent = 'R$ ' + sel.preco.toLocaleString('pt-BR')
      var botaoRemover = document.createElement('button')
      botaoRemover.className = 'sel-remover'
      botaoRemover.title = 'Remover'
      botaoRemover.type = 'button'
      botaoRemover.addEventListener('click', function(id) {
        return function() { remover(id) }
      }(peca.id))
      var iconeRemover = document.createElement('i')
      iconeRemover.className = 'fa-solid fa-xmark'
      botaoRemover.appendChild(iconeRemover)
      acoesSelecionado.append(precoSelecionado, botaoRemover)
    }

    linhaSelecionada.append(infoSelecionado, acoesSelecionado)
    dir.appendChild(linhaSelecionada)
  }

  calcularTotal()
}

// ── PAINEL DE SELEÇÃO ──────────────────────────────────────────────────────
function abrirPainel(id) {
    if (pecaAtiva == id) {
        fecharPainel();
        return;
    }

    pecaAtiva = id;
    filtroMarca = "";
    filtroSerie = "";

    var peca = getPeca(id);

    document.getElementById('painel-titulo').textContent = peca.categoria;
    document.getElementById('busca-input').value = '';
    
    renderizarOpcoes(peca.opcoes);

    document.getElementById('painel').classList.add('aberto');
    document.getElementById('overlay').classList.add('visivel');

    renderizar();
}

function fecharPainel() {
    pecaAtiva = null;
    document.getElementById('painel').classList.remove('aberto');
    document.getElementById('overlay').classList.remove('visivel');
    
    const containerPreview = document.getElementById('preview-lateral-container');
    if (containerPreview) containerPreview.style.display = 'none';
    
    renderizar();
}

function renderizarOpcoes(opcoes) {
  var lista = document.getElementById('painel-lista');
  var containerFiltros = document.getElementById('painel-filtros');
  lista.replaceChildren()
  containerFiltros.replaceChildren()
  
  const marcasExistentes = [...new Set(opcoes.map(o => o.marca).filter(m => m))];

  marcasExistentes.forEach(function(marca) {
    var botaoFiltro = document.createElement('button')
    botaoFiltro.className = 'btn-filtro' + (filtroMarca === marca ? ' ativo' : '')
    botaoFiltro.type = 'button'
    botaoFiltro.textContent = marca
    botaoFiltro.addEventListener('click', function() { setFiltroMarca(marca) })
    containerFiltros.appendChild(botaoFiltro)
  })

  var busca = document.getElementById('busca-input').value.toLowerCase();
  
  let filtradas = opcoes.filter(op => {
      const bateMarca = filtroMarca === "" || op.marca === filtroMarca;
      const bateBusca = op.nome.toLowerCase().includes(busca);
      return bateMarca && bateBusca;
  });

  if (filtradas.length == 0) {
      var mensagemVazia = document.createElement('p')
      mensagemVazia.className = 'lista-vazia'
      mensagemVazia.textContent = 'Nenhum resultado encontrado.'
      lista.appendChild(mensagemVazia)
      return;
  }

  filtradas.forEach(op => {
      var sel = selecionados[pecaAtiva];
      var isSel = sel && sel.id == op.id;
      var cartao = document.createElement('div')
      cartao.className = 'opcao-card' + (isSel ? ' selecionada' : '')
      cartao.setAttribute('role', 'button')
      cartao.tabIndex = 0
      cartao.addEventListener('click', function() { selecionar(op) })
      cartao.addEventListener('keydown', function(event) {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          selecionar(op)
        }
      })
      cartao.addEventListener('mouseenter', function() {
        atualizarPreviewGrande(op.imagem, op.nome)
      })

      var infoOpcao = document.createElement('div')
      infoOpcao.className = 'opcao-info'
      var nomeOpcao = document.createElement('span')
      nomeOpcao.className = 'opcao-nome'
      nomeOpcao.textContent = op.nome
      var detalheOpcao = document.createElement('span')
      detalheOpcao.className = 'opcao-detalhe'
      detalheOpcao.textContent = op.detalhe
      infoOpcao.append(nomeOpcao, detalheOpcao)

      var precoOpcao = document.createElement('div')
      precoOpcao.className = 'opcao-preco'
      precoOpcao.appendChild(document.createTextNode('R$ ' + op.preco.toLocaleString('pt-BR')))
      var iconeSelecao = document.createElement('i')
      iconeSelecao.className = 'fa-solid fa-check opcao-check'
      precoOpcao.appendChild(iconeSelecao)
      cartao.append(infoOpcao, precoOpcao)
      lista.appendChild(cartao)
  });
}

// ── FUNÇÕES DE CONTROLE DE UI ──────────────────────────────
function setFiltroMarca(marca) {
    filtroMarca = (filtroMarca === marca) ? "" : marca;
    var peca = getPeca(pecaAtiva);
    renderizarOpcoes(peca.opcoes);
}

function atualizarPreviewGrande(url, nome) {
    const container = document.getElementById('preview-lateral-container');
    const img = document.getElementById('img-preview-grande');
    const txt = document.getElementById('preview-nome-grande');

    if (url && url !== "undefined" && url !== "") {
        img.src = url;
        if (txt) txt.textContent = nome;
        container.style.display = 'flex';
    } else {
        container.style.display = 'none';
    }
}

function filtrarOpcoes() {
    var peca = getPeca(pecaAtiva);
    renderizarOpcoes(peca.opcoes);
}

// ── AÇÕES DE SELEÇÃO INTERNA ───────────────────────────────────────────────
async function selecionar(opcao) {
  if (!idBuildAtual) {
    mostrarToast('Inicie uma build antes de selecionar componentes', true);
    return;
  }

  try {
    // Chama a API para selecionar o componente
    await api.selecionarComponente(idBuildAtual, pecaAtiva, opcao.id);
    
    // Atualiza o estado local
    selecionados[pecaAtiva] = { 
      id: opcao.id,
      nome: opcao.nome,
      preco: opcao.preco,
      detalhe: opcao.detalhe,
      marca: opcao.marca,
      serie: opcao.serie,
      imagem: opcao.imagem,
    };
    
    var peca = getPeca(pecaAtiva);
    renderizarOpcoes(peca.opcoes);
    renderizar();
    await atualizarCompatibilidade();
    mostrarToast('Componente selecionado!');
  } catch (error) {
    mostrarToast('Erro ao selecionar componente: ' + error.message, true);
  }
}

async function remover(categoriaId) {
  if (!idBuildAtual) {
    mostrarToast('Nenhuma build em edição', true);
    return;
  }

  try {
    // Chama a API para remover o componente
    await api.removerComponenteDaBuild(idBuildAtual, categoriaId);
    
    // Atualiza o estado local
    delete selecionados[categoriaId];
    
    if (pecaAtiva == categoriaId) {
      var peca = getPeca(categoriaId);
      renderizarOpcoes(peca.opcoes);
    }
    
    renderizar();
    await atualizarCompatibilidade();
    mostrarToast('Componente removido!');
  } catch (error) {
    mostrarToast('Erro ao remover componente: ' + error.message, true);
  }
}

// ── LOGICA DO MODAL CUSTOMIZADO NEON (NOVA BUILD) ──────────────────────────
async function novaBuild() {
  // Limpa o campo do input do modal customizado antes de abrir
  document.getElementById('input-nome-build').value = '';
  
  // Abre o modal removendo o bloqueio de display
  document.getElementById('modal-nome-build').classList.add('aberto');
  
  // Foca automaticamente no campo de texto
  setTimeout(function() {
    document.getElementById('input-nome-build').focus();
  }, 300);
}

async function confirmarNovaBuild() {
  var nome = document.getElementById('input-nome-build').value.trim();
  
  if (nome === "") {
    mostrarToast("A build precisa de um nome válido!", true);
    return;
  }

  try {
    // Cria a build via API
    const buildCriada = await api.criarBuild(nome);
    
    // Atualiza o estado local
    idBuildAtual = buildCriada.id;
    nomeBuildAtual = buildCriada.nome;
    selecionados = {};

    // Armazena em cache
    localStorage.setItem('byp_id_build_atual', idBuildAtual);
    localStorage.setItem('byp_nome_build_atual', nomeBuildAtual);

    // Fecha o painel, esconde o modal e atualiza a UI
    fecharModalCustomizado();
    fecharPainel();
    renderizar();
    await atualizarCompatibilidade();
    mostrarToast('Build "' + nomeBuildAtual + '" criada!');
  } catch (error) {
    mostrarToast('Erro ao criar build: ' + error.message, true);
  }
}

function fecharModalCustomizado() {
  document.getElementById('modal-nome-build').classList.remove('aberto');
}

// ── LOGICA DE SALVAMENTO NO HISTÓRICO ──────────────────────────────────────
async function salvarBuild() {
  var totalPecas = Object.keys(selecionados).length;
  if (totalPecas == 0) {
    mostrarToast('Selecione ao menos uma peça antes de salvar.', true);
    return;
  }

  // UX Guard: se burlar a entrada sem nome, o modal reabre forçadamente
  if (!idBuildAtual) {
    novaBuild();
    return;
  }

  try {
    // Atualiza a build via API (tudo já foi salvo ao selecionar componentes)
    // Aqui apenas confirmamos o salvamento
    const buildAtualizada = await api.obterBuild(idBuildAtual);
    
    mostrarToast('Build "' + nomeBuildAtual + '" salva com sucesso!');
  } catch (error) {
    mostrarToast('Erro ao salvar build: ' + error.message, true);
  }
}

// ── UTILITÁRIOS E AUXILIARES ───────────────────────────────────────────────
function calcularTotal() {
  var total = 0
  for (var id in selecionados) { total += selecionados[id].preco }
  document.getElementById('total-geral').textContent = 'R$ ' + total.toLocaleString('pt-BR')
}

function renderizarCompatibilidade(resultado) {
  var painel = document.getElementById('status-compatibilidade')
  painel.replaceChildren()
  painel.className = 'compatibilidade'

  var titulo = document.createElement('h2')
  titulo.textContent = 'Compatibilidade'
  painel.appendChild(titulo)

  var mensagem = document.createElement('p')
  if (resultado.incompatibilidades.length) {
    painel.classList.add('incompativel')
    mensagem.textContent = 'Há incompatibilidades confirmadas nesta configuração.'
  } else if (resultado.avisos.length) {
    painel.classList.add('atencao')
    mensagem.textContent = 'A configuração tem recomendações de atenção.'
  } else if (resultado.pendencias.length) {
    painel.classList.add('atencao')
    mensagem.textContent = 'Verificação parcial: faltam dados técnicos.'
  } else if (resultado.verificacoes.length) {
    mensagem.textContent = 'Sem incompatibilidades nas verificações realizadas.'
  } else {
    mensagem.textContent = 'Adicione componentes compatíveis para iniciar a verificação.'
  }
  painel.appendChild(mensagem)

  var grupos = [
    ['Incompatibilidades', resultado.incompatibilidades],
    ['Recomendações', resultado.avisos],
    ['Dados pendentes', resultado.pendencias],
    ['Verificações concluídas', resultado.verificacoes],
  ]
  grupos.forEach(function(grupo) {
    if (!grupo[1].length) return
    var lista = document.createElement('ul')
    grupo[1].forEach(function(item) {
      var linha = document.createElement('li')
      linha.textContent = item
      lista.appendChild(linha)
    })
    painel.appendChild(lista)
  })
}

async function atualizarCompatibilidade() {
  var painel = document.getElementById('status-compatibilidade')
  if (!idBuildAtual) {
    renderizarCompatibilidade({
      incompatibilidades: [],
      avisos: [],
      pendencias: [],
      verificacoes: [],
    })
    return
  }

  painel.textContent = 'Verificando compatibilidade...'
  try {
    renderizarCompatibilidade(
      await api.obterCompatibilidadeBuild(idBuildAtual)
    )
  } catch (error) {
    console.error('Erro ao verificar compatibilidade:', error)
    painel.className = 'compatibilidade atencao'
    painel.textContent = 'Não foi possível verificar a compatibilidade: ' + error.message
  }
}

// Retorna o objeto da categoria filtrando pelo ID
function getPeca(id) {
  for (var i = 0; i < pecas.length; i++) {
    if (pecas[i].id == id) return pecas[i]
  }
  return null
}

function mostrarToast(msg, erro) {
  var t = document.getElementById('toast')
  t.textContent = msg
  t.className = 'toast visivel'
  if (erro) t.style.background = '#ff4d4d'
  else t.style.background = '#00ffae'
  setTimeout(function() { t.className = 'toast' }, 3000)
}

// ── CHECAGEM AUTOMÁTICA DE UX AO CARREGAR ──────────────────────────────────
function verificarBuildInicial() {
  // Se veio direto da home sem uma build em andamento, abre o modal na hora
  if (!nomeBuildAtual || nomeBuildAtual.trim() === "") {
    novaBuild();
  } else {
    // Se o LocalStorage já possuía rascunho ativo, carrega e exibe o Toast informativo
    mostrarToast('Editando: ' + nomeBuildAtual);
  }
}

// ── INICIALIZAÇÃO ──────────────────────────────────────────────────────────
// Executa a inicialização assíncrona quando a página carrega
inicializarPagina();