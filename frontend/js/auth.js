import { apiFetch, setSession } from './api.js';

export function renderAuth(ctx) {
  let mode = 'login';

  const renderForm = () => {
    ctx.setPage(`
      <main class="auth-page">
        <section class="auth-card fade-in" aria-label="Autenticação RadClean">
          <div class="brand-block">
            <img src="/assets/logo.svg" alt="Logo RadClean" class="brand-logo" />
            <h1>RadClean</h1>
            <p>Sistema de Agendamento de Lavanderia</p>
          </div>

          <form id="auth-form" class="form-stack">
            ${mode === 'register' ? '<label>Nome completo<input id="name" type="text" autocomplete="name" placeholder="Seu nome" required minlength="2" /></label>' : ''}
            <label>E-mail<input id="email" type="email" autocomplete="email" placeholder="morador@email.com" required /></label>
            <label>Senha<input id="password" type="password" autocomplete="current-password" placeholder="••••••••" required minlength="6" /></label>
            <button type="submit" class="primary-button wide">${mode === 'register' ? 'Criar conta' : 'Entrar'}</button>
          </form>

          <div class="auth-links">
            <button class="link-button" id="toggle-auth">${mode === 'register' ? 'Já tenho conta' : 'Criar nova conta'}</button>
            <button class="link-button" id="forgot-password">Esqueci minha senha</button>
          </div>
        </section>
      </main>
    `);

    document.querySelector('#toggle-auth').addEventListener('click', () => {
      mode = mode === 'login' ? 'register' : 'login';
      renderForm();
    });

    document.querySelector('#forgot-password').addEventListener('click', async () => {
      try {
        await apiFetch('/api/auth/forgot-password', { method: 'POST', body: JSON.stringify({}) });
        ctx.showToast('Fluxo de recuperação preparado para produção.', 'info');
      } catch (error) {
        ctx.showToast(error.message, 'error');
      }
    });

    document.querySelector('#auth-form').addEventListener('submit', async (event) => {
      event.preventDefault();
      const submitButton = event.currentTarget.querySelector('button[type="submit"]');
      submitButton.disabled = true;
      submitButton.textContent = mode === 'register' ? 'Criando...' : 'Entrando...';

      const payload = {
        email: document.querySelector('#email').value.trim(),
        senha: document.querySelector('#password').value,
      };

      if (mode === 'register') {
        payload.nome = document.querySelector('#name').value.trim();
      }

      try {
        const endpoint = mode === 'register' ? '/api/auth/register' : '/api/auth/login';
        const data = await apiFetch(endpoint, { method: 'POST', body: JSON.stringify(payload) });
        setSession(data);
        ctx.showToast(mode === 'register' ? 'Conta criada com sucesso!' : 'Login realizado com sucesso!', 'success');
        ctx.navigate('/dashboard');
      } catch (error) {
        ctx.showToast(error.message, 'error');
        submitButton.disabled = false;
        submitButton.textContent = mode === 'register' ? 'Criar conta' : 'Entrar';
      }
    });
  };

  renderForm();
}
