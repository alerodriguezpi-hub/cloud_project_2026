# Modelo de datos

Todos los datos son **ficticios** y los genera `scripts/generar_datos.py` (semilla fija 42). Un CSV por periodo
(`data/indicadores_<periodo>.csv`, 432 filas = 3 programas × 4 laboratorios × 6 franjas × 6 días).

## Columnas del CSV (`raw/`)

| Columna | Tipo | Significado | Reglas de validación (Lambda) |
|---|---|---|---|
| `periodo` | string | Semestre académico, formato `AAAA-S` (ej. `2024-1`) | `^\d{4}-[12]$` |
| `programa` | string | Programa académico (Ingeniería de Sistemas / Industrial / Civil) | no vacío |
| `matriculados` | int | Estudiantes matriculados en el programa ese periodo | ≥ 0 |
| `desertores` | int | Estudiantes que desertaron en el programa ese periodo | 0 ≤ desertores ≤ matriculados |
| `promedio` | float | Promedio académico del programa (escala 0–5) | 0 ≤ promedio ≤ 5 |
| `laboratorio` | string | Laboratorio (Lab Redes, Lab Software, Lab Electrónica, Lab Cómputo) | no vacío |
| `franja_horaria` | string | Franja de 2 h (`06:00-08:00` … `18:00-20:00`) | no vacío |
| `dia` | string | Día de la semana (Lunes–Sábado) | no vacío |
| `horas_uso` | float | Horas de uso del laboratorio en esa franja/día/programa | ≥ 0 |

> `matriculados`, `desertores` y `promedio` son atributos del par (periodo, programa) y se repiten en cada fila de
> laboratorio/franja/día. Por eso las consultas usan `MAX(...)` por grupo y no `SUM(...)`, que multiplicaría el valor.

## Capa curada (`curated/`, Parquet)

La Lambda escribe `curated/periodo=AAAA-S/datos.parquet` (compresión Snappy). `periodo` **no** va dentro del archivo:
vive en la ruta (partición estilo Hive).

## Tabla de Athena: `indicadores_estudiantiles.indicadores`

| Columna | Tipo Athena | Partición |
|---|---|---|
| `programa` | string | |
| `matriculados` | bigint | |
| `desertores` | bigint | |
| `promedio` | double | |
| `laboratorio` | string | |
| `franja_horaria` | string | |
| `dia` | string | |
| `horas_uso` | double | |
| `periodo` | string | ✔ (clave de partición) |

Se usa **partition projection** (`projection.periodo.type=enum`), así no hace falta `MSCK REPAIR TABLE` ni un crawler
de Glue (ahorra costo y un paso manual). Para soportar periodos nuevos, añádalos a `projection.periodo.values` en
`iac/main.yaml` y despliegue por PR.

## Rechazo de archivos inválidos

Un CSV que falle la validación no llega a `curated/`: la Lambda lo copia a `rejected/<nombre>.csv` junto con
`rejected/<nombre>.csv.error.txt` (motivo), y los gráficos siguen mostrando el último estado válido.
