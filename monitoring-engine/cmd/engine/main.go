package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/redis/go-redis/v9"
)

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	// 1. Pega a senha do banco (ou usa a padrão se não passar na variável)
	dbUser := getEnv("POSTGRES_USER", "sitepulse_admin")
	dbPass := getEnv("POSTGRES_PASSWORD", "03032009")
	dbHost := getEnv("POSTGRES_HOST", "localhost")
	dbPort := getEnv("POSTGRES_PORT", "5432")
	dbName := getEnv("POSTGRES_DB", "sitepulse_db")

	dbURL := fmt.Sprintf("postgres://%s:%s@%s:%s/%s", dbUser, dbPass, dbHost, dbPort, dbName)

	// 2. Testa conexão com o PostgreSQL
	conn, err := pgx.Connect(ctx, dbURL)
	if err != nil {
		log.Fatalf("❌ Erro ao conectar no PostgreSQL: %v\n", err)
	}
	defer conn.Close(ctx)

	if err := conn.Ping(ctx); err != nil {
		log.Fatalf("❌ PostgreSQL não respondeu ao Ping: %v\n", err)
	}
	fmt.Println("✅ [Go Engine] PostgreSQL conectado com sucesso!")

	// 3. Testa conexão com o Redis
	redisAddr := fmt.Sprintf("%s:%s", getEnv("REDIS_HOST", "localhost"), getEnv("REDIS_PORT", "6379"))
	rdb := redis.NewClient(&redis.Options{
		Addr: redisAddr,
	})
	defer rdb.Close()

	if err := rdb.Ping(ctx).Err(); err != nil {
		log.Fatalf("❌ Erro ao conectar no Redis: %v\n", err)
	}
	fmt.Println("✅ [Go Engine] Redis conectado com sucesso!")
}

func getEnv(key, fallback string) string {
	if val, ok := os.LookupEnv(key); ok {
		return val
	}
	return fallback
}
// Motor concorrente de monitoramento
