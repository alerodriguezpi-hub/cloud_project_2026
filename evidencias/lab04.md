# Lab 04 — Pipeline de despliegue con Jenkins

**Antes (manual):** subir `docker-compose.yml` y `grafana/` a la instancia y reiniciar el contenedor a mano.
**Después (automático):** cada cambio en `main` dispara el job; el `Jenkinsfile` corre cfn-lint → pytest → build de la imagen →
"Deploy local en EC2" (docker compose) y verifica `http://localhost/api/health` por el puerto 80.

Configuración usada:
- Stack con `InstalarJenkins=true JenkinsCidr=<ip-equipo>/32 InstanceType=t3.small` (salida `JenkinsUrl`).
- Job tipo *Pipeline* → *Pipeline script from SCM* → repo del equipo, rama `main`, ruta `Jenkinsfile`.
- Disparador: *GitHub hook trigger* o *Poll SCM* (`H/5 * * * *`).

Evidencias _(pendientes)_:
- `lab04-job-config.png` — configuración del job
- `lab04-ejecucion-ok.png` — ejecución exitosa con todas las etapas en verde
- `lab04-puerto80.png` — tablero actualizado tras el cambio, abierto por el puerto 80
