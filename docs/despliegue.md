# Despliegue en AWS Academy Learner Lab (Grupo 9)

Registro del despliegue real del Proyecto 5 y guía para operarlo en cada sesión del Learner Lab.

## Estado actual

| Elemento | Valor |
|---|---|
| Cuenta / región | AWS Academy Learner Lab (curso 187687) · `us-east-1` |
| Stack | `gtn-grupo9` (`CREATE_COMPLETE`) |
| **URL del tablero** | **http://32.195.167.151** (IP elástica, no cambia entre sesiones) |
| EC2 de Grafana | `i-07b12d2d98996bfa4` · `t3.micro` |
| Bucket de datos | `gtn-grupo9-634933776060-datos` (`raw/`, `curated/`, `rejected/`, `_config/`) |
| Bucket de artefactos | `gtn-grupo9-634933776060-artefactos` (código empaquetado de la Lambda) |
| Glue / Athena | base `indicadores_estudiantiles`, tabla `indicadores`, workgroup `gtn-grupo9` |
| Lambda | `procesar-csv` (disparada por `raw/*.csv` y por la regla `gtn-grupo9-refresco`) |
| Alarma | `gtn-grupo9-errores-procesar-csv` |
| Contraseña admin de Grafana | Secreto en SSM Parameter Store: `/gtn/grupo9/grafana-admin-password` (SecureString) |
| Periodos cargados | 2022-1 a 2024-2 (datos de ejemplo) y 2026-2 (prueba de HU-01) |

## Qué hacer al iniciar cada sesión del Learner Lab

**Nada es obligatorio.** El tablero queda en la misma URL porque la EC2 tiene una IP elástica. Al terminar la sesión
(o al pulsar *End Lab*), el Learner Lab detiene la EC2. Al iniciar la siguiente sesión con *Start Lab*, el laboratorio la
vuelve a encender. Docker arranca Grafana solo (`restart: unless-stopped`), así que el tablero vuelve en 1 o 2 minutos.

Si el tablero no responde, ejecute la comprobación en CloudShell. Si la EC2 está apagada, el script la enciende:

```bash
cd /tmp && git clone -q https://github.com/alerodriguezpi-hub/cloud_project_2026 && cd cloud_project_2026
EQUIPO=grupo9 bash scripts/estado.sh
```

Para ver la contraseña de admin de Grafana:

```bash
aws ssm get-parameter --name /gtn/grupo9/grafana-admin-password --with-decryption --query Parameter.Value --output text
```

## Cómo se desplegó (paso a paso)

Todo se hizo desde **AWS CloudShell**, la terminal de la consola de AWS. CloudShell ya trae las credenciales temporales
de la sesión, así que no se copian llaves a ningún lado.

1. *Start Lab* en el Learner Lab → clic en **AWS** → abrir **CloudShell** en `us-east-1`.
2. Preparar el entorno en `/tmp`. El `$HOME` de CloudShell tiene solo 1 GB y ya estaba casi lleno:
   ```bash
   mkdir -p /tmp/gtn && cd /tmp/gtn
   git clone -q https://github.com/alerodriguezpi-hub/cloud_project_2026 && cd cloud_project_2026
   python3 -m venv /tmp/gtn/venv && . /tmp/gtn/venv/bin/activate
   TMPDIR=/tmp pip install -q --no-cache-dir cfn-lint pandas numpy
   ```
3. Desplegar con `LabRole`. Academy no deja crear roles IAM:
   ```bash
   export EQUIPO=grupo9
   export LAB_ROLE_ARN=$(aws iam get-role --role-name LabRole --query Role.Arn --output text)
   ./scripts/deploy.sh
   ```
   El script hace todo esto:
   - Valida la plantilla.
   - Crea el bucket de artefactos y empaqueta la Lambda.
   - Despliega el stack.
   - Publica la configuración de Grafana en `_config/`.
   - Sube los 6 CSV de ejemplo, que la Lambda convierte a Parquet.

   La contraseña de Grafana se toma de SSM o se genera y se guarda allí.
4. Verificar:
   ```bash
   EQUIPO=grupo9 bash scripts/estado.sh
   ```

## Bitácora (11 de diciembre de 2026, hora UTC)

| Hora | Paso | Resultado |
|---|---|---|
| 03:44 | Comprobar credenciales en CloudShell | `ExpiredToken`: un `~/.aws/credentials` viejo (27 nov) tapaba las credenciales de la sesión. Se renombró a `credentials.vencidas-2026-11-27`. |
| 03:45 | Inventario de la cuenta | No existía ningún recurso del proyecto (sin buckets ni stack `gtn-grupo9`). Ya había otras 7 EC2 encendidas en la cuenta, que no son de este stack y no se tocaron. |
| 03:46 | Primer intento | `No space left on device`: el `$HOME` de CloudShell (1 GB) estaba lleno. Se movió todo a `/tmp`. |
| 03:47–03:49 | Despliegue 1 | `ROLLBACK_COMPLETE`: EC2 rechazó la descripción de una regla del Security Group por contener `->`. `cfn-lint` no lo detecta. Corregido en el commit `fix(iac)`. |
| 03:51–03:53 | Despliegue 2 (desde cero) | `CREATE_COMPLETE` en **2 min 2 s**. 6 CSV procesados a Parquet. |
| 03:55 | Athena | `SELECT periodo, count(*) ...` → 6 periodos × 432 filas, `SUCCEEDED`. |
| 03:55 | Grafana | `/api/health` 200. Fuente de datos Athena OK. Las 4 gráficas devuelven datos con acceso anónimo (sin iniciar sesión). |
| 03:56–03:57 | Prueba de reinicio | EC2 detenida (18 s) y encendida (18 s). Misma IP `32.195.167.151` y las 4 gráficas responden. |
| 03:58 | HU-01 de punta a punta | Se subió `indicadores_2026-2.csv` a `raw/`. A los 40 s aparece `curated/periodo=2026-2/` y la gráfica de deserción pasa de 6 a 7 semestres. |
| 03:59 | Monitoreo | Alarma de la Lambda en `OK`. Regla de EventBridge `ENABLED`, `rate(1 day)`. |
| 04:07 | Redespliegue con el mismo script | `EXIT=0` sin cambios en el stack; la contraseña se reutilizó desde SSM. `estado.sh` reporta stack, EC2, tablero (HTTP 200) y 7 periodos. |

## Problemas encontrados y cómo evitarlos

| Problema | Causa | Solución |
|---|---|---|
| `ExpiredToken` en CloudShell | `~/.aws/credentials` con llaves de una sesión anterior | No guardar llaves en CloudShell. Si existe el archivo, renombrarlo. CloudShell usa las credenciales de la sesión. |
| `No space left on device` | `$HOME` de CloudShell limitado a 1 GB | Clonar y crear el entorno virtual en `/tmp` (se borra al cerrar CloudShell, pero sobra espacio). |
| Rollback en `GrafanaSecurityGroup` | Descripción de regla con caracteres no permitidos (`>`) | Usar solo `a-zA-Z0-9. _-:/()#,@[]+=&;{}!$*` en descripciones de reglas. |
| La URL cambiaba al reiniciar | IP pública dinámica de la EC2 | IP elástica `GrafanaEip` en la plantilla. |
| El navegador fuerza `https://` | Algunos navegadores intentan HTTPS primero | Escribir la URL completa con `http://`. Grafana se sirve por HTTP en el puerto 80 (riesgo aceptado en `evidencias/lab06.md`). |

## Presupuesto del Learner Lab

Al iniciar esta sesión la cuenta ya había usado **18,9 USD de 50 USD**, en buena parte por otras 7 EC2 encendidas que no
pertenecen a este stack (3 son `t3.medium`). El stack `gtn-grupo9` cuesta unos 6,7 USD/mes (ver
[costos.md](costos.md)). Si esas otras instancias ya no se usan, apagarlas es lo que más ahorra.

## Destruir el entorno (solo al final del curso)

```bash
aws s3 rm s3://gtn-grupo9-634933776060-datos --recursive
aws s3 rm s3://gtn-grupo9-634933776060-athena --recursive
aws cloudformation delete-stack --stack-name gtn-grupo9
aws cloudformation wait stack-delete-complete --stack-name gtn-grupo9
```

Al destruir el stack se libera la IP elástica. Un despliegue nuevo recibe otra IP y hay que actualizar la URL en este
documento y en el README.
