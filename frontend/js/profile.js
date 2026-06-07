import { apiFetch } from './api.js';

export async function renderProfile(ctx) {
  ctx.setPage(`
    <main class="shell fade-in">
      ${ctx.appHeader('Perfil e Histórico')}
      <section class="loading-card">Carregando perfil...</section>
    </main>
  `);
  ctx.wireHeaderActions();

  try {
    const [profile, history] = await Promise.all([
      apiFetch('/api/usuarios/perfil'),
      apiFetch('/api/usuarios/historico'),
    ]);

    ctx.setPage(`
      <main class="shell fade-in">
        ${ctx.appHeader('Perfil e Histórico')}

        <section class="profile-card">
          <div class="avatar">${profile.user.iniciais}</div>
          <div>
            <h2>${profile.user.nome}</h2>
            <p>${profile.user.email}</p>
          </div>
        </section>

        <section class="stats-grid">
          <article class="stat-card">
            <span>Agendamentos</span>
            <strong>${profile.stats.agendamentos}</strong>
          </article>
          <article class="stat-card purple">
            <span>Total Gasto</span>
            <strong>${ctx.formatCurrency(profile.stats.total_gasto)}</strong>
          </article>
        </section>

        <section class="section-block">
          <div class="section-heading">
            <h2>Histórico de Lavagens</h2>
            <p>${history.length} registro(s)</p>
          </div>
          <div class="history-list">
            ${history.length ? history.map((item) => renderHistoryItem(item, ctx)).join('') : '<p class="empty-state">Você ainda não possui agendamentos.</p>'}
          </div>
        </section>

        <section class="tips-card">
          <h2>Dicas de Uso</h2>
          <ul>
            <li>Retire suas roupas logo após o ciclo para liberar a máquina.</li>
            <li>Use sabão na quantidade indicada para evitar excesso de espuma.</li>
            <li>Confira o status do pagamento antes de iniciar a lavagem.</li>
          </ul>
        </section>
      </main>
    `);
    ctx.wireHeaderActions();
  } catch (error) {
    ctx.showToast(error.message, 'error');
  }
}

function renderHistoryItem(item, ctx) {
  return `
    <article class="history-item">
      <div>
        <h3>${item.maquina}</h3>
        <p>${ctx.formatDateBR(item.data)} às ${item.horario}</p>
      </div>
      <div class="history-meta">
        <strong>${ctx.formatCurrency(item.valor)}</strong>
        <span class="status-pill ${statusClass(item.status)}">${item.status}</span>
      </div>
    </article>
  `;
}

function statusClass(status) {
  if (status === 'Confirmado') return 'confirmed';
  if (status === 'Cancelado') return 'cancelled';
  return 'pending';
}
