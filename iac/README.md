# IaC — CloudFormation (Grupo 9 · Proyecto 5)

`main.yaml` crea **todo** el entorno: S3 (data lake + resultados de Athena), Lambda, EventBridge, Glue/Athena,
VPC + EC2 con Docker/Grafana, alarma de CloudWatch y, opcionalmente, Jenkins. Región: `us-east-1`.

## Convenciones
- YAML, `Parameters` para todo lo variable y `Outputs` para lo que se consume (URL, bucket, workgroup).
- Tags obligatorios en todos los recursos que los admiten: `Curso: GTN-2026-2`, `Equipo: grupo9`, `Proyecto: 5`,
  `Ambiente: lab` (además `deploy` los propaga con `--tags`).
- Validar antes de cada PR: `cfn-lint iac/main.yaml -i W3002` (W3002: el `Code` local lo resuelve `package`). El CI lo corre igual.

## Parámetros principales
| Parámetro | Default | Uso |
|---|---|---|
| `Equipo` | — | `grupo9`; se usa en nombres de recursos y tags |
| `LabRoleArn` | vacío | ARN de `LabRole` en AWS Academy (vacío = crea roles propios de mínimo privilegio) |
| `GrafanaAdminPassword` | — | Contraseña del admin de Grafana (`NoEcho`; la genera `scripts/deploy.sh` si falta) |
| `InstanceType` | `t3.micro` | `t3.small` si `InstalarJenkins=true` |
| `AllowedCidr` | `0.0.0.0/0` | Quién ve el tablero por el puerto 80 |
| `InstalarJenkins` / `JenkinsCidr` | `false` / cerrado | Lab 04: Jenkins en la EC2 (8080) solo desde la IP del equipo |
| `AlarmEmail` | vacío | Correo para la alarma de errores de la Lambda |
| `RefreshSchedule` / `RefreshState` | `rate(1 day)` / `ENABLED` | Reto extra: refresco con EventBridge |

## Desplegar desde cero
```bash
# Credenciales del laboratorio en el entorno (nunca en el repo)
EQUIPO=grupo9 LAB_ROLE_ARN=arn:aws:iam::<cuenta>:role/LabRole ./scripts/deploy.sh
```
El script hace `cfn-lint` → `aws cloudformation package` (sube el código de la Lambda) → deploy → publica la config de
Grafana → sube los CSV de ejemplo. Equivale a:
```bash
aws cloudformation package --template-file iac/main.yaml --s3-bucket <bucket-artefactos> \
  --output-template-file build/main.packaged.yaml
aws cloudformation deploy --template-file build/main.packaged.yaml --stack-name gtn-grupo9 \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides Equipo=grupo9 LabRoleArn=<arn> GrafanaAdminPassword=<clave>
```
Con Jenkins (Lab 04), ejecutar el mismo script con `INSTALAR_JENKINS=true JENKINS_CIDR=<su-ip>/32`.
Por defecto, el script elige `t3.small` en ese modo. La EC2 reintenta la carga inicial de Grafana cada cinco minutos hasta iniciar el contenedor.

La Lambda necesita `glue:GetTable` y `glue:CreatePartition` con el rol de ejecución. Si se actualiza un stack que usaba
proyección, el próximo reproceso de EventBridge registra en Glue los semestres históricos desde `raw/`.
La tabla puede mostrar resultados parciales hasta que se complete ese reproceso.

## Detener (ahorro diario)
```bash
ID=$(aws cloudformation describe-stacks --stack-name gtn-grupo9 \
  --query "Stacks[0].Outputs[?OutputKey=='GrafanaInstanceId'].OutputValue" --output text)
aws ec2 stop-instances --instance-ids "$ID"     # apagar
aws ec2 start-instances --instance-ids "$ID"    # encender (la IP pública y GrafanaUrl cambian)
```

## Destruir (siempre al terminar la sesión de trabajo)
```bash
BUCKET=$(aws cloudformation describe-stacks --stack-name gtn-grupo9 \
  --query "Stacks[0].Outputs[?OutputKey=='BucketDatos'].OutputValue" --output text)
aws s3 rm "s3://$BUCKET" --recursive                       # CloudFormation no borra buckets con objetos
aws s3 rm "s3://gtn-grupo9-<cuenta>-athena" --recursive
aws cloudformation delete-stack --stack-name gtn-grupo9
aws cloudformation wait stack-delete-complete --stack-name gtn-grupo9
```
Prueba de reproducibilidad (Lab 05): destruir y volver a desplegar, anotando los tiempos en `evidencias/lab05.md`.

## Costo estimado del stack
≈ **4.1 USD/mes** con la EC2 apagada fuera de uso (≈ 12 USD a 24×7). Con Jenkins en t3.small ≈ 6.4 USD/mes en
horario de trabajo. Detalle en [docs/costos.md](../docs/costos.md) y [docs/finops.md](../docs/finops.md).
