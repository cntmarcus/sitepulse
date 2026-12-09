# 🚀 SitePulse

**Plataforma SaaS multi-tenant para monitoramento de disponibilidade e desempenho de aplicações web.**

O **SitePulse** é um sistema distribuído projetado para monitorar sites e serviços HTTP de múltiplas organizações de forma isolada (**1 URL monitorada por empresa/CNPJ**), medir latência em tempo real, detectar quedas ou sobrecargas automaticamente e disparar alertas assíncronos por e-mail ou webhooks.

---

## 🏗️ Arquitetura e Separação de Responsabilidades

O projeto é dividido em três serviços independentes e duas camadas de infraestrutura, comunicando-se de forma desacoplada:

* **Serviço 1: `api-core` (Python + FastAPI) — *O Cérebro Administrativo***
  * **Responsabilidades:** Onboarding multi-tenant com consulta automática de CNPJ, cadastro e login seguro com **JWT** (cookies `HttpOnly`) e **`bcrypt`**, gerenciamento da URL única da organização (`monitors`), configuração dos canais de alerta e exibição do dashboard com histórico e SLA.
  * **Arquitetura em Camadas:** Organizado em `routers/` (endpoints HTTP), `services/` (regras de negócio), `repositories/` (queries isoladas por `organization_id`) e `core/` (configurações via `Pydantic BaseSettings`, sessões SQLAlchemy e cliente Redis).

* **Serviço 2: `monitoring-engine` (Go) — *O Operário de Alta Velocidade***
  * **Responsabilidades:** Agendador contínuo (`time.Ticker`) que consulta no PostgreSQL as organizações prontas para checagem (`next_check_at`) e dispara requisições HTTP simultâneas usando **Goroutines** (`sync.WaitGroup`) e `pgxpool` com timeouts configuráveis.
  * **Inteligência de Estado (Anti-Spam):** Registra todas as medições em `check_logs`, mas só abre/fecha registros em `incidents` e publica eventos no Redis quando ocorre uma **mudança real de estado** (`up` ↔ `warning` / `critical`).

* **Serviço 3: `notification-worker` (Python) — *O Mensageiro Assíncrono***
  * **Responsabilidades:** Inscrito no canal `sitepulse:alerts` do Redis (**Pub/Sub**). Consome os eventos de mudança de estado em tempo real, calcula a duração exata da indisponibilidade, consulta os canais ativos da organização no PostgreSQL e dispara alertas via **E-mail (SMTP)** ou **Discord/Webhooks** sem bloquear o motor de monitoramento.

* **Infraestrutura Compartilhada (PostgreSQL 16 + Redis 7)**
  * **PostgreSQL:** Persistência relacional com integridade referencial, constraint `UNIQUE` garantindo 1 monitor por organização e índices parciais (`idx_monitors_next_check` e `idx_incidents_open`) para otimizar as consultas do motor em Go.
  * **Redis:** Barramento de mensageria em memória (**Pub/Sub**) para comunicação de baixa latência entre Go e Python.

---

## 🔄 Fluxo Ponta a Ponta

```text
[ Cliente / Navegador ]
         │
         ▼
[ api-core (FastAPI) ] ──► Onboarding (CNPJ), Login JWT (HttpOnly) e Painel Web
         │
         ▼
[ PostgreSQL 16 ] ◄──────┐
         ▲               │ 1. Lê fila de monitores ativos (next_check_at)
         │               │ 2. Executa pings HTTP concorrentes (Goroutines)
         │               │ 3. Grava check_logs e abre/fecha incidents
[ monitoring-engine (Go) ]
         │
         │ 4. Publica mudança de estado (critical / warning / up)
         ▼
[ Redis Pub/Sub (sitepulse:alerts) ]
         │
         │ 5. Consome evento em tempo real
         ▼
[ notification-worker (Python) ] ──► Dispara alertas via E-mail (SMTP) ou Discord/Webhook
```

---

## 📁 Estrutura do Projeto

```text
sitepulse/
│
├── api-core/                  # API administrativa e interface web (Python + FastAPI)
│   ├── app/
│   │   ├── core/              # Configurações (BaseSettings), banco, Redis e JWT/Bcrypt
│   │   ├── models/            # Modelos ORM das tabelas (SQLAlchemy)
│   │   ├── repositories/      # Consultas isoladas por organization_id
│   │   ├── routers/           # Endpoints HTTP (Onboarding, Login e Dashboard)
│   │   ├── services/          # Regras de negócio
│   │   ├── templates/         # Interface web (Cadastro, Login e Painel)
│   │   └── main.py            # Inicialização da API
│   ├── Dockerfile
│   └── requirements.txt
│
├── database/                  # Estrutura relacional e índices de performance
│   └── schema.sql
│
├── monitoring-engine/         # Motor de monitoramento concorrente (Go)
│   ├── cmd/
│   │   └── engine/
│   │       └── main.go        # Agendador, worker concorrente, incidentes e Redis Publisher
│   ├── Dockerfile             # Multi-stage build (Alpine Linux)
│   ├── go.mod
│   └── go.sum
│
├── notification-worker/       # Worker de notificações assíncronas (Python)
│   ├── app/
│   │   └── main.py            # Subscriber Redis e envio via SMTP / Discord / Webhook
│   ├── Dockerfile
│   └── requirements.txt
│
├── .env.example               # Modelo de variáveis de ambiente
├── .gitignore
├── docker-compose.yml         # Orquestração dos 5 contêineres
├── LICENSE
└── README.md
```

---

## ⚙️ Funcionalidades Implementadas

* [x] Estrutura completa de microsserviços e orquestração com Docker Compose
* [x] Modelagem relacional multi-tenant (`1 URL por organização`) e índices parciais no PostgreSQL (`schema.sql`)
* [x] API FastAPI estruturada em camadas com rota de saúde (`/health`) e Swagger (`/docs`)
* [x] Onboarding multi-tenant com consulta automática de CNPJ na Receita Federal
* [x] Autenticação segura com **JWT** (cookies `HttpOnly`) e hash de senhas com **`bcrypt`**
* [x] Cadastro e gerenciamento do monitor e canais de alerta (`/dashboard`)
* [x] Motor concorrente em **Go** com agendamento dinâmico (`next_check_at`) e *Goroutines*
* [x] Registro contínuo de latência e histórico de disponibilidade (`check_logs`)
* [x] Detecção automática de mudança de estado e cálculo de downtime (`incidents`)
* [x] Sistema de notificações assíncronas via **Redis Pub/Sub** com envio real por E-mail (SMTP) e Webhooks


---
## 🖥️ Por que uma Interface Web (HTML + Jinja2)?

Embora o **SitePulse** seja um projeto com foco em engenharia backend, foi desenvolvida uma interface web própria — servida diretamente pelo FastAPI via **Jinja2** — para tornar o uso e a avaliação do sistema muito mais fluidos:

* **Experiência real de SaaS:** Permite testar todo o fluxo de cadastro, login e gerenciamento de monitores direto no navegador, dispensando o envio manual de payloads JSON via Swagger ou Postman.
* **Onboarding inteligente com consulta de CNPJ:** O formulário consulta automaticamente APIs públicas (**BrasilAPI**, com fallback para **Minha Receita**), preenchendo a Razão Social em tempo real e evitando erros antes mesmo de os dados chegarem ao banco.
* **Arquitetura leve e focada:** Renderizar HTML, CSS e JavaScript puro no servidor elimina a complexidade de manter um projeto frontend separado (como React ou Next.js), mantendo o protagonismo na performance do motor em Go, na mensageria com Redis e na segurança da API.
* **Painel de Controle Interativo (`/dashboard`):** Exibe o status das aplicações com *badges* dinâmicos (`pending`, `up`, `warning`, `critical`), permite pausar/reativar checagens (`is_active`), atualizar canais de alerta em tempo real e ajustar o limite de latência (`warning_latency_ms`) com botões de incremento rápido (`±1500ms`) e trava mínima de `1.5s` contra falsos positivos por oscilação de rede.

---

## 🚀 Como Executar o Projeto

### 1. Pré-requisitos
Certifique-se de ter o **Docker** e o **Docker Compose** instalados na sua máquina.

### 2. Clonar o repositório
```bash
git clone https://github.com/cntmarcus/sitepulse.git
cd sitepulse
```
### 3. Configurar as variáveis de ambiente
Copie o arquivo de exemplo para criar o seu `.env` e preencha as credenciais necessárias:
```bash
cp .env.example .env
```

> **💡 E-mails reais (Opcional):** Para habilitar disparos via Gmail, preencha o `SMTP_USER` e gere uma **Senha de App** de 16 caracteres nas configurações da sua Conta Google para usar no campo `SMTP_PASSWORD`.

### 4. Subir os serviços com Docker Compose
```bash
docker compose up -d --build
```

Assim que os contêineres iniciarem, os seguintes serviços estarão disponíveis:

| Serviço | Endereço / Porta |
| :--- | :--- |
| **Painel Web / API FastAPI** | `http://localhost:8000` |
| **Documentação Interativa (Swagger)** | `http://localhost:8000/docs` |
| **PostgreSQL** | `localhost:5432` |
| **Redis** | `localhost:6379` |

### 5. Acessando e Testando o Sistema

* **No seu navegador:** Acesse **`http://localhost:8000`** (cadastro), **`http://localhost:8000/login`** ou **`http://localhost:8000/dashboard`**.
* **No campo "URL Monitorada" (dentro do painel):**
  > ⚠️ **Atenção:** Não utilize `localhost` ou `127.0.0.1` neste campo, pois dentro da rede do Docker esses endereços apontam para o próprio contêiner e não enxergam a API.
  > * Para monitorar o próprio sistema, cadastre: **`http://api-core:8000`**
  > * Ou utilize qualquer endereço público da internet, como **`https://google.com`**

### 6. Comandos Úteis

* **Acompanhar logs do motor Go e do worker Python em tempo real:**
  ```bash
  docker compose logs -f monitoring-engine notification-worker
  ```
* **Verificar o status dos contêineres:**
  ```bash
  docker compose ps
  ```
* **Encerrar todos os serviços:**
  ```bash
  docker compose down
  ```

---

## 📌 Status do Projeto

✅ **Concluído (v1.0)** — Arquitetura distribuída, integrada e containerizada, desenvolvida com foco em engenharia backend, concorrência em Go, mensageria assíncrona com Redis e isolamento *multi-tenant*.
