# 🚀 SitePulse

**Monitoramento de disponibilidade e desempenho de aplicações e sites.**

O SitePulse é um projeto em desenvolvimento que tem como objetivo monitorar sites e serviços web, verificando sua disponibilidade, latência e possíveis instabilidades.

A proposta é construir uma plataforma capaz de identificar quedas, registrar incidentes e notificar usuários quando algum serviço apresentar problemas.

## 🛠️ Tecnologias utilizadas

- **Python + FastAPI** — API principal e gerenciamento da aplicação.
- **Go** — Motor de monitoramento e verificações HTTP simultâneas.
- **PostgreSQL** — Banco de dados principal.
- **Redis** — Cache e comunicação entre serviços.
- **Docker** — Containerização e gerenciamento dos serviços.

## 🏗️ Arquitetura do projeto

O projeto está organizado em quatro componentes principais, separados por responsabilidade:

```text
sitepulse/
│
├── api-core/                  # API administrativa (Python + FastAPI)
│   ├── app/
│   │   ├── core/              # Configurações, banco, Redis e segurança
│   │   ├── models/            # Modelos das tabelas (SQLAlchemy)
│   │   ├── repositories/      # Consultas e operações no banco
│   │   ├── routers/           # Endpoints HTTP
│   │   ├── schemas/           # Validação de dados
│   │   ├── services/          # Regras de negócio
│   │   └── main.py            # Inicialização da API
│   ├── Dockerfile
│   └── requirements.txt
│
├── database/                  # Estrutura do banco de dados
│   └── schema.sql
│
├── monitoring-engine/         # Motor de monitoramento (Go)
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
├── notification-worker/      # Serviço de notificações (Python)
│   ├── app/
│   │   ├── core/              # Conexões com PostgreSQL e Redis
│   │   ├── senders/           # Envio de notificações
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

- [x] Estrutura inicial do projeto
- [x] Configuração inicial do PostgreSQL
- [x] Configuração inicial do Redis
- [x] API FastAPI com rota de saúde (`/health`)
- [x] Estrutura inicial do motor em Go
- [ ] Autenticação com JWT
- [ ] Cadastro e gerenciamento de monitores
- [ ] Verificação periódica de disponibilidade
- [ ] Registro de latência e histórico
- [ ] Detecção e registro de incidentes
- [ ] Sistema de notificações
- [ ] Integração completa entre os serviços

## 📌 Status

🚧 **Em desenvolvimento**

O projeto está sendo construído gradualmente, com foco em arquitetura de serviços, comunicação entre tecnologias, desempenho e boas práticas de desenvolvimento backend.

---

**Desenvolvido como projeto de estudo e aplicação prática de tecnologias backend.**

