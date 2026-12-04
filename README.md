# ShortUrl

URL shortener built to practice Docker Compose: Flask + PostgreSQL + Redis cache + Nginx.

```
client -> nginx -> app -> redis (cache)
 (frontend)  (frontend+backend)  -> db (postgres)
```
Only nginx publishes a port. db and redis live on the private `backend` network.

## Run (dev)
```bash
cp .env.example .env
printf 'ChangeMe_123' > secrets/db_password.txt && chmod 644 secrets/db_password.txt
docker compose up -d --build
curl localhost:8080/health
curl -X POST localhost:8080/shorten -H 'Content-Type: application/json' -d '{"url":"https://example.com"}'
curl -i localhost:8080/<code>
```
Live reload: `docker compose up --watch` | DB UI: `docker compose --profile debug up -d` (http://localhost:8081)

## Prod
```bash
docker build -t myregistry/shorturl-app:1.0 ./app && docker push myregistry/shorturl-app:1.0
docker compose -f compose.yaml -f compose.prod.yaml up -d
```

## Design decisions
- Pinned image versions, never `latest`
- Healthchecks + `service_healthy` for correct startup order
- DB password via Docker secret, not env var
- Non-root container user, multi-layer cache-friendly Dockerfile
- Dev/prod split: dev builds locally, prod runs a pinned prebuilt image with resource limits
