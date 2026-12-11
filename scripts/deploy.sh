#!/usr/bin/env bash
# Despliegue reproducible sin pasos manuales: lint -> package -> deploy -> subir config de Grafana.
#
# Uso:
#   EQUIPO=mi-equipo LAB_ROLE_ARN=arn:aws:iam::<cuenta>:role/LabRole ./scripts/deploy.sh
#
# Variables:
#   EQUIPO                (obligatoria) nombre del equipo en minúsculas
#   LAB_ROLE_ARN          ARN de LabRole en AWS Academy (vacío = la plantilla crea roles propios)
#   GRAFANA_ADMIN_PASSWORD  si falta, se genera una aleatoria y se imprime una sola vez
#   INSTALAR_JENKINS, JENKINS_CIDR, INSTANCE_TYPE  opciones de la EC2
#   AWS_REGION            default us-east-1
# Las credenciales de AWS vienen del entorno/perfil de AWS CLI; este script nunca las guarda.
set -euo pipefail

: "${EQUIPO:?Defina EQUIPO (ej. EQUIPO=mi-equipo)}"
REGION="${AWS_REGION:-us-east-1}"
STACK="gtn-${EQUIPO}"
INSTALAR_JENKINS="${INSTALAR_JENKINS:-false}"
TIPO_PREDETERMINADO=t3.micro
if [[ "$INSTALAR_JENKINS" == true ]]; then
  TIPO_PREDETERMINADO=t3.small
fi
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RAIZ"

# Contraseña de admin de Grafana: se guarda como secreto en SSM Parameter Store (SecureString) para no
# perderla ni cambiarla en cada redespliegue. Orden: variable de entorno > SSM > nueva aleatoria.
PARAM_CLAVE="/gtn/${EQUIPO}/grafana-admin-password"
GENERADA=""
if [[ -z "${GRAFANA_ADMIN_PASSWORD:-}" ]]; then
  GRAFANA_ADMIN_PASSWORD="$(aws ssm get-parameter --name "$PARAM_CLAVE" --with-decryption \
    --query Parameter.Value --output text --region "$REGION" 2>/dev/null || true)"
fi
if [[ -z "${GRAFANA_ADMIN_PASSWORD:-}" ]]; then
  GRAFANA_ADMIN_PASSWORD="$(openssl rand -base64 18 | tr -d '/+=' | cut -c1-20)"
  GENERADA="1"
fi
aws ssm put-parameter --name "$PARAM_CLAVE" --type SecureString --overwrite \
  --description "Admin de Grafana del stack gtn-${EQUIPO}" --value "$GRAFANA_ADMIN_PASSWORD" \
  --region "$REGION" >/dev/null

echo ">> cfn-lint"
cfn-lint iac/main.yaml -i W3002   # W3002: Code local, lo resuelve `package`

echo ">> Empaquetando Lambda"
# Un bucket de artefactos por cuenta/región, creado una sola vez.
ARTEFACTOS="gtn-${EQUIPO}-$(aws sts get-caller-identity --query Account --output text)-artefactos"
if ! aws s3api head-bucket --bucket "$ARTEFACTOS" 2>/dev/null; then
  if [[ "$REGION" == "us-east-1" ]]; then
    aws s3api create-bucket --bucket "$ARTEFACTOS" --region "$REGION"
  else
    aws s3api create-bucket --bucket "$ARTEFACTOS" --region "$REGION" \
      --create-bucket-configuration "LocationConstraint=$REGION"
  fi
  aws s3api put-public-access-block --bucket "$ARTEFACTOS" --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
fi
mkdir -p build
aws cloudformation package --template-file iac/main.yaml \
  --s3-bucket "$ARTEFACTOS" --output-template-file build/main.packaged.yaml --region "$REGION"

echo ">> Desplegando stack $STACK"
aws cloudformation deploy \
  --template-file build/main.packaged.yaml \
  --stack-name "$STACK" \
  --capabilities CAPABILITY_NAMED_IAM \
  --region "$REGION" \
  --parameter-overrides "Equipo=${EQUIPO}" "LabRoleArn=${LAB_ROLE_ARN:-}" "GrafanaAdminPassword=${GRAFANA_ADMIN_PASSWORD}" \
    "InstalarJenkins=${INSTALAR_JENKINS}" "JenkinsCidr=${JENKINS_CIDR:-127.0.0.1/32}" \
    "InstanceType=${INSTANCE_TYPE:-$TIPO_PREDETERMINADO}" \
  --tags Curso=GTN-2026-2 "Equipo=${EQUIPO}" Proyecto=5 Ambiente=lab

echo ">> Publicando configuración de Grafana (la EC2 la sincroniza cada 5 min)"
BUCKET="$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='BucketDatos'].OutputValue" --output text)"
aws s3 sync grafana/ "s3://${BUCKET}/_config/grafana/" --delete --region "$REGION"
aws s3 cp docker-compose.yml "s3://${BUCKET}/_config/docker-compose.yml" --region "$REGION"

echo ">> Datos de ejemplo (HU-01: subir CSV dispara Lambda -> Parquet)"
python3 scripts/generar_datos.py --salida data >/dev/null
for csv in data/indicadores_*.csv; do
  if ! aws s3api head-object --bucket "$BUCKET" --key "raw/${csv##*/}" --region "$REGION" >/dev/null 2>&1; then
    aws s3 cp "$csv" "s3://${BUCKET}/raw/" --region "$REGION"
  fi
done

echo
aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query "Stacks[0].Outputs[].[OutputKey,OutputValue]" --output table
[[ -n "$GENERADA" ]] && echo "Se generó una contraseña nueva de admin de Grafana y quedó en SSM: ${PARAM_CLAVE}"
echo "Para verla: aws ssm get-parameter --name ${PARAM_CLAVE} --with-decryption --query Parameter.Value --output text"
echo "Listo. Grafana tarda ~3-5 min en estar disponible tras crear la instancia."
