# Imagen de Grafana con el plugin de Athena y el dashboard/datasource provisionados.
# docker-compose.yml monta la misma configuración como volumen; esta imagen existe para que el
# pipeline (Jenkins) construya un artefacto autocontenido y verificable.
FROM grafana/grafana-oss:11.2.2

ENV GF_INSTALL_PLUGINS=grafana-athena-datasource \
    GF_AUTH_ANONYMOUS_ENABLED=true \
    GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer \
    GF_USERS_ALLOW_SIGN_UP=false \
    GF_DASHBOARDS_DEFAULT_HOME_DASHBOARD_PATH=/var/lib/grafana/dashboards/indicadores.json

COPY --chown=472:0 grafana/provisioning /etc/grafana/provisioning
COPY --chown=472:0 grafana/dashboards /var/lib/grafana/dashboards

# La contraseña de admin y las variables ATHENA_* / AWS_REGION se entregan en tiempo de ejecución (.env).
EXPOSE 3000
