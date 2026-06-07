# RadClean — Documentação Completa do Sistema

> Sistema web de agendamento de lavanderia para condomínio residencial.
> Backend: Python/FastAPI + SQLite + Mercado Pago PIX
> Frontend: HTML/CSS/JS puro (SPA com hash routing)
> Paleta clara com destaques azul/roxo, design minimalista e responsivo.

---

## Índice

1. [Arquitetura Geral](#1-arquitetura-geral)
2. [Estrutura de Diretórios](#2-estrutura-de-diretórios)
3. [Modelos de Dados (SQLAlchemy)](#3-modelos-de-dados-sqlalchemy)
4. [Schemas Pydantic](#4-schemas-pydantic)
5. [Banco de Dados](#5-banco-de-dados)
6. [Autenticação (JWT caseiro HS256)](#6-autenticação-jwt-caseiro-hs256)
7. [Serviços](#7-serviços)
   - [ScheduleService (Regras de Horários)](#71-scheduleservice)
   - [MercadoPagoService (Integração PIX)](#72-mercadopagoservice)
8. [Rotas da API (FastAPI)](#8-rotas-da-api-fastapi)
   - [Auth — `/api/auth/*`](#81-auth)
   - [Máquinas e Horários — `/api/maquinas`, `/api/horarios`](#82-máquinas-e-horários)
   - [Agendamentos — `/api/agendamentos/*`](#83-agendamentos)
   - [Pagamentos — `/api/pagamentos/pix`, `/api/webhook/mercadopago`](#84-pagamentos)
   - [Usuários — `/api/usuarios/*`](#85-usuários)
   - [Health Check — `/api/health`](#86-health-check)
9. [Frontend (SPA Vanilla)](#9-frontend-spa-vanilla)
   - [app.js — Router + Estado Global](#91-appjs)
   - [api.js — API Fetch + Session](#92-apijs)
   - [auth.js — Tela de Login/Cadastro](#93-authjs)
   - [dashboard.js — Home com Cards de Máquinas](#94-dashboardjs)
   - [schedule.js — Seleção de Data e Horário](#95-schedulejs)
   - [checkout.js — Pagamento PIX com Modal QR Code](#96-checkoutjs)
   - [profile.js — Perfil + Histórico + Estatísticas](#97-profilejs)
   - [index.html — Shell HTML](#98-indexhtml)
   - [style.css — Design System](#99-stylecss)
10. [Fluxo Completo de Agendamento e Pagamento](#10-fluxo-completo-de-agendamento-e-pagamento)
11. [Configuração Ambiente (.env)](#11-configuração-ambiente-env)
12. [Como Rodar](#12-como-rodar)
13. [Validações e Testes](#13-validações-e-testes)
14. [Próximos Incrementos Possíveis](#14-próximos-incrementos-possíveis)

---

## 1. Arquitetura Geral

```
┌──────────────┐     HTTP/JSON      ┌──────────────────────┐
│  Frontend    │ ──────────────────▶ │  Backend (FastAPI)   │
│  (SPA puro)  │ ◀────────────────── │  Python 3.12+        │
│  HTML/CSS/JS │                    │  Porta 8000          │
└──────────────┘                    │  CORS liberado       │
       │                            └──────────┬───────────┘
       │ SPA serve                             │
       │ via FastAPI                            │
       │ (/) + estáticos                        │
       │ (/css, /js, /assets)                   │
       │                                        │
       │                          ┌─────────────▼──────────┐
       │                          │  SQLite (dev)          │
       │                          │  SQLAlchemy ORM        │
       │                          │  radclean.db           │
       │                          └────────────────────────┘
       │
       │                                    Mercado Pago
       │            POST /api/pagamentos/pix ──────────▶ PIX (QR Code)
       │            POST /api/webhook/mercadopago ◀───── Notificação
```

## 2. Estrutura de Diretórios

```
RadClean/
├── .gitignore
├── README.md
├── RADCLEAN_DOCUMENTACAO_COMPLETA.md   (este arquivo)
│
├── backend/
│   ├── .env                     # Variáveis locais (ignorado pelo git)
│   ├── .env.example             # Template de variáveis
│   ├── __init__.py
│   ├── main.py                  # FastAPI app, CORS, routers, serve SPA
│   ├── database.py              # SQLAlchemy engine, init_db, seed_machines
│   ├── models.py                # User, Machine, Booking (ORM)
│   ├── schemas.py               # Pydantic models para requests/responses
│   ├── auth_utils.py            # JWT caseiro HS256, hash PBKDF2, get_current_user
│   ├── requirements.txt         # Dependências Python
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py              # /api/auth/register, /login, /forgot-password
│   │   ├── machines.py          # /api/maquinas, /api/horarios
│   │   ├── bookings.py          # /api/agendamentos (CRUD), cancelamento
│   │   ├── payments.py          # /api/pagamentos/pix, /api/webhook/mercadopago
│   │   └── users.py             # /api/usuarios/perfil, /historico
│   └── services/
│       ├── __init__.py
│       ├── schedule_service.py  # Regras de slots, validação, disponibilidade
│       └── mercadopago_service.py  # Integração MP (real + mock)
│
└── frontend/
    ├── index.html               # Shell HTML single page
    ├── assets/
    │   └── logo.svg             # Logotipo RadClean
    ├── css/
    │   └── style.css            # Design completo (cards, grids, modal, botões)
    └── js/
        ├── api.js               # apiFetch, session storage
        ├── app.js               # Hash router, estado global, header, toast
        ├── auth.js              # Tela login/cadastro
        ├── dashboard.js         # Home com cards de máquinas
        ├── schedule.js          # Seleção de data + slots
        ├── checkout.js          # Pagamento PIX + modal QR code
        └── profile.js           # Perfil + histórico + estatísticas
```

---

## 3. Modelos de Dados (SQLAlchemy)

### `User` (tabela `usuarios`)

| Coluna      | Tipo         | Restrições                     |
|-------------|--------------|---------------------------------|
| id          | int          | PK, autoincrement, index       |
| nome        | String(120)  | NOT NULL                       |
| email       | String(255)  | UNIQUE, index, NOT NULL        |
| senha_hash  | String(255)  | NOT NULL                       |
| criado_em   | DateTime     | default=datetime.utcnow        |

Relacionamento: `agendamentos` → lista de `Booking`

### `Machine` (tabela `maquinas`)

| Coluna | Tipo        | Restrições               |
|--------|-------------|--------------------------|
| id     | int         | PK, autoincrement, index |
| nome   | String(80)  | NOT NULL                 |
| tipo   | String(20)  | NOT NULL ('lavar'/'secar')|

Relacionamento: `agendamentos` → lista de `Booking`

### `Booking` (tabela `agendamentos`)

| Coluna       | Tipo          | Restrições                        |
|--------------|---------------|-----------------------------------|
| id           | int           | PK, autoincrement, index          |
| usuario_id   | int           | FK → usuarios.id, index           |
| maquina_id   | int           | FK → maquinas.id, index           |
| data         | Date          | index, NOT NULL                   |
| horario      | Time          | NOT NULL                          |
| valor        | Float         | default=8.0                       |
| status       | String(30)    | default='Pendente', index         |
| pagamento_id | String(120)   | UNIQUE, nullable                  |
| qr_code      | String(2048)  | nullable                          |
| criado_em    | DateTime      | default=datetime.utcnow           |

Relacionamentos:
- `usuario` → `User`
- `maquina` → `Machine`

Status possíveis: `Pendente`, `Confirmado`, `Cancelado`

---

## 4. Schemas Pydantic

### `UserCreate`
- `nome: str` (2-120 chars)
- `email: str` (5-255 chars)
- `senha: str` (6-128 chars)

### `UserLogin`
- `email: str` (5-255 chars)
- `senha: str` (6-128 chars)

### `UserPublic`
- `id: int`, `nome: str`, `email: str`, `criado_em: datetime`

### `AuthResponse`
- `access_token: str`, `token_type: str = "bearer"`, `user: UserPublic`

### `MachineOut`
- `id: int`, `nome: str`, `tipo: str`, `available_slots: int`, `full: bool`

### `ScheduleSlot`
- `time: str`, `available: bool`, `reason: str | None`

### `ScheduleResponse`
- `machine_id: int`, `data: date`, `manha: list[ScheduleSlot]`, `tarde: list[ScheduleSlot]`

### `BookingCreate`
- `maquina_id: int`, `data: date`, `horario: str` (formato HH:MM)

### `PaymentCreate`
- `maquina_id: int`, `data: date`, `horario: str` (formato HH:MM)

### `BookingOut`
- `id`, `maquina_id`, `maquina_nome`, `data`, `horario`, `valor`, `status`, `pagamento_id`, `criado_em`

### `PaymentPixResponse`
- `booking_id: int`, `status: str`, `payment_id: str | None`
- `qr_code_base64: str`, `qr_code: str`, `mock: bool = False`

---

## 5. Banco de Dados

### Conexão (`database.py`)
- SQLite (dev) → `backend/radclean.db`
- Suporte a `DATABASE_URL` via `.env` para trocar para PostgreSQL/MySQL em produção
- `check_same_thread=False` para SQLite
- `SQL_ECHO` (booleano, via `.env`) para log de queries

### Inicialização (`init_db`)
1. Cria todas as tabelas via `Base.metadata.create_all(bind=engine)`
2. Chama `seed_machines()` que popula 6 máquinas se tabela vazia:
   - Lavadora 1, Lavadora 2, Lavadora 3, Lavadora 4 (tipo `lavar`)
   - Secadora 1, Secadora 2 (tipo `secar`)

### Dependência
```python
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---

## 6. Autenticação (JWT caseiro HS256)

### Hash de Senha (`auth_utils.py`)
- Algoritmo: `pbkdf2_hmac("sha256")`, 160.000 iterações
- Salt: `secrets.token_hex(16)`
- Formato armazenado: `pbkdf2_sha256$<salt>$<hex_hash>`
- Comparação segura: `hmac.compare_digest`

### JWT Caseiro
- Algoritmo: HMAC-SHA256 (HS256)
- Payload: `sub` (user id), `email`, `iat`, `exp` (horas configurável via `JWT_EXPIRATION_HOURS`)
- Header: `{"alg": "HS256", "typ": "JWT"}`
- Sem dependência de biblioteca JWT externa
- Chave: `JWT_SECRET_KEY` (`.env`)

### `get_current_user`
- Lê header `Authorization: Bearer <token>`
- Decodifica, valida assinatura e expiração
- Busca usuário no DB pelo `sub` (user id)
- Lança 401 se inválido/expirado/não encontrado

---

## 7. Serviços

### 7.1 ScheduleService (`schedule_service.py`)

**Slots definidos:**
- Manhã: `08:00, 09:00, 10:00, 11:00`
- Tarde: `14:00, 15:00, 16:00, 17:00`
- Status de bloqueio: `Pendente`, `Confirmado`

**Funções principais:**

| Função                     | Descrição                                              |
|----------------------------|--------------------------------------------------------|
| `parse_slot(slot)`         | Converte string "HH:MM" → `time` object               |
| `slot_label(time)`         | Converte `time` → string "HH:MM"                      |
| `is_past_slot(date, slot)` | Verifica se slot já passou (mesmo dia, horário atual)  |
| `get_reserved_slots()`     | Busca no DB slots reservados para máquina+data         |
| `build_schedule()`         | Monta grade completa (manhã/tarde) com disponibilidade |
| `available_slots_count()`  | Conta slots disponíveis para máquina+data              |
| `ensure_slot_available()`  | Valida: slot válido → não passou → não reservado       |

### 7.2 MercadoPagoService (`mercadopago_service.py`)

**Modos de operação:**
- **MOCK** (padrão dev): quando `MOCK_PAYMENTS=true` OU token ausente/placeholder
- **REAL**: quando `MOCK_PAYMENTS=false` + token válido

**Modo Mock:**
- Gera `payment_id` fake (`mock-{booking.id}`)
- QR code base64: imagem demo inline (pequeno PNG placeholder)
- Código copia e cola: string PIX simulada com ID do booking
- `get_payment()` retorna `None` (webhook não consulta MP de verdade)

**Modo Real (Mercado Pago SDK):**
- Cria pagamento PIX via `sdk.payment().create(payment_data)`
- Parâmetros: `transaction_amount`, `description`, `payment_method_id: "pix"`, `external_reference: booking.id`, `payer.email`, `notification_url`
- Retorna `qr_code_base64`, `qr_code` (copia e cola), `payment_id`
- `get_payment()` busca status do pagamento real

---

## 8. Rotas da API (FastAPI)

### 8.1 Auth (`routes/auth.py`, prefix `/api/auth`)

| Método | Rota                  | Descrição                    | Auth |
|--------|-----------------------|------------------------------|------|
| POST   | `/api/auth/register`  | Cadastro (nome, email, senha)| Não  |
| POST   | `/api/auth/login`     | Login (email, senha)         | Não  |
| POST   | `/api/auth/forgot-password` | Placeholder para reset | Não  |

- Register: valida email (formato), verifica duplicidade, cria hash, retorna JWT + user
- Login: busca por email, verifica hash, retorna JWT + user

### 8.2 Máquinas e Horários (`routes/machines.py`)

| Método | Rota                    | Descrição                                |
|--------|-------------------------|------------------------------------------|
| GET    | `/api/maquinas`         | Lista máquinas com `available_slots` e `full` |
| GET    | `/api/horarios`         | Grade de horários para máquina+data      |

- `/api/maquinas`: query param `data` opcional (default hoje), ordena por tipo+id
- `/api/horarios`: params `maquina_id` (int) + `data` (date)

### 8.3 Agendamentos (`routes/bookings.py`)

| Método | Rota                                    | Descrição                    |
|--------|-----------------------------------------|------------------------------|
| POST   | `/api/agendamentos`                     | Criar agendamento (sem pagto)|
| GET    | `/api/agendamentos`                     | Listar meus agendamentos     |
| PATCH  | `/api/agendamentos/{id}/cancelar`       | Cancelar (se não Confirmado) |

- POST: valida máquina, horário, cria booking `status=Pendente`
- GET: filtrado por usuário logado, ordenado data/horário desc
- Cancelar: apenas se status != "Confirmado"

### 8.4 Pagamentos (`routes/payments.py`)

| Método | Rota                              | Descrição                                    |
|--------|-----------------------------------|----------------------------------------------|
| POST   | `/api/pagamentos/pix`             | Cria pagamento PIX + agendamento (atômico)   |
| POST   | `/api/webhook/mercadopago`        | Webhook para notificação de pagamento        |
| GET    | `/api/webhook/mercadopago`        | GET do webhook (redireciona para POST)       |

**POST `/api/pagamentos/pix`:**
1. Valida máquina
2. Valida slot (`ensure_slot_available`)
3. Cria `Booking(status="Pendente", valor=8.0)`
4. Chama `MercadoPagoService.create_pix_payment()`
5. Salva `pagamento_id` e `qr_code` no booking
6. Retorna `booking_id`, `status`, `payment_id`, `qr_code_base64`, `qr_code`, `mock`

**Webhook (`/api/webhook/mercadopago`):**
- Extrai `payment_id` do corpo JSON ou query params
- Busca pagamento no MP (`service.get_payment()`)
- Atualiza booking: `approved` → `Confirmado`, `cancelled/rejected/refunded` → `Cancelado`

### 8.5 Usuários (`routes/users.py`)

| Método | Rota                      | Descrição                                  |
|--------|---------------------------|--------------------------------------------|
| GET    | `/api/usuarios/perfil`    | Perfil + stats (total agendamentos, gasto) |
| GET    | `/api/usuarios/historico` | Histórico completo de agendamentos         |

### 8.6 Health Check

| Método | Rota           | Descrição              |
|--------|----------------|------------------------|
| GET    | `/api/health`  | `{"status": "ok", "app": "RadClean"}` |

### 8.7 Serve SPA (main.py)

| Método | Rota          | Descrição                          |
|--------|---------------|------------------------------------|
| GET    | `/`           | Serve `frontend/index.html`        |
| GET    | `/{path}`     | Serve SPA (hash routing catch-all) |
| -      | `/css/*`      | Static files → `frontend/css/`     |
| -      | `/js/*`       | Static files → `frontend/js/`      |
| -      | `/assets/*`   | Static files → `frontend/assets/`  |

---

## 9. Frontend (SPA Vanilla)

### 9.1 app.js — Router + Estado Global

**Hash routing** com 5 rotas:
- `#/login` → `renderAuth`
- `#/dashboard` → `renderDashboard`
- `#/schedule` → `renderSchedule`
- `#/checkout` → `renderCheckout`
- `#/profile` → `renderProfile`

**Estado global (objeto `state`):**
- `selectedMachine`: objeto máquina selecionada (sessionStorage)
- `selectedDate`: string ISO da data selecionada (sessionStorage)
- `selectedTime`: string HH:MM do horário (sessionStorage)

**Funções do contexto (passadas para cada tela):**
| Função          | Descrição                                    |
|-----------------|----------------------------------------------|
| `setPage(html)` | Substitui `#app` innerHTML, scroll to top    |
| `navigate(rota)`| Muda `window.location.hash`                  |
| `showToast(msg)`| Toast notification por 4.2s                  |
| `persistSelection()`| Salva seleção em sessionStorage          |
| `formatDateBR()` | Formata ISO → "15 de maio de 2026"          |
| `formatCurrency()`| Formata → "R$ 8,00"                        |
| `appHeader()`   | HTML do header com saudação e botões         |
| `wireHeaderActions()` | Bind dos botões Home, Perfil, Sair    |
| `logout()`      | Limpa sessão + estado, navega para login     |

### 9.2 api.js — API Fetch + Session

**Session (`localStorage`):**
- Chave: `radclean_session`
- Estrutura: `{ token, user }`
- `getSession()`, `setSession(authResponse)`, `clearSession()`

**apiFetch(path, options):**
- Adiciona `Authorization: Bearer <token>` automaticamente
- Content-Type: application/json
- Parse JSON response
- Erro: extrai `detail` (string ou array) e lança como Error
- Se abrir via `file://`, base URL = `http://127.0.0.1:8000`

### 9.3 auth.js — Tela de Login/Cadastro

- Alterna entre modo `login` e `register` com botão "Já tenho conta" / "Criar nova conta"
- Formulário: email + senha (+ nome no register)
- Validação: HTML5 required + minlength
- Loading state no botão submit
- Toast de sucesso/erro
- Link "Esqueci minha senha" → chama `/api/auth/forgot-password`

### 9.4 dashboard.js — Home com Cards de Máquinas

- **Loading**: exibe "Carregando equipamentos disponíveis..."
- **Sucesso**: renderiza seções de Lavar e Secar
- Cada máquina: card clicável com:
  - Ícone (🫧 lavar / ☀️ secar)
  - Nome
  - Quantidade de horários livres hoje
  - Tag de status (verde "Horários disponíveis" ou cinza "Lotado hoje")
- Ao clicar: define `selectedMachine`, limpa data/horário, navega para `/schedule`

### 9.5 schedule.js — Seleção de Data e Horário

- **Carrossel de datas**: próximos 7 dias (dias da semana abreviados em pt-BR)
- **Slots de manhã** (08-12h) e **tarde** (14-18h):
  - Botão verde = disponível
  - Botão desabilitado = "Reservado" ou "Horário encerrado"
- Ao clicar em data → recarrega schedule
- Ao clicar em slot → seleciona, habilita botão "Confirmar horário"
- Botão "Confirmar horário" → navega para `/checkout`
- Header com botão voltar para `/dashboard`

### 9.6 checkout.js — Pagamento PIX com Modal QR Code

- **Resumo:** máquina, data, horário, valor (R$ 8,00)
- **Método:** PIX (selecionado, visual only)
- **Botão:** "Gerar QR Code e Pagar"
- Ao clicar: 
  - Desabilita botão, texto "Gerando PIX..."
  - POST `/api/pagamentos/pix` com `maquina_id`, `data`, `horario`
  - Abre modal com:
    - Badge de status (ex: "Agendamento Pendente")
    - Aviso de modo simulado (se `payment.mock === true`)
    - QR Code (`data:image/png;base64,+ qr_code_base64`)
    - Textarea com código copia e cola + botão "Copiar código"
    - Botão "Ver meu histórico" (navega para `/profile`)

### 9.7 profile.js — Perfil + Histórico + Estatísticas

- Carrega em paralelo: `/api/usuarios/perfil` + `/api/usuarios/historico`
- **Card de perfil**: avatar com iniciais, nome, email
- **Stats**: total de agendamentos, total gasto (apenas Confirmados)
- **Histórico**: lista de itens com máquina, data, horário, valor, status (pill colorida)
- **Dicas de uso**: 3 dicas fixas

### 9.8 index.html — Shell HTML

```html
<div id="toast-root"></div>
<div id="app"></div>
<script type="module" src="/js/app.js"></script>
```

- Carrega CSS (`/css/style.css`)
- Container `#app` para renderização SPA
- Container `#toast-root` para notificações
- Module script (`type="module"`)

### 9.9 style.css — Design System

**Paleta:**
- Background: `#f4f6fb` (cinza claro)
- Cards: `#ffffff`
- Primary: `#4f46e5` (índigo/roxo)
- Primary hover: `#4338ca`
- Success: `#10b981` (verde)
- Muted: `#9ca3af` (cinza)
- Danger: `#ef4444` (vermelho)
- Text: `#1e293b`

**Componentes principais:**
- `.shell` / `.shell.compact` — container principal
- `.auth-page` + `.auth-card` + `.brand-block` — tela de login
- `.equipment-grid` + `.equipment-card` — grid de máquinas
- `.date-carousel` + `.date-button` — carrossel de datas
- `.slot-grid` + `.slot-button` — grid de horários
- `.checkout-grid` + `.summary-card` — resumo do checkout
- `.modal-backdrop` + `.pix-modal` — modal de QR Code PIX
- `.profile-card` + `.stats-grid` + `.history-list` — perfil
- `.app-header` + `.sub-header` + `.sticky-footer` — headers/footer
- `.toast` + `.toast-success/error/info` — notificações
- `.fade-in` — animação de entrada
- Responsivo: media queries para mobile

---

## 10. Fluxo Completo de Agendamento e Pagamento

```
1. Usuário acessa http://127.0.0.1:8000/
       │
2. SPA carrega → hash route #/login (se não autenticado)
       │
3. Login ou Cadastro → POST /api/auth/login ou /api/auth/register
       │
4. Dashboard (GET /api/maquinas) → escolhe máquina
       │
5. Schedule → GET /api/horarios?maquina_id=X&data=YYYY-MM-DD
   Escolhe data + horário → clica "Confirmar horário"
       │
6. Checkout → clica "Gerar QR Code e Pagar"
       │
7. POST /api/pagamentos/pix { maquina_id, data, horario }
       │
   Backend:
   ├── Valida máquina
   ├── Valida slot (ensure_slot_available)
   ├── Cria Booking (status=Pendente, valor=8.0)
   ├── MercadoPagoService.create_pix_payment()
   │   ├── Mock: retorna QR code fake
   │   └── Real: SDK Mercado Pago → payment.create()
   ├── Salva pagamento_id + qr_code no booking
   └── Retorna { booking_id, qr_code_base64, qr_code, mock }
       │
8. Frontend exibe modal com QR Code + copia e cola
       │
9. Usuário paga via app do banco (escaneia QR ou cola código)
       │
10. Mercado Pago → POST /api/webhook/mercadopago (notificação)
       │
    Backend:
    ├── Extrai payment_id do payload
    ├── Busca pagamento (service.get_payment)
    └── Atualiza booking status: approved → Confirmado
       │
11. Usuário vê status no Perfil/Histórico
```

---

## 11. Configuração Ambiente (.env)

Arquivo: `backend/.env`

```env
# Mercado Pago
MERCADOPAGO_ACCESS_TOKEN=SEU_ACCESS_TOKEN_AQUI
MERCADOPAGO_NOTIFICATION_URL=https://seu-dominio.com/api/webhook/mercadopago
MOCK_PAYMENTS=true              # true = modo simulado (dev)

# JWT
JWT_SECRET_KEY=troque-esta-chave-em-producao-radclean
JWT_EXPIRATION_HOURS=12

# Database
SQL_ECHO=false                  # log SQL queries
# DATABASE_URL=sqlite:///backend/radclean.db   (default)
```

**Exemplo em** `backend/.env.example` (pode ser copiado para `.env` e ajustado).

---

## 12. Como Rodar

### Pré-requisitos
- Python 3.12+
- Virtual environment (`.venv`)

### Passos

```powershell
# 1. Criar e ativar venv (se não existir)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependências
python -m pip install -r backend\requirements.txt

# 3. (Recomendado dev) Configurar modo mock
#    backend\.env → MOCK_PAYMENTS=true

# 4. Rodar servidor
python -m uvicorn backend.main:app --reload

# 5. Abrir no navegador
#    http://127.0.0.1:8000
#    http://127.0.0.1:8000/docs  (Swagger UI)
```

### Para pagamento real (Mercado Pago)

1. `backend\.env` → `MOCK_PAYMENTS=false`
2. Colocar token real em `MERCADOPAGO_ACCESS_TOKEN`
3. Expor servidor com ngrok para webhook:
   ```powershell
   ngrok http 8000
   ```
4. Atualizar `MERCADOPAGO_NOTIFICATION_URL` com URL do ngrok

---

## 13. Validações e Testes

### Validações já realizadas

| Validação                  | Comando                              | Resultado    |
|----------------------------|--------------------------------------|--------------|
| Compilação Python          | `python -m compileall backend`       | OK           |
| Syntax check JavaScript    | `node --check frontend/js/*.js`      | OK           |
| TestClient (API)           | Script com TestClient cobrindo:      | OK           |
|                            | - `/api/health`                      |              |
|                            | - register / login                   |              |
|                            | - `/api/maquinas`                    |              |
|                            | - `/api/horarios`                    |              |
|                            | - `/api/pagamentos/pix` (mock)       |              |
|                            | - `/api/usuarios/historico`          |              |
| Serve estáticos           | TestClient GET `/`, `/css/`, `/js/`, `/assets/` | OK |

### Dependências (requirements.txt)

```
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
sqlalchemy>=2.0.30
python-dotenv>=1.0.1
mercadopago>=2.2.3
pydantic>=2.7.0
httpx>=0.28.0
```

`httpx` é necessário para `TestClient` da FastAPI.

---

## 14. Próximos Incrementos Possíveis

- [ ] Segurança do webhook (validar assinatura/secret do Mercado Pago)
- [ ] Loading states + tratamento de erro mais detalhado no frontend
- [ ] Implementar reset de senha real por e-mail
- [ ] Migrar JWT caseiro para PyJWT (lib padrão)
- [ ] Testes automatizados (pytest + TestClient)
- [ ] Dockerfile + docker-compose
- [ ] Migrar de SQLite para PostgreSQL em produção
- [ ] CI/CD com GitHub Actions
- [ ] Notificações push/e-mail quando pagamento confirmado
- [ ] Painel admin para gerenciar máquinas e agendamentos