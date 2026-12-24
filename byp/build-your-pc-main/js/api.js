// ============================================================
//  BYP — api.js
//  Client HTTP centralizado para comunicação com a API
//  Gerencia tokens JWT, requisições autenticadas e tratamento de erros
// ============================================================

class BYPAPI {
  constructor(baseURL = null) {
    const candidates = [
      baseURL,
      window.BYP_API_URL,
      localStorage.getItem('byp_api_url'),
      'http://127.0.0.1:8002',
      'http://localhost:8002',
      'http://127.0.0.1:8001',
      'http://localhost:8001',
      'http://127.0.0.1:8000',
      'http://localhost:8000',
    ].filter(Boolean)

    this.apiCandidates = [...new Set(candidates)]
    this.baseURL = this.apiCandidates[0] || 'http://127.0.0.1:8000'
    this.token = localStorage.getItem('byp_token') || null
  }

  // ── UTILITÁRIOS ──────────────────────────────────────────────

  /**
   * Faz uma requisição genérica com tratamento de erros
   */
  async request(endpoint, options = {}) {
    let lastError = null

    for (const baseURL of this.apiCandidates) {
      const url = `${baseURL}${endpoint}`
      const headers = {
        ...options.headers,
      }

      if (options.body && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json'
      }

      if (this.token) {
        headers['Authorization'] = `Bearer ${this.token}`
      }

      let response
      try {
        response = await fetch(url, {
          ...options,
          headers,
        })
      } catch (error) {
        lastError = error
        console.warn(`[API] Falha em ${url}:`, error.message)
        continue
      }

      this.baseURL = baseURL
      localStorage.setItem('byp_api_url', baseURL)

      if (response.status === 204) {
        return null
      }

      let data = null
      const contentType = response.headers.get('content-type')
      if (contentType && contentType.includes('application/json')) {
        const responseBody = await response.text()
        data = responseBody ? JSON.parse(responseBody) : null
      }

      if (response.status === 401) {
        this.logout()
        const error = new Error('Sessão expirada. Faça login novamente.')
        error.status = response.status
        throw error
      }

      if (!response.ok) {
        const error = new Error(data?.detail || `Erro ${response.status}`)
        error.status = response.status
        throw error
      }

      return data
    }

    console.error(`[API] Erro em ${endpoint}:`, lastError?.message || 'Serviço indisponível')
    throw lastError || new Error('Serviço indisponível no momento.')
  }

  /**
   * Armazena o token JWT
   */
  setToken(token) {
    this.token = token
    localStorage.setItem('byp_token', token)
  }

  /**
   * Remove o token JWT
   */
  clearToken() {
    this.token = null
    localStorage.removeItem('byp_token')
  }

  /**
   * Verifica se usuário está autenticado
   */
  isAuthenticated() {
    return this.token !== null
  }

  // ── AUTENTICAÇÃO ─────────────────────────────────────────────

  /**
   * POST /auth/cadastro
   */
  async cadastro(nome, email, senha) {
    const data = await this.request('/auth/cadastro', {
      method: 'POST',
      body: JSON.stringify({ nome, email, senha }),
    })
    return data
  }

  /**
   * POST /auth/login
   */
  async login(email, senha) {
    const data = await this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, senha }),
    })

    // Armazena o token retornado
    if (data.access_token) {
      this.setToken(data.access_token)
    }

    return data
  }

  /**
   * GET /auth/me
   */
  async obterUsuarioAtual() {
    return this.request('/auth/me')
  }

  /**
   * PATCH /auth/me
   */
  async atualizarMeuPerfil(dados) {
    return this.request('/auth/me', {
      method: 'PATCH',
      body: JSON.stringify(dados),
    })
  }

  /**
   * POST /auth/alterar-senha
   */
  async alterarMinhaSenha(senhaAtual, novaSenha) {
    return this.request('/auth/alterar-senha', {
      method: 'POST',
      body: JSON.stringify({ senha_atual: senhaAtual, nova_senha: novaSenha }),
    })
  }

  /**
   * Logout local (remove token)
   */
  logout() {
    this.clearToken()
  }

  /**
   * POST /auth/recuperacao
   */
  async solicitarRecuperacao(email) {
    return this.request('/auth/recuperar-senha', {
      method: 'POST',
      body: JSON.stringify({ email }),
    })
  }

  /**
   * POST /auth/redefinir-senha
   */
  async redefinirSenha(token, novaSenha) {
    return this.request('/auth/redefinir-senha', {
      method: 'POST',
      body: JSON.stringify({ token, nova_senha: novaSenha }),
    })
  }

  // ── COMPONENTES ──────────────────────────────────────────────

  /**
   * GET /componentes
   * categoria_id (opcional), marca (opcional), busca (opcional)
   */
  async listarComponentes(filters = {}) {
    const params = new URLSearchParams(filters)
    return this.request(`/componentes?${params}`)
  }

  /**
   * GET /componentes/admin/todos (somente admin; inclui componentes inativos)
   */
  async listarTodosComponentesAdmin() {
    return this.request('/componentes/admin/todos')
  }

  /**
   * GET /componentes/{id}
   */
  async obterComponente(componenteId) {
    return this.request(`/componentes/${componenteId}`)
  }

  /**
   * GET /componentes/categorias
   */
  async listarCategorias() {
    return this.request('/componentes/categorias')
  }

  /**
   * POST /componentes (somente admin)
   */
  async criarComponente(componente) {
    return this.request('/componentes', {
      method: 'POST',
      body: JSON.stringify(componente),
    })
  }

  /**
   * PUT /componentes/{id} (somente admin)
   */
  async atualizarComponente(componenteId, componente) {
    return this.request(`/componentes/${componenteId}`, {
      method: 'PUT',
      body: JSON.stringify(componente),
    })
  }

  /**
   * DELETE /componentes/{id} (somente admin)
   */
  async excluirComponente(componenteId) {
    return this.request(`/componentes/${componenteId}`, {
      method: 'DELETE',
    })
  }

  // ── BUILDS ───────────────────────────────────────────────────

  /**
   * GET /builds
   */
  async listarMinhasBuild() {
    return this.request('/builds')
  }

  /**
   * POST /builds
   */
  async criarBuild(nome) {
    return this.request('/builds', {
      method: 'POST',
      body: JSON.stringify({ nome }),
    })
  }

  /**
   * GET /builds/{build_id}
   */
  async obterBuild(buildId) {
    return this.request(`/builds/${buildId}`)
  }

  /**
   * GET /builds/{build_id}/compatibilidade
   */
  async obterCompatibilidadeBuild(buildId) {
    return this.request(`/builds/${buildId}/compatibilidade`)
  }

  /**
   * PUT /builds/{build_id}
   */
  async renomearBuild(buildId, novoNome) {
    return this.request(`/builds/${buildId}`, {
      method: 'PUT',
      body: JSON.stringify({ nome: novoNome }),
    })
  }

  /**
   * DELETE /builds/{build_id}
   */
  async excluirBuild(buildId) {
    return this.request(`/builds/${buildId}`, {
      method: 'DELETE',
    })
  }

  /**
   * PUT /builds/{build_id}/itens
   * Seleciona um componente para uma categoria da build
   */
  async selecionarComponente(buildId, categoriaId, componenteId) {
    return this.request(`/builds/${buildId}/itens`, {
      method: 'PUT',
      body: JSON.stringify({
        categoria_id: categoriaId,
        componente_id: componenteId,
      }),
    })
  }

  /**
   * DELETE /builds/{build_id}/itens/{categoria_id}
   * Remove um componente de uma categoria da build
   */
  async removerComponenteDaBuild(buildId, categoriaId) {
    return this.request(`/builds/${buildId}/itens/${categoriaId}`, {
      method: 'DELETE',
    })
  }

  // ── USUÁRIOS (ADMIN) ─────────────────────────────────────────

  /**
   * GET /usuarios
   * (Requer permissão de admin)
   */
  async listarUsuarios() {
    return this.request('/usuarios')
  }

  /**
   * PATCH /usuarios/{id}
   */
  async atualizarUsuario(usuarioId, dados) {
    return this.request(`/usuarios/${encodeURIComponent(usuarioId)}`, {
      method: 'PATCH',
      body: JSON.stringify(dados),
    })
  }
}

// ── INSTÂNCIA GLOBAL ─────────────────────────────────────────
// Use assim: api.login(...), api.listarComponentes(...), etc.
const api = new BYPAPI()
