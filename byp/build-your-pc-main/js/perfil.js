let usuarioAtual = null

function exibirUsuario(usuario) {
  usuarioAtual = usuario
  document.getElementById('exibe-nome').textContent = usuario.nome
  document.getElementById('exibe-email').textContent = usuario.email
  document.getElementById('exibe-usuario').textContent = usuario.id
  document.getElementById('input-nome').value = usuario.nome
  document.getElementById('input-email').value = usuario.email
  localStorage.setItem('byp_usuario', JSON.stringify(usuario))
}

async function carregarPerfil() {
  if (!api.isAuthenticated()) {
    window.location.href = 'login.html'
    return
  }

  try {
    exibirUsuario(await api.obterUsuarioAtual())
  } catch (error) {
    console.error('Erro ao carregar perfil:', error)
    if (error.status === 401 || error.status === 403) {
      api.logout()
      localStorage.removeItem('byp_usuario')
      window.location.href = 'login.html'
      return
    }
    mostrarToast('Não foi possível carregar o perfil: ' + error.message, true)
  }
}

function ativarEdicao() {
  if (!usuarioAtual) {
    mostrarToast('Aguarde o carregamento do perfil.', true)
    return
  }
  document.getElementById('card-info').classList.add('editando')
}

function cancelarEdicao() {
  if (usuarioAtual) exibirUsuario(usuarioAtual)
  document.getElementById('card-info').classList.remove('editando')
}

async function salvarInfo() {
  const nome = document.getElementById('input-nome').value.trim()
  const email = document.getElementById('input-email').value.trim()
  const inputNome = document.getElementById('input-nome')
  const inputEmail = document.getElementById('input-email')

  inputNome.value = nome
  inputEmail.value = email
  if (!inputNome.reportValidity() || !inputEmail.reportValidity()) return

  const botao = document.querySelector('.btn-salvar')
  botao.disabled = true
  botao.textContent = 'Salvando...'

  try {
    exibirUsuario(await api.atualizarMeuPerfil({ nome, email }))
    document.getElementById('card-info').classList.remove('editando')
    mostrarToast('Informações salvas com sucesso!')
  } catch (error) {
    mostrarToast('Não foi possível salvar as informações: ' + error.message, true)
  } finally {
    botao.disabled = false
    botao.textContent = 'Salvar'
  }
}

function verSenha(id, btn) {
  const input = document.getElementById(id)
  const icone = btn.querySelector('i')
  const mostrar = input.type === 'password'

  input.type = mostrar ? 'text' : 'password'
  icone.classList.toggle('fa-eye', !mostrar)
  icone.classList.toggle('fa-eye-slash', mostrar)
}

async function alterarSenha() {
  const atual = document.getElementById('senha-atual').value
  const nova = document.getElementById('senha-nova').value
  const confirma = document.getElementById('senha-confirma').value
  const botao = document.getElementById('btn-alterar-senha')

  if (!atual || !nova || !confirma) {
    mostrarToast('Preencha todos os campos.', true)
    return
  }

  if (nova.length < 8) {
    mostrarToast('A nova senha deve ter no mínimo 8 caracteres.', true)
    return
  }

  if (nova !== confirma) {
    mostrarToast('As senhas não coincidem.', true)
    return
  }

  botao.disabled = true
  botao.textContent = 'Alterando...'
  try {
    await api.alterarMinhaSenha(atual, nova)
    document.getElementById('senha-atual').value = ''
    document.getElementById('senha-nova').value = ''
    document.getElementById('senha-confirma').value = ''
    mostrarToast('Senha alterada com sucesso!')
  } catch (error) {
    mostrarToast('Não foi possível alterar a senha: ' + error.message, true)
  } finally {
    botao.disabled = false
    botao.innerHTML = '<i class="fa-solid fa-lock"></i> Alterar Senha'
  }
}

function sair() {
  api.logout()
  localStorage.removeItem('byp_usuario')
  window.location.href = 'login.html'
}

function mostrarToast(mensagem, erro = false) {
  const toast = document.getElementById('toast')
  toast.textContent = mensagem
  toast.className = erro ? 'toast visivel erro' : 'toast visivel'
  window.setTimeout(function() {
    toast.className = 'toast'
  }, 3000)
}

carregarPerfil()