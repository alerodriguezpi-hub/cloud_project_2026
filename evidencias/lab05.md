# Lab 05 — Todo el entorno en CloudFormation

- IaC completa en [`iac/`](../iac) (`main.yaml` + `README.md`), validada con `cfn-lint` en cada PR.
- Despliegue: `EQUIPO=grupo9 LAB_ROLE_ARN=$(aws iam get-role --role-name LabRole --query Role.Arn --output text) ./scripts/deploy.sh` (CloudShell)

Despliegue real en el Learner Lab, 11-dic-2026 (horas UTC, CloudShell). Detalle en [docs/despliegue.md](../docs/despliegue.md).

| Prueba de reproducibilidad | Inicio | Fin | Duración |
|---|---|---|---|
| Crear stack, intento 1 | 03:47:34 | 03:49:16 | 1 min 42 s → `ROLLBACK_COMPLETE` (descripción inválida en una regla del Security Group) |
| Destruir el stack fallido (DELETE_COMPLETE) | ≈ 03:50 | ≈ 03:51:27 | < 2 min |
| Recrear desde cero tras el `fix(iac)` (CREATE_COMPLETE) | 03:51:34 | 03:53:36 | **2 min 2 s** |
| Tablero disponible tras recrear (`/api/health` 200, 4 gráficas con datos) | 03:53:36 | 03:55 | < 2 min |
| Apagar y encender la EC2 (misma URL, tablero OK) | 03:56:49 | 03:57:26 | 37 s |

Captura: `lab05-stack-create.png` _(pendiente)_
