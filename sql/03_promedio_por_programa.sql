-- Gráfica 3: promedio académico por programa y periodo (barras agrupadas).
SELECT
  periodo,
  programa,
  ROUND(MAX(promedio), 2) AS promedio
FROM indicadores_estudiantiles.indicadores
GROUP BY periodo, programa
ORDER BY periodo, programa;
