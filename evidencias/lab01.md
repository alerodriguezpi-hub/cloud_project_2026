# Lab 01 — Consola AWS y calculadora de costos

**Presupuesto objetivo del proyecto (enunciado 5):** ≤ 12 USD/mes.

Captura de la estimación en AWS Pricing Calculator: `lab01-pricing-calculator.png` _(pendiente)_ · enlace público de la estimación: _(pendiente)_

| Servicio | Configuración | USD/mes |
|---|---|---|
| Amazon EC2 | t3.micro Linux, us-east-1, 220 h/mes (apagada fuera de uso) | 2.29 |
| IP elástica (IPv4 público) | 1 dirección, 730 h/mes (se cobra también con la EC2 apagada) | 3.65 |
| Amazon EBS | gp3, 8 GB | 0.64 |
| Amazon S3 | Standard, < 1 GB, pocas solicitudes | 0.00 |
| AWS Lambda | ~10 invocaciones/mes, 512 MB | 0.00 |
| Amazon EventBridge | 1 regla programada diaria | 0.00 |
| AWS Glue Data Catalog | 1 base, 1 tabla | 0.00 |
| Amazon Athena | ~2 000 consultas/mes al mínimo de 10 MB | 0.10 |
| Amazon CloudWatch | logs de Lambda + 1 alarma | 0.01 |
| **Total** | | **≈ 6.69** |

Escenario 24×7 como referencia: ≈ 12 USD/mes (detalle en `docs/finops.md`).
