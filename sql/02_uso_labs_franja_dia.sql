-- Gráfica 2 (HU-03): mapa de calor de uso de laboratorios, franja horaria x día.
-- Filtra el último periodo disponible para escanear una sola partición.
SELECT
  franja_horaria,
  dia,
  ROUND(SUM(horas_uso), 1) AS horas_uso_total
FROM indicadores_estudiantiles.indicadores
WHERE periodo = (SELECT MAX(periodo) FROM indicadores_estudiantiles.indicadores)
GROUP BY franja_horaria, dia
ORDER BY franja_horaria, dia;
