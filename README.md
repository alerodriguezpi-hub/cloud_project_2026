# Proyecto 5 · Dashboard de indicadores estudiantiles

Gestión de Tecnologías en la Nube 2026-2 (UNAL) · Equipo: `<nombre-del-equipo>` · Integrantes: `<hasta 3>`

## Ficha del caso

| | |
|---|---|
| **Caso** | Coordinación decide con reportes manuales que nadie lee; deserción, promedios y uso de laboratorios viven en CSV dispersos. |
| **Actores** | Coordinador (decide) · Asistente (alimenta datos) · Comité (consume el tablero) |
| **Solución** | El asistente sube un CSV a S3 y todo se actualiza solo; el comité abre un link de Grafana, sin instalar nada. |
| **Datos** | Ficticios, generados por `scripts/generar_datos.py` (semilla fija). |
| **Costo mensual** | ≈ 12 USD con la EC2 encendida 24×7; ≈ 4 USD apagándola fuera de horario (detalle en [docs/finops.md](docs/finops.md)). |
| **URL de la demo** | `<GrafanaUrl del stack, ver Outputs>` |

### Historias de usuario

| ID | Historia | Cómo se cubre |
|---|---|---|
| [HU-01](docs/issues/HU-01.md) | Subir el CSV del periodo y que todo se actualice solo | S3 `raw/` → Lambda → Parquet en `curated/` |
| [HU-02](docs/issues/HU-02.md) | Ver la evolución de deserción por semestre | Gráfica de líneas (consulta `sql/01`) |
| [HU-03](docs/issues/HU-03.md) | Comparar uso de laboratorios por franja horaria | Mapa de calor franja × día (`sql/02`) |
| [HU-04](docs/issues/HU-04.md) | Entrar con un link, sin instalar nada | Grafana con acceso anónimo de solo lectura |

El tablero tiene 4 gráficas: deserción por semestre, mapa de calor de laboratorios, promedio por programa y horas de uso por laboratorio.

## Arquitectura

```mermaid
flowchart LR
  A[Asistente] -->|sube CSV| R[(S3 raw/)]
  R -->|evento| L[Lambda: valida + Parquet]
  L --> C[(S3 curated/ periodo=AAAA-S)]
  EB[EventBridge] -->|refresco programado| L
  C --> G[Glue Catalog] --> AT[Athena] --> GR[Grafana en EC2 / Docker]
  GR -->|link solo lectura| U[Coordinador / Comité]
```

Diagrama editable para la exposición (draw.io): [docs/diagrama_arquitectura.drawio](docs/diagrama_arquitectura.drawio).
Decisiones justificadas y revisión contra los 6 pilares: [docs/arquitectura.md](docs/arquitectura.md).
Modelo de datos: [docs/modelo_datos.md](docs/modelo_datos.md).

## Estructura

```
.
├── CLAUDE.md                # contexto del proyecto para Claude Code
├── iac/main.yaml            # CloudFormation (S3, Lambda, EventBridge, Glue/Athena, VPC, EC2+Grafana)
├── src/lambda/handler.py    # validación CSV → Parquet particionado
├── scripts/                 # generar_datos.py · deploy.sh · generar_dashboard.py
├── data/                    # CSV ficticios generados
├── sql/                     # DDL y una consulta por gráfica
├── grafana/                 # datasource + dashboard provisionados
├── tests/                   # pytest + moto
├── docs/                    # modelo_datos · arquitectura · finops · issues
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

Requisitos: AWS CLI con credenciales del laboratorio en el entorno (nunca en el repo) y el ARN de `LabRole`.

```bash
EQUIPO=mi-equipo LAB_ROLE_ARN=arn:aws:iam::<cuenta>:role/LabRole ./scripts/deploy.sh
```

El script ejecuta lint, empaqueta la Lambda (`aws cloudformation package`), despliega el stack
(`aws cloudformation deploy ... --capabilities CAPABILITY_NAMED_IAM`), publica la configuración de Grafana y sube los CSV
de ejemplo. Si `CAPABILITY_NAMED_IAM` falla, confirme con el profesor y use `LabRole` (parámetro `LabRoleArn`).
Grafana queda disponible unos minutos después en la salida `GrafanaUrl` del stack.

### Demo (sustentación)

1. Abrir `GrafanaUrl` → se ven las 4 gráficas.
2. Generar/subir un CSV nuevo: `aws s3 cp data/indicadores_2024-2.csv s3://<BucketDatos>/raw/`
3. La Lambda convierte a Parquet; recargar el tablero y ver el cambio. Si el CSV es inválido aparece en `rejected/`.
4. Reto extra: la regla de EventBridge reprocesa `raw/` cada día (`RefreshSchedule`).

## Equipo: lo que se hace a mano

Crear el repo desde la plantilla (`gtn-proyecto-<nombre>`), ramas + PRs (nada directo a `main`), abrir los issues
([docs/issues](docs/issues)), configurar el job de Jenkins, desplegar y ensayar la sustentación.

## Estado de verificación

| Elemento | Estado |
|---|---|
| Generador de datos y Lambda (13 pruebas, moto) | ✅ pasan en local |
| `cfn-lint` de `iac/main.yaml` | ✅ sin errores (solo W3002 esperado, ignorado de forma explícita) |
| Despliegue real en AWS Academy | ⚠️ **no probado** (sin credenciales en este entorno) |
| Dashboard de Grafana contra Athena real | ⚠️ **no probado** |
| Capa `AWSSDKPandas` (ARN/versión por defecto) | ⚠️ verificar versión vigente antes de desplegar |
