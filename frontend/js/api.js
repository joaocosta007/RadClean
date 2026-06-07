export const API_BASE_URL = window.location.protocol === 'file:' ? 'http://127.0.0.1:8000' : '';

export function getSession() {
  try {
    return JSON.parse(localStorage.getItem('radclean_session') || 'null');
  } catch {
    return null;
  }
}

export function setSession(authResponse) {
  const session = {
    token: authResponse.access_token,
    user: authResponse.user,
  };
  localStorage.setItem('radclean_session', JSON.stringify(session));
  return session;
}

export function clearSession() {
  localStorage.removeItem('radclean_session');
  sessionStorage.removeItem('radclean_selected_machine');
  sessionStorage.removeItem('radclean_selected_date');
  sessionStorage.removeItem('radclean_selected_time');
}

export async function apiFetch(path, options = {}) {
  const session = getSession();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  if (session?.token) {
    headers.Authorization = `Bearer ${session.token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!response.ok) {
    const detail = data?.detail || data?.message || 'Não foi possível concluir a solicitação.';
    if (Array.isArray(detail)) {
      throw new Error(detail.map((item) => item.msg || JSON.stringify(item)).join('\n'));
    }
    throw new Error(detail);
  }

  return data;
}
