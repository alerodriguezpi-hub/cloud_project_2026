# Costos (FinOps)

Grupo 9 · Proyecto 5. Precios de referencia `us-east-1` on-demand. Detalle del cálculo y costo por consulta de Athena
en [finops.md](finops.md). La columna **Real** se llena después del primer despliegue con *Cost Explorer* filtrando por
el tag `Proyecto=5` (y `Equipo=grupo9`).

| Concepto | Estimado (USD/mes) | Real (USD/mes) | Diferencia y causa |
|---|---|---|---|
| EC2 t3.micro (Grafana), 220 h/mes | 2.29 | _pendiente_ | Desplegada el 11-dic-2026. |
| IP elástica (IPv4 público), 730 h/mes | 3.65 | _pendiente_ | Se cobra 0.005 USD/h también con la EC2 apagada; a cambio la URL no cambia entre sesiones (antes 1.10 con IP dinámica 220 h). |
| EBS gp3 8 GB | 0.64 | _pendiente_ | Se cobra aunque la EC2 esté apagada. |
| S3 (raw + curated + resultados Athena) | ~0.00 | _pendiente_ | < 1 MB de datos ficticios. |
| Lambda (~10 invocaciones/mes) | 0.00 | _pendiente_ | Capa gratuita. |
| EventBridge (1 ejecución/día) | 0.00 | _pendiente_ | |
| Glue Data Catalog (1 base, 1 tabla) | 0.00 | _pendiente_ | Primer millón de objetos gratis. |
| Athena (~2 000 consultas/mes) | ~0.10 | _pendiente_ | Mínimo de 10 MB por consulta. |
| CloudWatch (logs + 1 alarma) | ~0.01 | _pendiente_ | Las 10 primeras alarmas estándar son gratis. |
| SNS (correo de alarma, opcional) | 0.00 | _pendiente_ | 1 000 correos/mes gratis. |
| **Total escenario elegido (EC2 apagada fuera de uso + IP elástica)** | **≈ 6.7** | _pendiente_ | Sube ≈ 2.55 USD respecto al diseño inicial (≈ 4.1) por la IP fija. Sigue bajo el tope de 12. |
| Referencia: EC2 24×7 | ≈ 12.0 | — | Justo en el límite por el IPv4 público (igual con o sin IP elástica). |
| Referencia: con Jenkins en la EC2 (t3.small, 220 h/mes) | ≈ 9.0 | — | t3.small 4.58 + IP elástica 3.65 + EBS 0.64 + resto 0.11 ≈ 9.0 con la IP fija. A 24×7 serían ≈ 19.5 USD: **no** dejar Jenkins encendido todo el mes. |

**Optimizaciones aplicadas:**
- Grafana OSS en EC2 en lugar de QuickSight (≈ 24 USD/mes por autor).
- Parquet + partición por periodo + registro en Glue por la Lambda: cada consulta escanea lo mínimo.
- Workgroup de Athena con corte de 1 GB por consulta y resultados que expiran a los 7 días.
- VPC sin NAT Gateway (≈ 32 USD/mes evitados). Se agregó una IP elástica (+2.55 USD/mes) para que la URL del comité no cambie en cada sesión del Learner Lab: costo aceptado a cambio de no tener pasos manuales.
- EC2 apagada fuera de horario (la mayor palanca: de ≈ 12 a ≈ 4 USD/mes).
- Jenkins solo se instala si se activa `InstalarJenkins=true`, y se apaga junto con la EC2.

**Presupuesto objetivo del enunciado:** USD 12/mes. **Estimado del escenario elegido:** ≈ USD 6.7/mes.
