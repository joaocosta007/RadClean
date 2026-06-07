import { apiFetch } from './api.js';

export function renderCheckout(ctx) {
  if (!ctx.state.selectedMachine || !ctx.state.selectedDate || !ctx.state.selectedTime) {
    ctx.showToast('Escolha data e horário antes de pagar.', 'info');
    ctx.navigate('/schedule');
    return;
  }

  ctx.setPage(`
    <main class="shell compact fade-in">
      <header class="sub-header">
        <button class="back-button" id="back-schedule" aria-label="Voltar">←</button>
        <div>
          <p class="eyebrow">Pagamento</p>
          <h1>Confirme e pague seu agendamento</h1>
        </div>
      </header>

      <section class="checkout-grid">
        <article class="summary-card">
          <h2>Resumo do Agendamento</h2>
          <dl class="summary-list">
            <div><dt>Máquina</dt><dd>${ctx.state.selectedMachine.nome}</dd></div>
            <div><dt>Data</dt><dd>${ctx.formatDateBR(ctx.state.selectedDate)}</dd></div>
            <div><dt>Horário</dt><dd>${ctx.state.selectedTime}</dd></div>
            <div class="total-line"><dt>Valor Total</dt><dd>${ctx.formatCurrency(8)}</dd></div>
          </dl>
        </article>

        <article class="summary-card">
          <h2>Método de Pagamento</h2>
          <div class="payment-method selected">
            <span class="payment-icon">◆</span>
            <div>
              <strong>PIX - Pagamento instantâneo</strong>
              <p>QR Code e código copia e cola gerados pelo Mercado Pago.</p>
            </div>
          </div>
        </article>
      </section>

      <footer class="sticky-footer">
        <button class="primary-button wide" id="pay-button">Gerar QR Code e Pagar</button>
      </footer>
    </main>
  `);

  document.querySelector('#back-schedule').addEventListener('click', () => ctx.navigate('/schedule'));
  document.querySelector('#pay-button').addEventListener('click', async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    button.textContent = 'Gerando PIX...';

    try {
      const payment = await apiFetch('/api/pagamentos/pix', {
        method: 'POST',
        body: JSON.stringify({
          maquina_id: ctx.state.selectedMachine.id,
          data: ctx.state.selectedDate,
          horario: ctx.state.selectedTime,
        }),
      });
      showPixModal(ctx, payment);
      button.textContent = 'PIX gerado';
    } catch (error) {
      ctx.showToast(error.message, 'error');
      button.disabled = false;
      button.textContent = 'Gerar QR Code e Pagar';
    }
  });
}

function showPixModal(ctx, payment) {
  const modal = document.createElement('div');
  modal.className = 'modal-backdrop';
  modal.innerHTML = `
    <section class="pix-modal" role="dialog" aria-modal="true" aria-label="Pagamento PIX">
      <button class="modal-close" id="close-modal" aria-label="Fechar">×</button>
      <div class="modal-heading">
        <span class="success-badge">Agendamento ${payment.status}</span>
        <h2>Escaneie o QR Code PIX</h2>
        <p>Seu agendamento foi salvo como <strong>Pendente</strong>. Após a confirmação do Mercado Pago, ele muda para <strong>Confirmado</strong>.</p>
      </div>
      ${payment.mock ? '<p class="mock-warning">Modo simulado ativo. Configure o token do Mercado Pago para pagamentos reais.</p>' : ''}
      <div class="qr-frame">
        <img src="data:image/png;base64,${payment.qr_code_base64}" alt="QR Code PIX" />
      </div>
      <label class="copy-field">PIX copia e cola
        <textarea id="pix-code" readonly>${payment.qr_code}</textarea>
      </label>
      <div class="modal-actions">
        <button class="secondary-button" id="copy-pix">Copiar código</button>
        <button class="primary-button" id="go-history">Ver meu histórico</button>
      </div>
    </section>
  `;
  document.body.appendChild(modal);

  document.querySelector('#close-modal').addEventListener('click', () => modal.remove());
  document.querySelector('#copy-pix').addEventListener('click', async () => {
    await navigator.clipboard.writeText(document.querySelector('#pix-code').value);
    ctx.showToast('Código PIX copiado!', 'success');
  });
  document.querySelector('#go-history').addEventListener('click', () => {
    modal.remove();
    ctx.navigate('/profile');
  });
}
