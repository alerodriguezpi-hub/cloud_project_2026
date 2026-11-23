-- Gráfica 4: horas de uso por laboratorio en el último periodo (barras horizontales).
SELECT
  laboratorio,
  ROUND(SUM(horas_uso), 1) AS horas_uso_total
FROM indicadores_estudiantiles.indicadores
WHERE periodo = (SELECT MAX(periodo) FROM indicadores_estudiantiles.indicadores)
GROUP BY laboratorio
ORDER BY horas_uso_total DESC;
