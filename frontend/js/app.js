import { clearSession, getSession } from './api.js';
import { renderAuth } from './auth.js';
import { renderDashboard } from './dashboard.js';
import { renderSchedule } from './schedule.js';
import { renderCheckout } from './checkout.js';
import { renderProfile } from './profile.js';

const app = document.querySelector('#app');

export const state = {
  selectedMachine: readSelectedMachine(),
  selectedDate: sessionStorage.getItem('radclean_selected_date') || null,
  selectedTime: sessionStorage.getItem('radclean_selected_time') || null,
};

function readSelectedMachine() {
  try {
    return JSON.parse(sessionStorage.getItem('radclean_selected_machine') || 'null');
  } catch {
    return null;
  }
}

export function persistSelection() {
  if (state.selectedMachine) {
    sessionStorage.setItem('radclean_selected_machine', JSON.stringify(state.selectedMachine));
  }
  if (state.selectedDate) {
    sessionStorage.setItem('radclean_selected_date', state.selectedDate);
  }
  if (state.selectedTime) {
    sessionStorage.setItem('radclean_selected_time', state.selectedTime);
  }
}

export function setPage(html) {
  app.innerHTML = html;
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

export function navigate(route) {
  window.location.hash = route.startsWith('#') ? route : `#${route}`;
}

export function logout() {
  clearSession();
  state.selectedMachine = null;
  state.selectedDate = null;
  state.selectedTime = null;
  navigate('/login');
}

export function formatDateBR(isoDate) {
  const [year, month, day] = isoDate.split('-').map(Number);
  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  }).format(new Date(year, month - 1, day));
}

export function formatCurrency(value) {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(Number(value || 0));
}

export function showToast(message, type = 'info') {
  const root = document.querySelector('#toast-root');
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  root.appendChild(toast);
  setTimeout(() => toast.classList.add('show'), 10);
  setTimeout(() => {
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 250);
  }, 4200);
}

export function appHeader(title = 'RadClean') {
  const session = getSession();
  return `
    <header class="app-header">
      <div>
        <p class="eyebrow">Olá, ${session?.user?.nome?.split(' ')[0] || 'Morador'}! 👋</p>
        <h1>${title}</h1>
      </div>
      <nav class="header-actions" aria-label="Ações da conta">
        <button class="icon-button" id="go-home" title="Início">⌂ <span>Home</span></button>
        <button class="icon-button" id="go-profile" title="Perfil">👤 <span>Perfil</span></button>
        <button class="icon-button danger" id="logout-button" title="Sair">↗ <span>Sair</span></button>
      </nav>
    </header>
  `;
}

export function wireHeaderActions() {
  document.querySelector('#go-home')?.addEventListener('click', () => navigate('/dashboard'));
  document.querySelector('#go-profile')?.addEventListener('click', () => navigate('/profile'));
  document.querySelector('#logout-button')?.addEventListener('click', logout);
}

async function renderRoute() {
  const route = window.location.hash.replace('#', '') || '/login';
  const isPublicRoute = route === '/login';
  const session = getSession();

  if (!session?.token && !isPublicRoute) {
    navigate('/login');
    return;
  }

  if (session?.token && route === '/login') {
    navigate('/dashboard');
    return;
  }

  const context = {
    state,
    setPage,
    navigate,
    showToast,
    persistSelection,
    formatDateBR,
    formatCurrency,
    appHeader,
    wireHeaderActions,
    logout,
  };

  try {
    if (route === '/login') return renderAuth(context);
    if (route === '/dashboard') return renderDashboard(context);
    if (route === '/schedule') return renderSchedule(context);
    if (route === '/checkout') return renderCheckout(context);
    if (route === '/profile') return renderProfile(context);
    navigate(session?.token ? '/dashboard' : '/login');
  } catch (error) {
    console.error(error);
    showToast(error.message || 'Erro inesperado.', 'error');
  }
}

window.addEventListener('hashchange', renderRoute);
window.addEventListener('DOMContentLoaded', () => {
  if (!window.location.hash) {
    navigate(getSession()?.token ? '/dashboard' : '/login');
  }
  renderRoute();
});
