-- 1. Organizações (1 por CNPJ)
CREATE TABLE organizations (
    id SERIAL PRIMARY KEY,
    cnpj VARCHAR(14) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Usuários (Login)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Monitores (1 URL por Organização)
CREATE TABLE monitors (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER UNIQUE NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    interval_seconds INTEGER NOT NULL DEFAULT 60,
    warning_latency_ms INTEGER NOT NULL DEFAULT 1500,
    timeout_seconds INTEGER NOT NULL DEFAULT 10,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    current_status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (current_status IN ('pending', 'up', 'warning', 'critical')),
    next_check_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. Logs de Checagem (Pings brutos do Go)
CREATE TABLE check_logs (
    id BIGSERIAL PRIMARY KEY,
    monitor_id INTEGER NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,
    status_code INTEGER NOT NULL,
    latency_ms INTEGER NOT NULL,
    is_up BOOLEAN NOT NULL,
    error_message TEXT,
    checked_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 5. Incidentes (Sobrecargas e Quedas para SLA)
CREATE TABLE incidents (
    id SERIAL PRIMARY KEY,
    monitor_id INTEGER NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('warning', 'critical')),
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP WITH TIME ZONE,
    cause TEXT NOT NULL
);

-- 6. Canais de Notificação
CREATE TABLE notification_channels (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL CHECK (type IN ('discord', 'slack', 'email', 'webhook', 'telegram')),
    target TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================================
-- ÍNDICES DE PERFORMANCE (Otimização para o Motor em Go)
-- =====================================================================

-- 1. Acelera a busca da fila de sites ativos que já passaram da hora de checar
CREATE INDEX idx_monitors_next_check 
ON monitors (next_check_at ASC) 
WHERE is_active = TRUE;

-- 2. Acelera a busca por incidentes que ainda estão abertos (para fechar quando o site voltar)
CREATE INDEX idx_incidents_open 
ON incidents (monitor_id) 
WHERE resolved_at IS NULL;

-- 3. Acelera a consulta de histórico recente de pings de um monitor específico
CREATE INDEX idx_check_logs_monitor_time 
ON check_logs (monitor_id, checked_at DESC);
-- Schema principal do SitePulse
