import { apiFetch } from './api.js';

export async function renderSchedule(ctx) {
  if (!ctx.state.selectedMachine) {
    ctx.showToast('Selecione uma máquina para continuar.', 'info');
    ctx.navigate('/dashboard');
    return;
  }

  const dates = nextDays(7);
  ctx.state.selectedDate = ctx.state.selectedDate || dates[0].iso;
  ctx.persistSelection();

  ctx.setPage(`
    <main class="shell compact fade-in">
      ${scheduleHeader(ctx.state.selectedMachine.nome)}
      <section class="loading-card">Carregando horários...</section>
    </main>
  `);

  try {
    const schedule = await apiFetch(`/api/horarios?maquina_id=${ctx.state.selectedMachine.id}&data=${ctx.state.selectedDate}`);
    ctx.setPage(`
      <main class="shell compact fade-in">
        ${scheduleHeader(ctx.state.selectedMachine.nome)}

        <section class="section-block">
          <div class="section-heading">
            <h2>Selecione a Data</h2>
            <p>Próximos dias</p>
          </div>
          <div class="date-carousel">
            ${dates.map((item) => renderDateButton(item, ctx.state.selectedDate)).join('')}
          </div>
        </section>

        <section class="section-block">
          <div class="section-heading">
            <h2>Turno da Manhã</h2>
            <p>08h às 12h</p>
          </div>
          <div class="slot-grid">
            ${schedule.manha.map((slot) => renderSlotButton(slot, ctx.state.selectedTime)).join('')}
          </div>
        </section>

        <section class="section-block">
          <div class="section-heading">
            <h2>Turno da Tarde</h2>
            <p>14h às 18h</p>
          </div>
          <div class="slot-grid">
            ${schedule.tarde.map((slot) => renderSlotButton(slot, ctx.state.selectedTime)).join('')}
          </div>
        </section>

        <footer class="sticky-footer">
          <button class="primary-button wide" id="confirm-schedule" ${ctx.state.selectedTime ? '' : 'disabled'}>
            Confirmar horário
          </button>
        </footer>
      </main>
    `);

    document.querySelector('#back-dashboard').addEventListener('click', () => ctx.navigate('/dashboard'));
    document.querySelectorAll('[data-date]').forEach((button) => {
      button.addEventListener('click', () => {
        ctx.state.selectedDate = button.dataset.date;
        ctx.state.selectedTime = null;
        sessionStorage.removeItem('radclean_selected_time');
        ctx.persistSelection();
        renderSchedule(ctx);
      });
    });

    document.querySelectorAll('[data-slot]').forEach((button) => {
      button.addEventListener('click', () => {
        ctx.state.selectedTime = button.dataset.slot;
        ctx.persistSelection();
        renderSchedule(ctx);
      });
    });

    document.querySelector('#confirm-schedule').addEventListener('click', () => ctx.navigate('/checkout'));
  } catch (error) {
    ctx.showToast(error.message, 'error');
  }
}

function scheduleHeader(machineName) {
  return `
    <header class="sub-header">
      <button class="back-button" id="back-dashboard" aria-label="Voltar">←</button>
      <div>
        <p class="eyebrow">Máquina selecionada</p>
        <h1>${machineName}</h1>
      </div>
    </header>
  `;
}

function renderDateButton(item, selectedDate) {
  return `
    <button class="date-button ${item.iso === selectedDate ? 'selected' : ''}" data-date="${item.iso}">
      <span>${item.weekday}</span>
      <strong>${item.day}</strong>
      <small>${item.month}</small>
    </button>
  `;
}

function renderSlotButton(slot, selectedTime) {
  const selected = slot.time === selectedTime;
  return `
    <button class="slot-button ${selected ? 'selected' : ''}" data-slot="${slot.time}" ${slot.available ? '' : 'disabled'}>
      <strong>${slot.time}</strong>
      <span>${slot.available ? 'Disponível' : slot.reason || 'Reservado'}</span>
    </button>
  `;
}

function nextDays(total) {
  const formatterWeekday = new Intl.DateTimeFormat('pt-BR', { weekday: 'short' });
  const formatterMonth = new Intl.DateTimeFormat('pt-BR', { month: 'short' });
  return Array.from({ length: total }).map((_, index) => {
    const date = new Date();
    date.setDate(date.getDate() + index);
    return {
      iso: toLocalISO(date),
      weekday: formatterWeekday.format(date).replace('.', ''),
      day: String(date.getDate()).padStart(2, '0'),
      month: formatterMonth.format(date).replace('.', ''),
    };
  });
}

function toLocalISO(date) {
  const offsetDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return offsetDate.toISOString().slice(0, 10);
}
