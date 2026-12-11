# FinOps: costo mensual y costo por consulta

Presupuesto objetivo: **≤ 12 USD/mes**. Precios de referencia `us-east-1` (on-demand); confirme con la
[calculadora de precios de AWS](https://calculator.aws/) antes de la sustentación. AWS Academy descuenta de créditos.

## Costo mensual estimado

| Servicio | Supuesto | USD/mes |
|---|---|---|
| EC2 t3.micro (Grafana) | 0.0104 USD/h × 730 h (24×7) | 7.59 |
| EBS gp3 8 GB | 0.08 USD/GB-mes | 0.64 |
| IPv4 público de la EC2 | 0.005 USD/h × 730 h | 3.65 |
| S3 (raw + curated + resultados Athena) | < 1 MB de datos, 7 días de retención de resultados | ~0.00 |
| Lambda | ~10 invocaciones/mes, 512 MB, segundos cada una (capa gratuita) | 0.00 |
| EventBridge (regla programada) | 1 invocación/día | 0.00 |
| Glue Data Catalog | 1 base + 1 tabla (primer millón de objetos gratis) | 0.00 |
| Athena | ~2 000 consultas/mes (ver abajo) | ~0.10 |
| CloudWatch Logs + 1 alarma | logs de Lambda, pocos KB; 10 alarmas gratis | ~0.01 |
| **Total 24×7** | | **≈ 12.0** |
| **Total con EC2 apagada fuera de uso** (10 h/día, 22 días ≈ 220 h) | EC2 2.29 + IPv4 1.10 + EBS 0.64 + resto 0.11 | **≈ 4.1** |
| **Total desplegado (con IP elástica, 11-dic-2026)** | EC2 2.29 + IP elástica 3.65 (730 h) + EBS 0.64 + resto 0.11 | **≈ 6.7** |

**Lectura honesta:** encendida 24×7 el costo queda *justo en el límite* de 12 USD (el IPv4 público se cobra desde 2024).
La decisión de FinOps es **apagar la EC2 fuera de horario** (también lo exige AWS Academy cuando se apaga el laboratorio);
así el total baja a ~4 USD. Alternativas si se necesita 24×7: instancia `t4g.micro` (arm64, ~6.1 USD/mes en EC2) o
restringir el acceso por VPN/SSM y quitar el IPv4 público. QuickSight (~24 USD/mes por autor) queda descartado.

## Costo por consulta de Athena

Athena cobra **5 USD por TB escaneado, con un mínimo de 10 MB por consulta**.

| Escenario | Datos escaneados | Costo por consulta |
|---|---|---|
| CSV sin particionar (6 periodos ≈ 200 KB) | 200 KB → se factura el mínimo de 10 MB | 5 × 10/1 048 576 ≈ **0.00005 USD** |
| Parquet particionado (1 periodo ≈ 6 KB, solo columnas pedidas) | < 10 MB → mínimo | **≈ 0.00005 USD** |
| Escala real hipotética: 5 años × 100 MB/periodo en CSV (1 GB), consulta completa | 1 GB | ≈ **0.005 USD** |
| Misma escala en Parquet particionado (≈ 5× menos por compresión/columnas, filtrando 1 periodo) | ≈ 10 MB | ≈ **0.00005 USD** |

Con los datos de este lab el costo ya está en el mínimo facturable; la ventaja de **Parquet + particiones por periodo**
aparece al crecer los datos: la consulta lee solo la partición y las columnas necesarias (ver `sql/02` y `sql/04`,
que filtran por el último periodo). Cada carga del tablero ejecuta 4 consultas ≈ 0.0002 USD.

Controles: el workgroup `gtn-<equipo>` impone `BytesScannedCutoffPerQuery` = 1 GB (ninguna consulta descontrolada
puede costar más de ~0.005 USD) y los resultados expiran a los 7 días.

## Palancas de ahorro / riesgos

- Apagar la EC2 fuera de uso (mayor palanca). Desde el despliegue en el Learner Lab la EC2 tiene IP elástica
  (~3.65 USD/mes, se cobra también apagada), así la URL de Grafana no cambia al volver a encenderla.
- Mantener Parquet + particiones; no volver a consultar los CSV de `raw/` desde Athena.
- Si algo cambia (nueva instancia, nuevo servicio), actualizar esta tabla y el README.

## Escenario con Jenkins en la EC2 (Lab 04)

Si se despliega con `InstalarJenkins=true` se recomienda `t3.small` (0.0208 USD/h): ≈ 6.4 USD/mes apagando la
instancia fuera de uso (220 h), pero ≈ 19.5 USD/mes a 24×7, que **rompe el presupuesto**. Por eso Jenkins se usa
solo en las sesiones de trabajo. Resumen estimado vs real en [costos.md](costos.md).

## Verificación pendiente

Estas cifras son estimaciones por cálculo; **no se midieron en una cuenta real** porque el despliegue en AWS no se probó
desde este entorno. Tras el primer despliegue, revisar *Cost Explorer* filtrando por el tag `Proyecto=5`.
