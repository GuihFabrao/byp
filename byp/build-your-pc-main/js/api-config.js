window.BYP_API_URL = window.BYP_API_URL || (
  ['localhost', '127.0.0.1', '::1'].includes(window.location.hostname) ? '' : '/api'
)
