# Lab 03 — La app viaja en contenedor

- Dockerfile versionado: [`/Dockerfile`](../Dockerfile) (Grafana + plugin de Athena + dashboard provisionado) y
  [`/docker-compose.yml`](../docker-compose.yml). Está en la raíz y no en `app/` porque el contexto de build necesita
  `grafana/` (decisión 13 de `docs/decisiones.md`).
- Correr local: `docker compose --env-file .env up -d` → http://localhost
- En la EC2: lo instala el UserData de `iac/main.yaml` (Docker + compose) y levanta el contenedor.

**Captura del contenedor corriendo EN la EC2:** `lab03-docker-ps-ec2.png` _(pendiente: salida de `docker ps` vía Session Manager)_
