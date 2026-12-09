package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/redis/go-redis/v9"
)

type Monitor struct {
	ID               int
	OrganizationID   int
	URL              string
	IntervalSeconds  int
	WarningLatencyMs int
	TimeoutSeconds   int
	CurrentStatus    string
}

type ResultadoCheck struct {
	StatusCode   int
	LatencyMs    int
	IsUp         bool
	NovoStatus   string
	ErrorMessage string
}

// EventoAlerta espelha exatamente o JSON que o notification-worker (Python) espera
type EventoAlerta struct {
	OrganizationID  int    `json:"organization_id"`
	Status          string `json:"status"`
	URL             string `json:"url"`
	Causa           string `json:"causa"`
	DuracaoSegundos int    `json:"duracao_segundos"`
}

const canalRedis = "sitepulse:alerts"

func main() {
	ctx := context.Background()

	// 1. Configurações de conexão
	dbUser := getEnv("POSTGRES_USER", "sitepulse_admin")
	dbPass := getEnv("POSTGRES_PASSWORD", "03032009")
	dbHost := getEnv("POSTGRES_HOST", "localhost")
	dbPort := getEnv("POSTGRES_PORT", "5432")
	dbName := getEnv("POSTGRES_DB", "sitepulse_db")
	dbURL := fmt.Sprintf("postgres://%s:%s@%s:%s/%s", dbUser, dbPass, dbHost, dbPort, dbName)

	// 2. Pool de conexões com PostgreSQL
	dbPool, err := pgxpool.New(ctx, dbURL)
	if err != nil {
		log.Fatalf("❌ Erro ao criar pool do PostgreSQL: %v\n", err)
	}
	defer dbPool.Close()

	if err := dbPool.Ping(ctx); err != nil {
		log.Fatalf("❌ PostgreSQL não respondeu: %v\n", err)
	}
	fmt.Println("✅ [Go Engine] Pool PostgreSQL conectado!")

	// 3. Conexão com Redis
	redisAddr := fmt.Sprintf("%s:%s", getEnv("REDIS_HOST", "localhost"), getEnv("REDIS_PORT", "6379"))
	rdb := redis.NewClient(&redis.Options{
		Addr: redisAddr,
	})
	defer rdb.Close()

	if err := rdb.Ping(ctx).Err(); err != nil {
		log.Fatalf("❌ Erro ao conectar no Redis: %v\n", err)
	}
	fmt.Println("✅ [Go Engine] Redis conectado!")
	fmt.Println("🚀 Motor de monitoramento completo ativo! Verificando fila a cada 10s...")

	// 4. Relógio contínuo
	ticker := time.NewTicker(10 * time.Second)
	defer ticker.Stop()

	executarCiclo(ctx, dbPool, rdb)
	for range ticker.C {
		executarCiclo(ctx, dbPool, rdb)
	}
}

func executarCiclo(ctx context.Context, db *pgxpool.Pool, rdb *redis.Client) {
	monitores, err := buscarMonitoresPendentes(ctx, db)
	if err != nil {
		log.Printf("❌ Erro ao buscar monitores: %v\n", err)
		return
	}

	if len(monitores) == 0 {
		return
	}

	fmt.Printf("🔍 [%s] Verificando %d empresa(s) em paralelo...\n", time.Now().Format("15:04:05"), len(monitores))

	var wg sync.WaitGroup

	for _, m := range monitores {
		wg.Add(1)

		go func(monitor Monitor) {
			defer wg.Done()

			resultado := verificarSite(monitor)

			// 1. Grava log bruto e reagenda next_check_at
			if err := salvarResultado(ctx, db, monitor, resultado); err != nil {
				log.Printf("❌ Erro ao salvar log do monitor %d: %v\n", monitor.ID, err)
				return
			}

			// 2. Verifica se houve mudança de estado para abrir/fechar incidente e avisar o Redis
			if err := processarIncidenteEAlerta(ctx, db, rdb, monitor, resultado); err != nil {
				log.Printf("❌ Erro ao processar incidente do monitor %d: %v\n", monitor.ID, err)
			}

			fmt.Printf("   🌐 [Org %d | %s] -> %s (%dms | HTTP %d)\n",
				monitor.OrganizationID, monitor.URL, resultado.NovoStatus, resultado.LatencyMs, resultado.StatusCode)
		}(m)
	}

	wg.Wait()
}

func buscarMonitoresPendentes(ctx context.Context, db *pgxpool.Pool) ([]Monitor, error) {
	query := `
		SELECT id, organization_id, url, interval_seconds, warning_latency_ms, timeout_seconds, current_status
		FROM monitors
		WHERE is_active = TRUE AND next_check_at <= NOW()
		ORDER BY next_check_at ASC
	`

	rows, err := db.Query(ctx, query)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	var lista []Monitor
	for rows.Next() {
		var m Monitor
		err := rows.Scan(
			&m.ID,
			&m.OrganizationID,
			&m.URL,
			&m.IntervalSeconds,
			&m.WarningLatencyMs,
			&m.TimeoutSeconds,
			&m.CurrentStatus,
		)
		if err != nil {
			return nil, err
		}
		lista = append(lista, m)
	}

	return lista, rows.Err()
}

func verificarSite(m Monitor) ResultadoCheck {
	client := &http.Client{
		Timeout: time.Duration(m.TimeoutSeconds) * time.Second,
	}

	inicio := time.Now()
	resp, err := client.Get(m.URL)
	latencia := int(time.Since(inicio).Milliseconds())

	if err != nil {
		return ResultadoCheck{
			StatusCode:   0,
			LatencyMs:    latencia,
			IsUp:         false,
			NovoStatus:   "critical",
			ErrorMessage: err.Error(),
		}
	}
	defer resp.Body.Close()

	if resp.StatusCode >= 400 {
		return ResultadoCheck{
			StatusCode:   resp.StatusCode,
			LatencyMs:    latencia,
			IsUp:         false,
			NovoStatus:   "critical",
			ErrorMessage: fmt.Sprintf("HTTP Status %d", resp.StatusCode),
		}
	}

	if latencia > m.WarningLatencyMs {
		return ResultadoCheck{
			StatusCode:   resp.StatusCode,
			LatencyMs:    latencia,
			IsUp:         true,
			NovoStatus:   "warning",
			ErrorMessage: fmt.Sprintf("Latência alta (%dms > %dms)", latencia, m.WarningLatencyMs),
		}
	}

	return ResultadoCheck{
		StatusCode:   resp.StatusCode,
		LatencyMs:    latencia,
		IsUp:         true,
		NovoStatus:   "up",
		ErrorMessage: "",
	}
}

func salvarResultado(ctx context.Context, db *pgxpool.Pool, m Monitor, res ResultadoCheck) error {
	insertLog := `
		INSERT INTO check_logs (monitor_id, status_code, latency_ms, is_up, error_message)
		VALUES ($1, $2, $3, $4, NULLIF($5, ''))
	`
	if _, err := db.Exec(ctx, insertLog, m.ID, res.StatusCode, res.LatencyMs, res.IsUp, res.ErrorMessage); err != nil {
		return err
	}

	updateMonitor := `
		UPDATE monitors
		SET current_status = $1,
		    next_check_at = NOW() + ($2 * INTERVAL '1 second')
		WHERE id = $3
	`
	_, err := db.Exec(ctx, updateMonitor, res.NovoStatus, m.IntervalSeconds, m.ID)
	return err
}

func processarIncidenteEAlerta(ctx context.Context, db *pgxpool.Pool, rdb *redis.Client, m Monitor, res ResultadoCheck) error {
	// Se o status não mudou, não faz nada (evita spam de notificações)
	if m.CurrentStatus == res.NovoStatus {
		return nil
	}

	// CASO A: O site voltou ao normal ('up') e antes estava 'critical' ou 'warning'
	if res.NovoStatus == "up" && (m.CurrentStatus == "critical" || m.CurrentStatus == "warning") {
		var duracaoSegundos int
		queryFechaIncidente := `
			UPDATE incidents
			SET resolved_at = NOW()
			WHERE id = (
				SELECT id FROM incidents
				WHERE monitor_id = $1 AND resolved_at IS NULL
				ORDER BY started_at DESC
				LIMIT 1
			)
			RETURNING COALESCE(EXTRACT(EPOCH FROM (NOW() - started_at))::int, 0)
		`
		err := db.QueryRow(ctx, queryFechaIncidente, m.ID).Scan(&duracaoSegundos)
		if err != nil && err != pgx.ErrNoRows {
			return err
		}

		evento := EventoAlerta{
			OrganizationID:  m.OrganizationID,
			Status:          "up",
			URL:             m.URL,
			Causa:           "Serviço restabelecido",
			DuracaoSegundos: duracaoSegundos,
		}
		return publicarEventoRedis(ctx, rdb, evento)
	}

	// CASO B: O site entrou em falha ('critical') ou lentidão ('warning')
	if res.NovoStatus == "critical" || res.NovoStatus == "warning" {
		// Fecha algum incidente antigo aberto caso tenha mudado de 'warning' para 'critical'
		_, _ = db.Exec(ctx, `UPDATE incidents SET resolved_at = NOW() WHERE monitor_id = $1 AND resolved_at IS NULL`, m.ID)

		causa := res.ErrorMessage
		if causa == "" {
			causa = "Instabilidade detectada"
		}

		queryAbreIncidente := `
			INSERT INTO incidents (monitor_id, severity, cause)
			VALUES ($1, $2, $3)
		`
		if _, err := db.Exec(ctx, queryAbreIncidente, m.ID, res.NovoStatus, causa); err != nil {
			return err
		}

		evento := EventoAlerta{
			OrganizationID:  m.OrganizationID,
			Status:          res.NovoStatus,
			URL:             m.URL,
			Causa:           causa,
			DuracaoSegundos: 0,
		}
		return publicarEventoRedis(ctx, rdb, evento)
	}

	return nil
}

func publicarEventoRedis(ctx context.Context, rdb *redis.Client, evento EventoAlerta) error {
	payload, err := json.Marshal(evento)
	if err != nil {
		return err
	}

	if err := rdb.Publish(ctx, canalRedis, payload).Err(); err != nil {
		return err
	}

	fmt.Printf("   📢 [Redis -> %s] Evento publicado: %s\n", canalRedis, string(payload))
	return nil
}

func getEnv(key, fallback string) string {
	if val, ok := os.LookupEnv(key); ok {
		return val
	}
	return fallback
}
