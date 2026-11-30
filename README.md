sitepulse/                              <-- PASTA RAIZ DO PROJETO
├── api-core/                           <-- 1ª PASTA (Python + FastAPI: Cérebro Administrativo)
│   ├── app/
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py               <-- Lê as variáveis do arquivo .env
│   │   │   ├── database.py             <-- Abre conexão com o PostgreSQL
│   │   │   ├── redis.py                <-- Abre conexão com o Redis (Rate Limit e cache)
│   │   │   └── security.py             <-- Criptografa senhas e gera token JWT de login
│   │   ├── models/
│   │   │   └── __init__.py             <-- Modelos das 6 tabelas do banco em Python (SQLAlchemy)
│   │   ├── repositories/
│   │   │   └── __init__.py             <-- Consultas ao banco de dados (SELECT, INSERT, UPDATE)
│   │   ├── routers/
│   │   │   └── __init__.py             <-- Endpoints HTTP (/auth, /monitors, /channels, /status)
│   │   ├── schemas/
│   │   │   └── __init__.py             <-- Validação de entrada/saída (CNPJ 14 dígitos, URL válida)
│   │   ├── services/
│   │   │   └── __init__.py             <-- Regras de negócio (busca CNPJ na API, trava 1 URL, SLA)
│   │   ├── __init__.py
│   │   └── main.py                     <-- Liga o servidor FastAPI e registra as rotas
│   ├── Dockerfile                      <-- Receita do contêiner da API
│   └── requirements.txt                <-- Bibliotecas Python (fastapi, uvicorn, sqlalchemy, etc.)
│
├── database/                           <-- 2ª PASTA (Banco de Dados)
│   └── schema.sql                      <-- Script SQL que cria as 6 tabelas e os 3 índices
│
├── monitoring-engine/                  <-- 3ª PASTA (Go: Operário de Alta Velocidade)
│   ├── cmd/
│   │   └── engine/
│   │       └── main.go                 <-- Inicia o agendador em loop e o Worker Pool de goroutines
│   ├── internal/
│   │   ├── checker/
│   │   │   └── checker.go              <-- Dispara requisições HTTP simultâneas e mede latência
│   │   ├── config/
│   │   │   └── config.go               <-- Lê as variáveis do .env
│   │   ├── database/
│   │   │   └── postgres.go             <-- Busca URLs vencidas, salva check_logs e incidents
│   │   └── redis/
│   │       └── publisher.go            <-- Publica eventos no Redis quando fica lento, cai ou volta
│   ├── Dockerfile                      <-- Receita do contêiner do Go
│   └── go.mod                          <-- Dependências do Go (driver Postgres e cliente Redis)
│
├── notification-worker/                <-- 4ª PASTA (Python: O Mensageiro)
│   ├── app/
│   │   ├── core/
│   │   │   └── __init__.py             <-- Conexão do Worker com PostgreSQL e Redis
│   │   ├── senders/
│   │   │   └── __init__.py             <-- Arquivos de envio de alerta (discord.py, slack.py, email.py)
│   │   ├── __init__.py
│   │   └── main.py                     <-- Escuta em loop os eventos publicados pelo Go no Redis
│   ├── Dockerfile                      <-- Receita do contêiner do Worker
│   └── requirements.txt                <-- Bibliotecas Python (redis, sqlalchemy, httpx)
│
├── .env                                <-- Senhas do Postgres, URL do Redis e chave secreta JWT
└── docker-compose.yml                  <-- Sobe e conecta os 5 contêineres juntos
