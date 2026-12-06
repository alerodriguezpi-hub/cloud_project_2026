# Lab 06 — Auditoría de seguridad del propio proyecto

Revisión de IAM, puertos, cifrado en tránsito y en reposo, y credenciales. Fix en el PR: _(enlazar PR #)_

| # | Área | Hallazgo | Riesgo | Corrección | Estado |
|---|---|---|---|---|---|
| 1 | Cifrado en tránsito | El bucket de resultados de Athena no exigía TLS (el de datos sí). | Medio | `AthenaResultsBucketPolicy` con Deny si `aws:SecureTransport=false` (commit `fix(seguridad)`). | ✅ Corregido |
| 2 | Puertos | Jenkins (8080) quedaría expuesto a Internet al instalarlo en la EC2. | Alto | Regla `JenkinsIngress` condicional, solo desde `JenkinsCidr` (cerrado por defecto). | ✅ Corregido |
| 3 | Monitoreo | No había alarmas: un error de la Lambda pasaba desapercibido. | Bajo | `AlarmaErroresLambda` + SNS opcional (`AlarmEmail`). | ✅ Corregido |
| 4 | Puertos | SSH no está abierto; solo 80/tcp. | — | Sin cambios (ya cumplía). | ✅ OK |
| 5 | Cifrado en reposo | Buckets con SSE-S3, EBS cifrado, resultados de Athena cifrados. | — | Sin cambios (ya cumplía). | ✅ OK |
| 6 | Credenciales | Búsqueda de `AKIA`, secretos y contraseñas en el repo: sin hallazgos. Contraseña de Grafana por parámetro `NoEcho` y `.env` con permisos 600/640. | — | Sin cambios. | ✅ OK |
| 7 | IMDS | Metadatos de la instancia con IMDSv2 obligatorio (`HttpTokens: required`). | — | Sin cambios. | ✅ OK |
| 8 | IAM | Con `LabRole` (AWS Academy) los permisos son amplios y no se pueden reducir. | Medio | Fuera de Academy la plantilla crea roles de mínimo privilegio (`LambdaRolePropio`, `GrafanaRolePropio`). | ⚠️ Aceptado (restricción del entorno) |
| 9 | Cifrado en tránsito | Grafana se sirve por HTTP sin TLS. | Medio | Restringir `AllowedCidr` a la red de la universidad para la demo; HTTPS con ALB+ACM se descarta por costo (~16 USD/mes). | ⚠️ Aceptado |
