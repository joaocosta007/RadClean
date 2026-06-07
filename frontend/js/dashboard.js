import { apiFetch } from './api.js';

export async function renderDashboard(ctx) {
  ctx.setPage(`
    <main class="shell">
      ${ctx.appHeader('Agendar Nova Lavagem')}
      <section class="loading-card">Carregando equipamentos disponíveis...</section>
    </main>
  `);
  ctx.wireHeaderActions();

  try {
    const machines = await apiFetch('/api/maquinas');
    const washers = machines.filter((machine) => machine.tipo === 'lavar');
    const dryers = machines.filter((machine) => machine.tipo === 'secar');

    ctx.setPage(`
      <main class="shell fade-in">
        ${ctx.appHeader('Agendar Nova Lavagem')}
        ${renderMachineSection('Máquinas de Lavar', washers)}
        ${renderMachineSection('Máquinas de Secar', dryers)}
      </main>
    `);
    ctx.wireHeaderActions();

    document.querySelectorAll('[data-machine-id]').forEach((card) => {
      card.addEventListener('click', () => {
        const machine = machines.find((item) => String(item.id) === card.dataset.machineId);
        if (machine.full) {
          ctx.showToast('Esta máquina está lotada para hoje. Escolha outro dia na próxima etapa.', 'info');
        }
        ctx.state.selectedMachine = machine;
        ctx.state.selectedDate = null;
        ctx.state.selectedTime = null;
        sessionStorage.removeItem('radclean_selected_date');
        sessionStorage.removeItem('radclean_selected_time');
        ctx.persistSelection();
        ctx.navigate('/schedule');
      });
    });
  } catch (error) {
    ctx.showToast(error.message, 'error');
  }
}

function renderMachineSection(title, machines) {
  return `
    <section class="section-block">
      <div class="section-heading">
        <h2>${title}</h2>
        <p>${machines.length} equipamento(s)</p>
      </div>
      <div class="equipment-grid">
        ${machines.map(renderMachineCard).join('')}
      </div>
    </section>
  `;
}

function renderMachineCard(machine) {
  const statusClass = machine.full ? 'tag-muted' : 'tag-success';
  const statusText = machine.full ? 'Lotado hoje' : 'Horários disponíveis';
  const icon = machine.tipo === 'lavar' ? '🫧' : '☀️';
  return `
    <article class="equipment-card" tabindex="0" role="button" data-machine-id="${machine.id}">
      <div class="equipment-icon">${icon}</div>
      <div>
        <h3>${machine.nome}</h3>
        <p>${machine.available_slots} horário(s) livre(s) hoje</p>
      </div>
      <span class="status-tag ${statusClass}">${statusText}</span>
    </article>
  `;
}
