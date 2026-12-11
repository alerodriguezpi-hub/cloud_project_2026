# Decisiones de arquitectura (Nota 2)

Grupo 9 · Proyecto 5 — Dashboard de indicadores estudiantiles. Cada decisión nace de una historia de usuario
(funcional o no funcional) y se asocia a un pilar del AWS Well-Architected Framework.

| # | Decisión | Alternativas | Elegida | Por qué | Pilar asociado |
|---|---|---|---|---|---|
| 1 | Cómo se actualizan los datos (HU-01) | Script manual que el asistente ejecuta · Glue Job programado · Lambda por evento de S3 | **Lambda disparada por `s3:ObjectCreated` en `raw/`** | El asistente solo sube el CSV; no programa ni ejecuta nada. Se paga por invocación (capa gratuita). | Excelencia operativa |
| 2 | Formato de la capa curada | CSV tal cual · JSON · Parquet | **Parquet (Snappy) particionado por `periodo`** | Athena cobra por datos escaneados: columnar + particiones reduce el costo por consulta al mínimo facturable. | Optimización de costos |
| 3 | Registro de particiones | Crawler de Glue · `MSCK REPAIR TABLE` · Partition projection | **Registro de particiones en Glue desde la Lambda** | Sin crawler (costo) ni paso manual; el pipeline sigue siendo reproducible. | Excelencia operativa |
| 4 | Herramienta de visualización (HU-02, HU-03) | Amazon QuickSight · Grafana en EC2 · página web propia | **Grafana OSS en EC2 t3.micro con Docker** | QuickSight ≈ 24 USD/mes por autor y rompe el tope de 12 USD; Grafana cumple además el requisito de Docker del curso. | Optimización de costos |
| 5 | Acceso del comité (HU-04) | Usuarios de Grafana · VPN · enlace anónimo de solo lectura | **Rol anónimo *Viewer* en el puerto 80**, admin con contraseña | Entrar con un link y sin instalar nada; nadie puede editar el tablero sin la contraseña de admin. | Seguridad |
| 6 | Infraestructura | Consola manual · Terraform · CloudFormation | **Todo en `iac/main.yaml` (CloudFormation) + `scripts/deploy.sh`** | Requisito del curso; un comando recrea el entorno desde cero y cada cambio pasa por PR + `cfn-lint`. | Excelencia operativa |
| 7 | Permisos en AWS Academy | Crear roles IAM propios · usar `LabRole` | **Parámetro `LabRoleArn`**: usa `LabRole` si se entrega; si no, crea roles de mínimo privilegio | Academy normalmente no deja crear roles; la plantilla sirve en ambos escenarios. | Seguridad |
| 8 | Datos inválidos | Fallar en silencio · sobrescribir · aislar | **Copiar a `rejected/` con un `.error.txt`** | El tablero nunca muestra datos sin validar y el asistente ve el motivo del rechazo. | Fiabilidad |
| 9 | Refresco programado (reto extra) | Cron en la EC2 · Step Functions · EventBridge | **Regla de EventBridge → misma Lambda (`accion: reprocesar`)** | Reutiliza el código y no depende de que la EC2 esté encendida. | Fiabilidad |
| 10 | Red | VPC por defecto · VPC propia con subred pública | **VPC propia pequeña (/24) con una subred pública** | Aísla el proyecto y se destruye con el stack; sin NAT Gateway (≈ 32 USD/mes). | Seguridad / Costos |
| 11 | Puertos expuestos | 22 + 3000 abiertos · solo 80 | **Solo 80/tcp** (y 8080 únicamente desde la IP del equipo si se instala Jenkins) | Sin SSH: administración por SSM/consola. Menor superficie de ataque. | Seguridad |
| 12 | CI/CD (Lab 04) | Jenkins del curso con CloudFormation · Jenkins en la EC2 del proyecto | **Ambos modos en el `Jenkinsfile`**: `DESPLIEGUE_LOCAL` (docker compose en la EC2) y `DESPLEGAR` (stack completo) | Cumple el Lab 04 (despliegue automático verificable en el puerto 80) sin perder la reproducibilidad de la IaC. | Excelencia operativa |
| 13 | Ubicación del Dockerfile | `app/` (plantilla) · raíz del repo | **Raíz del repo** | La "app" es Grafana provisionado: el contexto de build necesita `grafana/` y la raíz evita duplicar archivos. | Excelencia operativa |
| 14 | Horario de la EC2 | 24×7 · apagar fuera de uso | **Apagar fuera de uso** (≈ 220 h/mes) | Baja el costo de ≈ 12 a ≈ 4 USD/mes; los datos viven en S3 y no se pierden. | Sostenibilidad / Costos |
| 15 | Monitoreo | Solo logs · alarma | **Alarma de CloudWatch sobre errores de la Lambda** (+ correo opcional por SNS) | Si un CSV rompe el procesamiento, el equipo se entera sin revisar logs a mano. | Excelencia operativa |
| 16 | URL del tablero entre sesiones del Learner Lab | IP pública dinámica + buscar la IP en cada sesión · DNS dinámico · IP elástica | **IP elástica `GrafanaEip`** | El Learner Lab apaga la EC2 al cerrar la sesión y la IP dinámica cambia; con la IP elástica el comité usa siempre el mismo link y nadie tiene que hacer nada al iniciar. Cuesta ≈ +2.55 USD/mes y el total sigue en ≈ 6.7 USD. | Excelencia operativa |
| 17 | Contraseña de admin de Grafana | Imprimirla una vez · guardarla en el repo · secreto en SSM Parameter Store | **SSM SecureString `/gtn/grupo9/grafana-admin-password`** | No queda en el repo ni en la pantalla; `deploy.sh` la reutiliza en cada redespliegue y el equipo la consulta cuando la necesita. | Seguridad |

## Revisión de los 6 pilares Well-Architected

| Pilar | ¿Cómo lo cumple nuestro diseño? | Riesgo detectado |
|---|---|---|
| Excelencia operativa | IaC completa, pipeline Jenkins (lint → pruebas → imagen → deploy), tags obligatorios, logs de Lambda y alarma de errores en CloudWatch. | El job de Jenkins se configura a mano la primera vez (plugins y credenciales). |
| Seguridad | Buckets con bloqueo de acceso público, cifrado SSE-S3 y política solo-TLS; EBS cifrado; IMDSv2 obligatorio; sin SSH; Grafana anónimo solo lectura; contraseñas por parámetro `NoEcho`. | Con `LabRole` los permisos son amplios (restricción de Academy); Grafana va por HTTP sin TLS: restringir `AllowedCidr` o poner HTTPS si se publica. |
| Fiabilidad | Servicios administrados (S3, Lambda, Athena); `curated/` se regenera desde `raw/`; validación con rechazo controlado; contenedor con `restart: unless-stopped`. | Una sola EC2 sin alta disponibilidad: si cae, el tablero no responde hasta recrearla (minutos, desde la IaC). |
| Eficiencia de rendimiento | Parquet columnar + particiones; 4 consultas pequeñas por carga; Lambda de 512 MB. | t3.micro queda justa si se instala Jenkins en la misma máquina (usar t3.small o swap). |
| Optimización de costos | Grafana en vez de QuickSight, sin NAT, IP elástica como único costo fijo (≈ 3.65 USD), corte de 1 GB por consulta en el workgroup, resultados de Athena expiran a 7 días, EC2 apagable. Ver `docs/costos.md`. | 24×7 el total queda justo en 12 USD por el IPv4 público; hay que apagar la EC2 fuera de uso. |
| Sostenibilidad | Cómputo sin servidor bajo demanda, datos comprimidos, instancia pequeña apagada cuando no se usa. | La EC2 encendida sin uso consume recursos; depende de la disciplina del equipo para apagarla. |
