# RadClean — Sistema de Agendamento de Lavanderia

Sistema web full-stack para agendamento de lavadoras e secadoras em condomínio residencial.

## Stack

- Front-end: HTML, CSS e JavaScript puros (SPA com hash routing)
- Back-end: Python + FastAPI
- Banco de dados: SQLite em desenvolvimento
- Pagamento: Mercado Pago PIX via SDK Python `mercadopago`

## Funcionalidades

- Login e cadastro de moradores.
- Dashboard com 4 lavadoras e 2 secadoras.
- Seleção de data e horário por máquina.
- Regras de funcionamento:
  - Manhã: 08:00, 09:00, 10:00 e 11:00.
  - Tarde: 14:00, 15:00, 16:00 e 17:00.
  - Horários pendentes ou confirmados ficam indisponíveis.
- Checkout com valor fixo de R$ 8,00.
- Pagamento PIX via Mercado Pago ou modo simulado para desenvolvimento.
- Modal com QR Code e código PIX copia e cola.
- Agendamento salvo como `Pendente` ao gerar PIX.
- Webhook/IPN para atualizar o status para `Confirmado` quando o pagamento for aprovado.
- Perfil com iniciais, estatísticas, total gasto e histórico.

## Estrutura

```text
backend/
  main.py
  database.py
  models.py
  schemas.py
  auth_utils.py
  routes/
  services/
frontend/
  index.html
  css/style.css
  js/
  assets/logo.svg
```

## Como rodar localmente

No PowerShell, a partir da raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
python -m uvicorn backend.main:app --reload
```

Depois acesse:

```text
http://127.0.0.1:8000
```

A documentação interativa da API fica em:

```text
http://127.0.0.1:8000/docs
```

## Configuração Mercado Pago

O arquivo `backend/.env` contém as variáveis principais:

```env
MERCADOPAGO_ACCESS_TOKEN=SEU_ACCESS_TOKEN_AQUI
MERCADOPAGO_NOTIFICATION_URL=
MOCK_PAYMENTS=true
JWT_SECRET_KEY=troque-esta-chave-em-producao-radclean
JWT_EXPIRATION_HOURS=12
SQL_ECHO=false
```

Para pagamentos reais:

1. Substitua `MERCADOPAGO_ACCESS_TOKEN` pelo token real do Mercado Pago.
2. Defina `MOCK_PAYMENTS=false`.
3. Configure `MERCADOPAGO_NOTIFICATION_URL` com uma URL pública apontando para:

```text
https://seu-dominio.com/api/webhook/mercadopago
```

## Endpoints principais

| Método | Rota | Descrição |
| --- | --- | --- |
| POST | `/api/auth/register` | Cadastro |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/forgot-password` | Recuperação preparada |
| GET | `/api/maquinas` | Lista máquinas com disponibilidade |
| GET | `/api/horarios?maquina_id=1&data=2026-05-15` | Lista horários |
| POST | `/api/agendamentos` | Cria reserva pendente |
| GET | `/api/agendamentos` | Lista reservas do usuário |
| POST | `/api/pagamentos/pix` | Cria reserva e pagamento PIX |
| POST | `/api/webhook/mercadopago` | Webhook Mercado Pago |
| GET | `/api/usuarios/perfil` | Perfil e estatísticas |
| GET | `/api/usuarios/historico` | Histórico |

## Fluxo manual de teste

1. Abra `http://127.0.0.1:8000`.
2. Crie uma conta.
3. Entre no sistema.
4. Escolha uma lavadora ou secadora.
5. Escolha data e horário.
6. Gere o PIX.
7. Veja o agendamento pendente no perfil.
8. Volte à agenda e confirme que o horário ficou indisponível.
