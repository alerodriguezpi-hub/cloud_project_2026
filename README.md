# Proyecto 5 · Dashboard de indicadores estudiantiles

Gestión de Tecnologías en la Nube 2026-2 (UNAL) · **Grupo 9** (`grupo9`)

## Ficha del caso

| | |
|---|---|
| **Proyecto** | 05 — Dashboard de indicadores estudiantiles |
| **Integrantes** | Alejandro Rodríguez Pineda (código: `<pendiente>`) · Andrés Felipe Cardona Molina (código: `<pendiente>`) |
| **Caso** | Coordinación decide con reportes manuales que nadie lee; deserción, promedios y uso de laboratorios viven en CSV dispersos. |
| **Actores** | Coordinador (decide) · Asistente (alimenta datos) · Comité (consume el tablero) |
| **Solución** | El asistente sube un CSV a S3 y todo se actualiza solo; el comité abre un link de Grafana, sin instalar nada. |
| **Datos** | Ficticios, generados por `scripts/generar_datos.py` (semilla fija). |
| **Costo mensual** | Estimado ≈ 6.7 USD (EC2 apagada fuera de horario + IP elástica; ≈ 12 USD a 24×7) · objetivo ≤ 12 USD · real: se mide en Cost Explorer con el tag `Proyecto=5` ([docs/costos.md](docs/costos.md)). |
| **URL de la demo** | **http://32.195.167.151** (puerto 80, IP elástica: no cambia entre sesiones del Learner Lab) |
| **Estado** | ✅ Desplegado en AWS Academy Learner Lab el 11-dic-2026 (stack `gtn-grupo9`, `us-east-1`). Bitácora: [docs/despliegue.md](docs/despliegue.md) |
| **Despliegue** | `EQUIPO=grupo9 LAB_ROLE_ARN=<arn> ./scripts/deploy.sh` → `aws cloudformation deploy --template-file build/main.packaged.yaml --stack-name gtn-grupo9 --capabilities CAPABILITY_NAMED_IAM` ([iac/README.md](iac/README.md)) |

### Historias de usuario

| ID | Historia | Cómo se cubre |
|---|---|---|
| [HU-01](docs/issues/HU-01.md) | Subir el CSV del periodo y que todo se actualice solo | S3 `raw/` → Lambda → Parquet en `curated/` |
| [HU-02](docs/issues/HU-02.md) | Ver la evolución de deserción por semestre | Gráfica de líneas (consulta `sql/01`) |
| [HU-03](docs/issues/HU-03.md) | Comparar uso de laboratorios por franja horaria | Mapa de calor franja × día (`sql/02`) |
| [HU-04](docs/issues/HU-04.md) | Entrar con un link, sin instalar nada | Grafana con acceso anónimo de solo lectura (puerto 80) |
| [HU-05](docs/issues/HU-05.md) | Operar dentro de ≤ 12 USD/mes (no funcional) | Grafana en EC2 apagable, Parquet, corte de 1 GB en Athena |
| [HU-06](docs/issues/HU-06.md) | Refresco programado (reto extra) | EventBridge → Lambda `reprocesar` + alarma de errores |
| [HU-07](docs/issues/HU-07.md) | Datos protegidos, solo el tablero público (no funcional) | Cifrado, solo-TLS, SG solo 80, sin SSH |

El tablero tiene 4 gráficas: deserción por semestre, mapa de calor de laboratorios, promedio por programa y horas de uso por laboratorio.

## Arquitectura

![Arquitectura](docs/arquitectura.png)

<details><summary>Versión Mermaid</summary>


```mermaid
flowchart LR
  A[Asistente] -->|sube CSV| R[(S3 raw/)]
  R -->|evento| L[Lambda: valida + Parquet]
  L --> C[(S3 curated/ periodo=AAAA-S)]
  EB[EventBridge] -->|refresco programado| L
  C --> G[Glue Catalog] --> AT[Athena] --> GR[Grafana en EC2 / Docker]
  GR -->|link solo lectura| U[Coordinador / Comité]
```

</details>

Diagrama editable para la exposición (draw.io): [docs/diagrama_arquitectura.drawio](docs/diagrama_arquitectura.drawio).
Decisiones justificadas y revisión contra los 6 pilares: [docs/decisiones.md](docs/decisiones.md) · [docs/arquitectura.md](docs/arquitectura.md).

## Decisiones (resumen; tabla completa en [docs/decisiones.md](docs/decisiones.md))

| Decisión | Elegimos | Alternativa descartada | Por qué |
|---|---|---|---|
| Visualización | Grafana OSS en EC2 t3.micro (Docker) | Amazon QuickSight | QuickSight ≈ 24 USD/mes por autor rompe el tope de 12 USD |
| Procesamiento | Lambda por evento de S3 | Script manual / Glue Job | El asistente solo sube el CSV; costo por invocación |
| Formato de datos | Parquet particionado + registro en Glue | CSV + crawler de Glue | Menor costo por consulta y sin pasos manuales |
| Acceso del comité | Rol anónimo *Viewer* en el puerto 80 | Usuarios de Grafana / VPN | Link directo, sin instalar nada y sin poder editar |
| Infraestructura | CloudFormation (`iac/main.yaml`) | Consola manual | Reproducible desde cero y revisada por PR + `cfn-lint` |

## Costos

Ver [docs/costos.md](docs/costos.md) (estimado vs real y optimizaciones) y [docs/finops.md](docs/finops.md) (costo por consulta de Athena).
Modelo de datos: [docs/modelo_datos.md](docs/modelo_datos.md).

## Estructura

```
.
├── CLAUDE.md                # contexto del proyecto para Claude Code
├── iac/                     # main.yaml (S3, Lambda, EventBridge, Glue/Athena, VPC, EC2+Grafana, alarma, Jenkins opcional) + README
├── src/lambda/handler.py    # validación CSV → Parquet particionado
├── scripts/                 # generar_datos.py · deploy.sh · generar_dashboard.py
├── data/                    # CSV ficticios generados
├── sql/                     # DDL y una consulta por gráfica
├── grafana/                 # datasource + dashboard provisionados
├── tests/                   # pytest + moto
├── docs/                    # modelo_datos · arquitectura · decisiones · costos · finops · issues
├── evidencias/              # laboratorios 01–06 y video de respaldo
├── docker-compose.yml · Dockerfile · Jenkinsfile
```

## Uso local

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/generar_datos.py      # regenera data/*.csv
pytest tests -q                      # prueba la Lambda con S3 simulado (moto)
cfn-lint iac/main.yaml -i W3002      # valida la plantilla (W3002: el empaquetado lo hace `package`)
```

## Despliegue en AWS Academy

**Ya está desplegado.** El tablero vive en http://32.195.167.151 y la guía completa está en
[docs/despliegue.md](docs/despliegue.md).

### Al iniciar cada sesión del Learner Lab

No hay que hacer nada. *Start Lab* vuelve a encender la EC2, la IP elástica mantiene la misma URL y Docker levanta
Grafana solo en 1 o 2 minutos. Si se quiere comprobar, en CloudShell:

```bash
cd /tmp && git clone -q https://github.com/alerodriguezpi-hub/cloud_project_2026 && cd cloud_project_2026
EQUIPO=grupo9 bash scripts/estado.sh        # enciende la EC2 si está apagada y verifica el tablero
```

La contraseña de admin de Grafana es un secreto en SSM Parameter Store y nunca queda en el repo:

```bash
aws ssm get-parameter --name /gtn/grupo9/grafana-admin-password --with-decryption --query Parameter.Value --output text
```

### Volver a desplegar (desde AWS CloudShell)

CloudShell usa las credenciales de la sesión del laboratorio. Trabaje en `/tmp`, porque el `$HOME` tiene solo 1 GB.

```bash
mkdir -p /tmp/gtn && cd /tmp/gtn && git clone -q https://github.com/alerodriguezpi-hub/cloud_project_2026 && cd cloud_project_2026
python3 -m venv /tmp/gtn/venv && . /tmp/gtn/venv/bin/activate && TMPDIR=/tmp pip install -q --no-cache-dir cfn-lint pandas numpy
EQUIPO=grupo9 LAB_ROLE_ARN=$(aws iam get-role --role-name LabRole --query Role.Arn --output text) ./scripts/deploy.sh
```

El script ejecuta lint, empaqueta la Lambda (`aws cloudformation package`), despliega el stack
(`aws cloudformation deploy ... --capabilities CAPABILITY_NAMED_IAM`), publica la configuración de Grafana y sube los CSV
de ejemplo. Si `CAPABILITY_NAMED_IAM` falla, confirme con el profesor y use `LabRole` (parámetro `LabRoleArn`).
Grafana queda disponible unos minutos después en la salida `GrafanaUrl` del stack. Redesplegar actualiza el mismo stack y
conserva la IP; solo destruirlo la libera.

### Demo (sustentación)

1. Abrir http://32.195.167.151 → se ven las 4 gráficas (2022-1 a 2024-2 y 2026-2).
2. Elegir un semestre que aún no aparezca (2026-2 ya se cargó en la prueba; use p. ej. 2025-1). En CloudShell:
   ```bash
   python scripts/generar_datos.py --periodo 2025-1 --salida build/demo
   aws s3 cp build/demo/indicadores_2025-1.csv s3://gtn-grupo9-634933776060-datos/raw/
   ```
3. La Lambda convierte a Parquet y registra el semestre en Glue. Recargar el tablero y confirmar que aparece el nuevo periodo. Si el CSV es inválido aparece en `rejected/`.
4. Reto extra: la regla de EventBridge reprocesa `raw/` cada día (`RefreshSchedule`).

## Equipo: lo que se hace a mano

Crear el repo desde la plantilla (`gtn-proyecto-<nombre>`), ramas + PRs (nada directo a `main`), abrir los issues
([docs/issues](docs/issues)), configurar el job de Jenkins, tomar las capturas de `evidencias/` y ensayar la sustentación. El despliegue ya está hecho (ver [docs/despliegue.md](docs/despliegue.md)).

## Estado de verificación

| Elemento | Estado |
|---|---|
| Generador de datos y Lambda (14 pruebas, moto) | ✅ pasan en local |
| `cfn-lint` de `iac/main.yaml` | ✅ sin errores (solo W3002 esperado, ignorado de forma explícita) |
| Despliegue real en AWS Academy | ✅ `CREATE_COMPLETE` en 2 min 2 s (11-dic-2026), ver [docs/despliegue.md](docs/despliegue.md) |
| Dashboard de Grafana contra Athena real | ✅ 4 gráficas con datos, acceso anónimo de solo lectura |
| HU-01 de punta a punta (subir CSV → tablero) | ✅ 2026-2 aparece en ~40 s |
| URL fija tras apagar/encender la EC2 | ✅ misma IP elástica, tablero OK |
| Capa `AWSSDKPandas` (ARN/versión por defecto) | ✅ versión 20 vigente en `us-east-1` (verificada al desplegar) |
| Jenkins en la EC2 (`InstalarJenkins=true`) y despliegue por el puerto 80 | ⚠️ **no probado** (Lab 04, pendiente en AWS) |
| Evidencias de laboratorios (capturas) | ⚠️ pendientes, ver [evidencias/](evidencias) |
