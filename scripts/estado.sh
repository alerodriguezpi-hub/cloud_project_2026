#!/usr/bin/env bash
# Estado del despliegue al iniciar una sesión del Learner Lab (no cambia nada salvo encender la EC2 si está apagada).
#
# Uso (CloudShell o cualquier terminal con credenciales del laboratorio):
#   EQUIPO=grupo9 bash scripts/estado.sh
#
# Muestra: estado del stack, estado de la EC2 (la enciende si está detenida), URL fija del tablero,
# salud de Grafana y los periodos cargados en S3.
set -euo pipefail

EQUIPO="${EQUIPO:-grupo9}"
REGION="${AWS_REGION:-us-east-1}"
STACK="gtn-${EQUIPO}"

salida() {
  aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}

echo ">> Stack $STACK: $(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
  --query 'Stacks[0].StackStatus' --output text)"

ID="$(salida GrafanaInstanceId)"
URL="$(salida GrafanaUrl)"
BUCKET="$(salida BucketDatos)"
ESTADO="$(aws ec2 describe-instances --instance-ids "$ID" --region "$REGION" \
  --query 'Reservations[0].Instances[0].State.Name' --output text)"
echo ">> EC2 $ID: $ESTADO"
if [[ "$ESTADO" == "stopped" ]]; then
  echo "   Encendiendo la EC2..."
  aws ec2 start-instances --instance-ids "$ID" --region "$REGION" >/dev/null
  aws ec2 wait instance-running --instance-ids "$ID" --region "$REGION"
fi

echo ">> Tablero: $URL"
for _ in $(seq 1 36); do
  if curl -fs -m 3 "$URL/api/health" >/dev/null; then
    echo "   Grafana responde (HTTP 200)"; break
  fi
  sleep 5
done
curl -fs -m 3 "$URL/api/health" >/dev/null || echo "   Grafana aún no responde; espere 1-2 min y vuelva a ejecutar."

echo ">> Periodos en curated/:"
aws s3 ls "s3://${BUCKET}/curated/" --region "$REGION" | awk '{print "   " $2}'
echo ">> Contraseña admin: aws ssm get-parameter --name /gtn/${EQUIPO}/grafana-admin-password --with-decryption --query Parameter.Value --output text"
