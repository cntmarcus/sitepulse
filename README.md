# 🚀 SitePulse

**Monitoramento de disponibilidade e desempenho de aplicações e sites.**

O SitePulse é um projeto em desenvolvimento que tem como objetivo monitorar sites e serviços web, verificando sua disponibilidade, latência e possíveis instabilidades.

A proposta é construir uma plataforma multi-tenant capaz de identificar quedas ou lentidão, registrar incidentes e notificar usuários automaticamente quando algum serviço apresentar problemas.

## 🛠️ Tecnologias utilizadas

- **Python + FastAPI** — API administrativa, onboarding e gerenciamento da aplicação.
- **Go** — Motor de monitoramento e verificações HTTP simultâneas.
- **PostgreSQL** — Banco de dados principal e histórico de medições/incidentes.
- **Redis** — Cache e mensageria assíncrona (Pub/Sub) entre serviços.
- **Docker & Docker Compose** — Containerização e orquestração do ambiente.

## 🏗️ Arquitetura do projeto

O projeto está organizado em quatro componentes principais, separados por responsabilidade:



```text
sitepulse/
│
├── api-core/                  # API administrativa (Python + FastAPI)
│   ├── app/
│   │   ├── core/              # Configurações, banco, Redis e segurança (JWT/Bcrypt)
│   │   ├── models/            # Modelos das tabelas (SQLAlchemy)
│   │   ├── repositories/      # Consultas e operações no banco
│   │   ├── routers/           # Endpoints HTTP (Onboarding, Login e Dashboard)
│   │   ├── schemas/           # Validação de dados
│   │   ├── services/          # Regras de negócio
│   │   ├── templates/         # Interface web (Cadastro, Login e Painel)
│   │   └── main.py            # Inicialização da API
│   ├── Dockerfile
│   └── requirements.txt
│
├── database/                  # Estrutura e regras de integridade do banco
│   └── schema.sql
│
├── monitoring-engine/         # Motor de monitoramento concorrente (Go)
│   ├── cmd/
│   │   └── engine/
│   │       └── main.go
│   ├── internal/
│   │   ├── checker/           # Verificações HTTP e latência
│   │   ├── config/            # Configurações
│   │   ├── database/          # Comunicação com PostgreSQL
│   │   └── redis/             # Publicação de eventos
│   ├── Dockerfile
│   ├── go.mod
│   └── go.sum
│
├── notification-worker/       # Serviço de notificações assíncronas (Python)
│   ├── app/
│   │   ├── core/              # Conexões com PostgreSQL e Redis
│   │   ├── senders/           # Envio de notificações (Discord, Telegram, E-mail)
│   │   └── main.py            # Consumo de eventos do Redis
│   ├── Dockerfile
│   └── requirements.txt
│
├── .env                       # Variáveis de ambiente (local)
├── .gitignore
├── docker-compose.yml         # Orquestração dos contêineres
├── LICENSE
└── README.md
```


## ⚙️ Funcionalidades

- [x] Estrutura inicial do projeto e orquestração com Docker
- [x] Modelagem relacional e constraints no PostgreSQL (`schema.sql`)
- [x] Configuração inicial do Redis
- [x] API FastAPI com rota de saúde (`/health`)
- [x] Onboarding multi-tenant com consulta automática de CNPJ na Receita Federal
- [x] Autenticação com JWT (cookies `HttpOnly`) e senhas criptografadas com `bcrypt`
- [x] Cadastro e gerenciamento de monitores e canais de alerta (`/dashboard`)
- [x] Estrutura inicial do motor em Go
- [ ] Verificação periódica de disponibilidade (Worker Pool em Go)
- [ ] Registro de latência e histórico (`check_logs`)
- [ ] Detecção automática de incidentes (`incidents`)
- [ ] Sistema de notificações assíncronas via Redis
- [ ] Integração completa entre os serviços

## 📌 Status

🚧 **Em desenvolvimento**

O projeto está sendo construído gradualmente, com foco em arquitetura de serviços, isolamento multi-tenant, comunicação entre tecnologias, desempenho e boas práticas de desenvolvimento backend.

---

**Desenvolvido como projeto de estudo e aplicação prática de tecnologias backend.**
