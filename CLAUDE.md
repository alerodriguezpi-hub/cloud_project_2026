# Proyecto 5 · Dashboard de indicadores estudiantiles

> Documento de contexto para usar con Claude local (Claude Code). Colóquelo como `CLAUDE.md` en la raíz del repositorio del equipo (`gtn-proyecto-<nombre>`) y pida a Claude que ejecute las tareas de la sección 6, una por una.

## 1. Contexto del curso

- Curso: Gestión de Tecnologías en la Nube 2026-2 (UNAL). Repo del curso: https://github.com/cesarpalacios/gestion-cloud-2026-2
- Plantilla de equipo: https://github.com/cesarpalacios/gtn-plantilla-equipo
- Equipos de máximo 3 personas. Cada equipo hace un solo proyecto. Nosotros: **Proyecto 5**.
- Stack del curso: AWS (cuenta AWS Academy), Docker, CloudFormation (YAML), Jenkins (CI/CD). GitHub solo para repo, issues y PRs.
- Reglas de Git: ramas + Pull Requests, nada directo a `main`. Cada hito se entrega cerrando su issue. El pipeline valida con `cfn-lint`, construye la imagen Docker y despliega.
- El README del equipo es la carta de presentación: ficha del caso, arquitectura, costo mensual y URL de la demo.

## 2. Enunciado del Proyecto 5

**Caso:** Coordinación toma decisiones con reportes manuales que nadie lee. Los datos de deserción, promedios y uso de laboratorios viven en CSV dispersos por correo. Quieren un tablero actualizado que responda preguntas concretas y que cualquier asistente pueda mantener sin programar.

**Actores:** Coordinador (decide) · Asistente (alimenta datos) · Comité (consume el tablero).

**Historias de usuario:**

- HU-01: Como asistente, quiero subir el CSV del periodo y que todo se actualice solo, para no armar reportes a mano.
- HU-02: Como coordinador, quiero ver la evolución de deserción por semestre, para decidir dónde intervenir.
- HU-03: Como coordinador, quiero comparar el uso de laboratorios por franja horaria, para reorganizar la programación.
- HU-04: Como comité, quiero entrar al tablero con un link y sin instalar nada, para revisarlo en reunión.

**Requisitos cloud:** S3 (data lake crudo) · Athena · Lambda (procesamiento) · QuickSight o Grafana en EC2 · CloudFormation.

**Restricciones:** datos ficticios generados por script · pipeline reproducible sin pasos manuales · presupuesto objetivo ≤ 12 USD/mes.

**Entregables clave:** dashboard con 4+ gráficas útiles · modelo de datos documentado · costo por consulta estimado.

**Reto extra:** actualización programada (EventBridge).

## 3. Hitos y calificación

| Semana | Hito | Entrega |
|---|---|---|
| 5 | Ficha del caso | Equipo, proyecto, caso, costo estimado |
| 6-7 | Servicio en línea | Servidor propio en AWS + app en Docker |
| 9-10 | Arquitectura (Nota 2, 20%) | Diagrama, decisiones, revisión contra los 6 pilares |
| 11-12 | Automatización | Pipeline CI/CD + todo el entorno en CloudFormation |
| 13-14 | Seguridad y costos | Auditoría de permisos + informe FinOps |
| 16 | Sustentación (Nota 3, 20%) | Demo en vivo desde el README |

**Requisitos de la IaC:**

- Todo en `iac/` como templates YAML de CloudFormation, con Parámetros y Outputs. Idealmente un template principal anidado o con stacks por capa (red, cómputo, datos).
- Tags obligatorios en todos los recursos: `Curso: GTN-2026-2`, `Equipo: <nombre>`, `Proyecto: 5`, `Ambiente: lab`.
- Debe reproducirse desde cero con: `aws cloudformation deploy --template-file iac/main.yaml --stack-name gtn-<equipo> --capabilities CAPABILITY_NAMED_IAM`
- Cada cambio de infraestructura pasa por PR (el CI corre `cfn-lint`).

## 4. Decisiones de arquitectura

Estas decisiones son propuesta del equipo, no requisitos del curso. Se pueden cambiar si el profesor lo indica.

```
CSV --> S3 raw/ --(evento)--> Lambda --> S3 curated/ (Parquet, particionado por periodo)
                                              |
                                        Glue Catalog / tablas Athena
                                              |
                                           Athena
                                              |
                              Grafana en EC2 t3.micro (Docker)  --> link solo lectura
EventBridge (reto extra) --> dispara refresco programado
```

- **Parquet + particiones por periodo:** reduce el costo por consulta de Athena (~5 USD por TB escaneado).
- **Grafana en EC2 en vez de QuickSight:** QuickSight cuesta ~24 USD/mes por autor y rompe el presupuesto de 12 USD. Además Grafana cumple el requisito de Docker.
- **Bloqueo de acceso público y cifrado** en todos los buckets.

## 5. Cuidados con AWS Academy

- Normalmente no permite crear roles IAM propios. Si `CAPABILITY_NAMED_IAM` falla, usar el rol existente `LabRole` (parámetro del template con su ARN) en Lambda y EC2. Confirmar con el profesor.
- Región habitual: `us-east-1`.
- La sesión del laboratorio se apaga. Apagar la EC2 cuando no se use para ahorrar créditos.
- QuickSight suele no estar disponible. Verificar antes de depender de él.
- Nunca guardar credenciales de AWS en el repo ni pegarlas en el chat.

## 6. Tareas para Claude local

Estructura objetivo del repo:

```
.
├── CLAUDE.md
├── README.md              # ficha del caso, arquitectura, costo, URL demo
├── iac/                   # CloudFormation (main.yaml + stacks por capa)
├── src/lambda/            # código de la Lambda
├── scripts/               # generar_datos.py
├── data/                  # CSV ficticios generados
├── sql/                   # consultas de Athena (una por gráfica)
├── grafana/               # datasource + dashboard JSON provisionados
├── docs/                  # modelo_datos.md, arquitectura.md, finops.md
├── Dockerfile / docker-compose.yml
└── Jenkinsfile
```

Pida estas tareas en orden. Cada una se puede pegar tal cual:

1. **Datos ficticios.** "Escribe `scripts/generar_datos.py` con pandas y semilla fija. Genera CSV por periodo con columnas `periodo, programa, matriculados, desertores, promedio, laboratorio, franja_horaria, dia, horas_uso`. Usa 3 programas (Ingeniería de Sistemas, Industrial, Civil) y periodos 2022-1 a 2024-2. Ejecútalo y deja los CSV en `data/`."
2. **Modelo de datos.** "Documenta en `docs/modelo_datos.md` cada columna, su tipo y significado, y el esquema de las tablas de Athena."
3. **Lambda.** "Escribe `src/lambda/handler.py`: se dispara con eventos de S3 en `raw/`, valida columnas y tipos, convierte a Parquet y escribe en `curated/periodo=XXXX/`. Pruébala en local con `moto` y pytest."
4. **SQL de Athena.** "Crea en `sql/` el DDL de la tabla y una consulta por gráfica: deserción por semestre, uso de laboratorios por franja y día, promedio por programa, horas de uso por laboratorio."
5. **CloudFormation.** "Escribe `iac/main.yaml` (anidado por capas si es razonable) con S3, Lambda, Glue/Athena, EC2 con Docker y Grafana, y EventBridge programado. Incluye Parámetros (incluido el ARN de `LabRole`), Outputs y los tags obligatorios. Valídalo con `cfn-lint` hasta que pase."
6. **Grafana y Docker.** "Crea `docker-compose.yml` con Grafana y el plugin de Athena, y deja el datasource y el dashboard (4+ gráficas) provisionados como JSON en `grafana/`."
7. **Jenkins.** "Escribe el `Jenkinsfile` con las etapas: cfn-lint, build de imagen Docker, deploy con `aws cloudformation deploy`."
8. **Documentación.** "Redacta el README con la ficha del caso, el diagrama (Mermaid) y el costo mensual estimado; `docs/arquitectura.md` con decisiones justificadas y revisión contra los 6 pilares; y `docs/finops.md` con el costo por consulta de Athena y el total mensual frente al límite de 12 USD."
9. **Historias de usuario.** "Genera los issues HU-01 a HU-04 con criterios de aceptación en formato Dado/Cuando/Entonces, usando la plantilla *Historia de usuario* de `.github/ISSUE_TEMPLATE`."

## 7. Lo que debe hacer el equipo a mano

- Crear el repo con "Use this template" (`gtn-proyecto-<nombre>`) e invitar al equipo.
- Trabajar con ramas y PRs; abrir los issues de hitos e historias.
- Desplegar en AWS Academy con `aws cloudformation deploy` y subir un CSV real de prueba.
- Configurar el job de Jenkins en el servidor del curso.
- Preparar y ensayar la sustentación (subir un CSV nuevo, ver el dashboard actualizarse, responder una historia de usuario).

## 8. Reglas para Claude en este repo

- No proponer ni escribir credenciales; usar variables de entorno y parámetros de CloudFormation.
- Todo cambio de infraestructura va en `iac/` y debe pasar `cfn-lint` antes de dar la tarea por terminada.
- Los datos son siempre ficticios y generados por script.
- Mantener el costo total estimado ≤ 12 USD/mes y actualizar `docs/finops.md` si algo cambia.
- Etiquetar todos los recursos con los tags obligatorios.
- Verificar con pruebas locales antes de decir que algo funciona, y avisar qué no se pudo probar (por ejemplo, el despliegue real en AWS).
