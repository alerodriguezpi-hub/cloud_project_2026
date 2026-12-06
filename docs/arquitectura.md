# Arquitectura

## Diagrama

```mermaid
flowchart LR
  A[Asistente] -->|sube CSV| R[(S3 raw/)]
  R -->|evento ObjectCreated| L[Lambda procesar-csv<br/>valida + Parquet]
  L -->|CSV válido| C[(S3 curated/<br/>periodo=AAAA-S)]
  L -->|CSV inválido| X[(S3 rejected/)]
  EB[EventBridge<br/>reto extra] -->|reprocesar| L
  C --> G[Glue Catalog<br/>tabla indicadores]
  G --> AT[Athena<br/>workgroup]
  AT --> GR[Grafana en EC2 t3.micro<br/>Docker]
  GR -->|link solo lectura, puerto 80| U[Coordinador / Comité]
  L -.->|errores| CW[CloudWatch<br/>alarma + SNS opcional]
  J[Jenkins<br/>Lab 04] -.->|docker compose| GR
```

## Decisiones y justificación

> Tabla completa con alternativas descartadas y pilar asociado (formato de la rúbrica): [decisiones.md](decisiones.md).

| Requisito | Decisión | Justificación |
|---|---|---|
| Actualización automática (HU-01) | S3 → Lambda por evento | Sin servidores ni pasos manuales; el costo es por invocación. |
| Costo por consulta bajo | Parquet + partición por periodo + partition projection | Athena lee solo columnas y periodos necesarios; sin crawler ni `MSCK REPAIR`. |
| Presupuesto ≤ 12 USD | Grafana en EC2 t3.micro, no QuickSight | QuickSight ≈ 24 USD/mes por autor. Grafana cumple además el requisito de Docker. |
| Acceso por link (HU-04) | Grafana con rol anónimo *Viewer* | Sin instalar nada; admin protegido con contraseña. |
| Reproducibilidad | Todo en `iac/main.yaml` + `scripts/deploy.sh` | Un solo comando; cada cambio pasa por PR y `cfn-lint`. |
| Restricción de AWS Academy | Parámetro `LabRoleArn` (usa LabRole) o roles propios si vacío | Academy normalmente impide crear roles IAM. |
| Refresco programado | Regla de EventBridge → misma Lambda (`accion: reprocesar`) | Reutiliza código; regenera `curated/` desde `raw/`. |
| Datos inválidos | Copia a `rejected/` con motivo | El tablero nunca muestra datos sin validar. |

## Revisión contra los 6 pilares (Well-Architected)

1. **Excelencia operativa:** IaC completa, pipeline Jenkins (lint → pruebas → imagen → deploy), tags obligatorios, logs de
   Lambda en CloudWatch y alarma de errores de la Lambda (`AlarmaErroresLambda`, correo opcional por SNS).
2. **Seguridad:** buckets con bloqueo de acceso público, cifrado SSE-S3 y política de solo-TLS; sin SSH abierto (solo 80/tcp; 8080 solo desde la IP del equipo si se instala Jenkins);
   IMDSv2 obligatorio; EBS cifrado; roles propios de mínimo privilegio cuando no hay LabRole. *Brecha:* con `LabRole` los
   permisos son amplios (restricción de Academy) y Grafana es público por HTTP: restrinja `AllowedCidr` o ponga HTTPS.
3. **Fiabilidad:** servicios administrados (S3, Lambda, Athena) y datos regenerables desde `raw/`. *Brecha:* una sola EC2
   (sin alta disponibilidad); aceptable para un laboratorio y se recrea desde IaC en minutos.
4. **Eficiencia de desempeño:** Parquet columnar, particiones, 4 consultas pequeñas; Lambda 512 MB.
5. **Optimización de costos:** ver `docs/finops.md`; corte de 1 GB por consulta en el workgroup, resultados con expiración,
   EC2 apagable.
6. **Sostenibilidad:** servicios sin servidor bajo demanda, datos comprimidos, instancia pequeña apagada fuera de uso.

## Limitaciones conocidas

- El despliegue real en AWS **no se ha probado** desde este entorno (sin credenciales); sí se probó la Lambda con `moto`,
  el generador de datos, y la plantilla con `cfn-lint`.
- La capa `AWSSDKPandas` (pandas + pyarrow para Lambda) se referencia por ARN con versión fija; verifique la versión vigente
  en la documentación de AWS SDK for pandas para su región.
- El dashboard JSON y el datasource de Athena están provisionados pero no se renderizaron contra Athena real.
