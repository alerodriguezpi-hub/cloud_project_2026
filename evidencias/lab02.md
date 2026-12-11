# Lab 02 — Servidor propio: EC2 + puertos

**URL pública:** http://32.195.167.151 (IP elástica `GrafanaEip`, fija entre sesiones del Learner Lab) · Captura: `lab02-ec2-pagina.png` _(pendiente)_

## ¿Por qué el Security Group solo abre lo necesario?

| Puerto | Origen | Motivo |
|---|---|---|
| 80/tcp | `AllowedCidr` (por defecto 0.0.0.0/0) | El comité entra al tablero con un link y sin instalar nada (HU-04). Grafana corre en el contenedor en el 3000 y Docker lo publica en el 80. |
| 8080/tcp | `JenkinsCidr` (por defecto cerrado: 127.0.0.1/32) | Solo existe si `InstalarJenkins=true`, y solo desde la IP pública del equipo. |
| 22/tcp | — | **Cerrado.** No hace falta SSH: la instancia se configura sola con UserData y se administra por la consola/SSM. Así no hay llaves que filtrar ni fuerza bruta. |

Todo lo demás está cerrado por defecto (el SG niega lo que no se permite explícitamente). Las salidas quedan abiertas
porque la instancia descarga paquetes y consulta Athena/S3.
