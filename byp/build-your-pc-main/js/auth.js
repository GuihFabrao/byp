// ============================================================
//  BYP — auth.js
//  Responsável por: login, cadastro, logout, menu dinâmico
//  e validação de senha forte em tempo real
//  Integrado com API real via api.js
// ============================================================


// ── FUNÇÕES BASE ─────────────────────────────────────────────

/**
 * Faz logout e limpa dados locais
 */
function fazerLogout() {
  api.logout()
  localStorage.removeItem('byp_usuario')
  navegarComTransicao('../html/index.html')
}

/**
 * Retorna o usuário armazenado em cache
 */
function getUsuario() {
  if (api.isAuthenticated()) {
    const usuarioJSON = localStorage.getItem('byp_usuario')
    return usuarioJSON ? JSON.parse(usuarioJSON) : null
  }
  return null
}


// ── MENU DINÂMICO (só roda na index.html) ───────────────────

async function atualizarMenu() {
  const menuGuest = document.getElementById('menu-guest')
  const menuUser = document.getElementById('menu-user')

  if (!menuGuest || !menuUser) return

  try {
    // Se não tiver token, mostra menu guest
    if (!api.isAuthenticated()) {
      menuGuest.style.display = 'flex'
      menuUser.style.display = 'none'
      return
    }

    // Tenta obter dados do usuário
    const usuario = await api.obterUsuarioAtual()
    
    menuGuest.style.display = 'none'
    menuUser.style.display = 'flex'

    // Exibe o nome do usuário
    const nomeEl = document.getElementById('user-nome')
    if (nomeEl && usuario) {
      nomeEl.textContent = usuario.nome || usuario.email
    }

    // Armazena em cache para uso rápido
    localStorage.setItem('byp_usuario', JSON.stringify(usuario))
  } catch (error) {
    console.error('Erro ao atualizar menu:', error)
    // Se falhar, limpa a autenticação
    api.logout()
    menuGuest.style.display = 'flex'
    menuUser.style.display = 'none'
  }
}


// ── FORMULÁRIO DE LOGIN ──────────────────────────────────────
const loginForm = document.querySelector('.login-form')

if (loginForm) {
  loginForm.addEventListener('submit', async function (e) {
    e.preventDefault()

    const email = document.getElementById('email').value
    const senha = document.getElementById('password').value
    const submitBtn = this.querySelector('button[type="submit"], button:not([type])')

    if (senha.length < 8) {
      alert('A senha deve ter no mínimo 8 caracteres.')
      return
    }

    try {
      submitBtn.disabled = true
      submitBtn.textContent = 'Entrando...'

      // Faz login via API
      const response = await api.login(email, senha)

      // Armazena dados do usuário em cache
      if (response.usuario) {
        localStorage.setItem('byp_usuario', JSON.stringify(response.usuario))
      }

      console.log('Login realizado com sucesso!')
      window.location.href = '../html/index.html'
    } catch (error) {
      alert('Erro ao fazer login: ' + error.message)
      submitBtn.disabled = false
      submitBtn.textContent = 'Entrar'
    }
  })
}

// ── RECUPERAÇÃO E REDEFINIÇÃO DE SENHA ───────────────────────
const recoveryForm = document.querySelector('.reset-password-form')
const newPasswordForm = document.querySelector('.new-password-form')

if (recoveryForm && newPasswordForm) {
  const recoveryMessage = document.getElementById('recovery-message')
  const tokenPanel = document.getElementById('recovery-token-panel')
  const tokenOutput = document.getElementById('recovery-token')
  const tokenInput = document.getElementById('recovery-token-input')

  recoveryForm.addEventListener('submit', async function (e) {
    e.preventDefault()

    const submitBtn = this.querySelector('button[type="submit"]')
    submitBtn.disabled = true
    submitBtn.textContent = 'Enviando solicitação...'
    recoveryMessage.textContent = ''
    recoveryMessage.classList.remove('erro')

    try {
      const response = await api.solicitarRecuperacao(
        document.getElementById('recovery-email').value
      )

      tokenOutput.hidden = !response?.token
      tokenOutput.textContent = response?.token || ''
      tokenInput.value = response?.token || ''
      document.getElementById('recovery-token-label').textContent = response?.token
        ? 'Token para desenvolvimento:'
        : 'Se o e-mail existir, o token será enviado para ele.'
      tokenPanel.hidden = false
      newPasswordForm.hidden = false
      recoveryMessage.textContent = response?.mensagem || 'Confira seu e-mail para continuar.'
    } catch (error) {
      recoveryMessage.textContent = `Não foi possível solicitar a recuperação: ${error.message}`
      recoveryMessage.classList.add('erro')
    } finally {
      submitBtn.disabled = false
      submitBtn.textContent = 'Solicitar recuperação'
    }
  })

  newPasswordForm.addEventListener('submit', async function (e) {
    e.preventDefault()

    const novaSenha = document.getElementById('new-password').value
    const confirmaSenha = document.getElementById('confirm-new-password').value
    const submitBtn = this.querySelector('button[type="submit"]')

    if (novaSenha !== confirmaSenha) {
      recoveryMessage.textContent = 'As senhas não coincidem.'
      recoveryMessage.classList.add('erro')
      return
    }

    submitBtn.disabled = true
    submitBtn.textContent = 'Redefinindo...'
    recoveryMessage.textContent = ''
    recoveryMessage.classList.remove('erro')

    try {
      const response = await api.redefinirSenha(tokenInput.value, novaSenha)
      recoveryMessage.textContent = response.detail || 'Senha redefinida com sucesso.'
      recoveryForm.hidden = true
      newPasswordForm.hidden = true
      tokenPanel.hidden = true
      window.setTimeout(() => {
        window.location.href = 'login.html'
      }, 1500)
    } catch (error) {
      recoveryMessage.textContent = `Não foi possível redefinir a senha: ${error.message}`
      recoveryMessage.classList.add('erro')
      submitBtn.disabled = false
      submitBtn.textContent = 'Redefinir senha'
    }
  })
}

// ── FORMULÁRIO DE CADASTRO (COM SENHA FORTE LIVE) ────────────
const cadastroForm = document.querySelector('.cadastro-form');

if (cadastroForm) {
  const campoSenha = document.getElementById('password');
  const reqMaiuscula = document.getElementById('req-maiuscula');
  const reqNumero = document.getElementById('req-numero');
  const reqEspecial = document.getElementById('req-especial');

  // 1. ESCUTA EM TEMPO REAL: Se os elementos existirem na página, ativa a validação visual
  if (campoSenha && reqMaiuscula && reqNumero && reqEspecial) {
    campoSenha.addEventListener('input', function() {
      const senha = campoSenha.value;

      // Testes baseados em Expressões Regulares (Regex)
      const temMaiuscula = /[A-Z]/.test(senha);
      const temNumero = /[0-9]/.test(senha);
      const temEspecial = /[!@#$%^&*(),.?":{}|<>]/.test(senha);

      // Atualiza as cores e ícones na caixinha embaixo do input
      atualizarIconeRequisito(reqMaiuscula, temMaiuscula);
      atualizarIconeRequisito(reqNumero, temNumero);
      atualizarIconeRequisito(reqEspecial, temEspecial);
    });
  }

  function mostrarAlerta(mensagem) {
    // Injeta o texto do aviso na caixinha
    document.getElementById('modal-alerta-mensagem').textContent = mensagem;
    // Abre o modal adicionando a classe 'ativo'
    document.getElementById('modal-alerta').classList.add('ativo');
  }

  function fecharAlerta() {
      // Fecha o modal removendo a classe
      document.getElementById('modal-alerta').classList.remove('ativo');
  }

  // Função interna auxiliar para trocar as classes de estilo e os ícones
  function atualizarIconeRequisito(elemento, condicaoSatisfeita) {
    const icone = elemento.querySelector('i');
    if (condicaoSatisfeita) {
      elemento.classList.remove('invalido');
      elemento.classList.add('valido');
      if (icone) icone.className = 'fa-solid fa-circle-check'; // Check verde
    } else {
      elemento.classList.remove('valido');
      elemento.classList.add('invalido');
      if (icone) icone.className = 'fa-solid fa-circle-xmark'; // X vermelho
    }
  }

  // 2. BLINDAGEM DO SUBMIT: Valida tudo rigidamente na hora do clique em Cadastrar
  cadastroForm.addEventListener('submit', async function(e) {
    e.preventDefault();

    const campoNome = document.getElementById('username');
    const campoEmail = document.getElementById('email');
    const campoConfirma = document.getElementById('confirm-password');
    const submitBtn = this.querySelector('button[type="submit"], button:not([type])');

    const nome = campoNome.value;
    const email = campoEmail.value;
    const senha = campoSenha.value;

    // Critérios completos de segurança
    const tamanhoValido = senha.length >= 8;
    const temMaiuscula = /[A-Z]/.test(senha);
    const temNumero = /[0-9]/.test(senha);
    const temEspecial = /[!@#$%^&*(),.?":{}|<>]/.test(senha);

    if (!tamanhoValido) {
      mostrarAlerta('A senha deve ter no mínimo 8 caracteres.');
      return;
    }

    if (!temMaiuscula || !temNumero || !temEspecial) {
      mostrarAlerta('Sua senha está fraca! Garanta pelo menos uma letra maiúscula, um número e um caractere especial.');
      return;
    }

    if (senha !== campoConfirma.value) {
      mostrarAlerta('As senhas não coincidem!');
      return;
    }

    try {
      submitBtn.disabled = true;
      submitBtn.textContent = 'Cadastrando...';

      // Faz cadastro via API
      const usuario = await api.cadastro(nome, email, senha);

      // Armazena dados do usuário em cache
      localStorage.setItem('byp_usuario', JSON.stringify(usuario));

      console.log("Cadastro realizado com sucesso! Redirecionando...");
      window.location.href = '../html/index.html';
    } catch (error) {
      mostrarAlerta('Erro ao cadastrar: ' + error.message);
      submitBtn.disabled = false;
      submitBtn.textContent = 'Cadastrar';
    }
  });
}


// ── TOGGLE DE SENHA (👁) ─────────────────────────────────────

const toggleBtns = document.querySelectorAll('.toggle-password')

toggleBtns.forEach(function(btn) {
  btn.addEventListener('click', function() {
    const input = btn.previousElementSibling

    if (input && input.type === 'password') {
      input.type      = 'text'
      btn.textContent = '👁'
    } else if (input) {
      input.type      = 'password'
      btn.textContent = '👁'
    }
  })
})


// ── PROTEÇÃO DE PÁGINA ──────────────────────────────────────
/**
 * Chama em páginas que requerem autenticação (ex: montagem.html, perfil.html)
 * Redireciona para login se não estiver autenticado
 */
function exigirAutenticacao() {
  if (!api.isAuthenticated()) {
    window.location.href = '../html/login.html'
  }
}


// ── INICIALIZA ───────────────────────────────────────────────
// Atualiza menu se estiver na home
if (document.getElementById('menu-guest') || document.getElementById('menu-user')) {
  atualizarMenu()
}