-- Gráfica 1 (HU-02): evolución de la deserción por semestre y programa (líneas).
-- Matriculados y desertores se repiten en cada fila del periodo/programa: se toma MAX por
-- grupo para no multiplicar por laboratorio/franja/día.
WITH base AS (
  SELECT periodo, programa, MAX(matriculados) AS matriculados, MAX(desertores) AS desertores
  FROM indicadores_estudiantiles.indicadores
  GROUP BY periodo, programa
)
SELECT
  -- 2024-1 -> 2024-01-01 ; 2024-2 -> 2024-07-01 (permite graficar como serie de tiempo)
  CAST(date_parse(concat(substr(periodo, 1, 4), IF(substr(periodo, 6, 1) = '1', '-01-01', '-07-01')), '%Y-%m-%d') AS timestamp) AS fecha,
  periodo,
  programa,
  matriculados,
  desertores,
  ROUND(100.0 * desertores / matriculados, 2) AS tasa_desercion_pct
FROM base
ORDER BY periodo, programa;
