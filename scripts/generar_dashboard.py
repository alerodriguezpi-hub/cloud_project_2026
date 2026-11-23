import json, re, pathlib
raiz = pathlib.Path(".")
def sql(nombre):
    txt = (raiz / "sql" / nombre).read_text()
    return "\n".join(l for l in txt.splitlines() if not l.strip().startswith("--")).strip()
DS = {"type": "grafana-athena-datasource", "uid": "athena-indicadores"}
def target(nombre, formato):
    return [{"refId": "A", "datasource": DS, "rawSQL": sql(nombre), "format": formato,
             "connectionArgs": {"catalog": "__default", "database": "__default", "region": "__default"}}]
def panel(id_, titulo, tipo, x, y, w, h, nombre, formato, transformaciones, opciones=None, campos=None, desc=""):
    p = {"id": id_, "title": titulo, "description": desc, "type": tipo, "datasource": DS,
         "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": target(nombre, formato),
         "transformations": transformaciones, "fieldConfig": {"defaults": campos or {}, "overrides": []},
         "options": opciones or {}}
    return p
matriz = lambda fila, col, val: [{"id": "groupingToMatrix", "options": {"rowField": fila, "columnField": col, "valueField": val, "emptyValue": "null"}}]
dash = {
  "uid": "indicadores-estudiantiles", "title": "Indicadores estudiantiles", "schemaVersion": 39, "version": 1,
  "editable": False, "timezone": "browser", "refresh": "", "time": {"from": "now-5y", "to": "now"},
  "tags": ["GTN-2026-2", "proyecto-5"], "templating": {"list": []}, "annotations": {"list": []},
  "panels": [
    panel(1, "Evolución de la deserción por semestre (%)", "timeseries", 0, 0, 12, 9, "01_desercion_por_semestre.sql", 0,
          [{"id": "prepareTimeSeries", "options": {"format": "multi"}}],
          {"legend": {"displayMode": "table", "placement": "bottom", "calcs": ["last"]}, "tooltip": {"mode": "multi"}},
          {"unit": "percent", "custom": {"drawStyle": "line", "lineWidth": 2, "showPoints": "always"}},
          "HU-02: tasa de deserción = desertores / matriculados por programa y semestre."),
    panel(2, "Uso de laboratorios por franja horaria y día (horas, último periodo)", "table", 12, 0, 12, 9, "02_uso_labs_franja_dia.sql", 1,
          matriz("franja_horaria", "dia", "horas_uso_total"),
          {"showHeader": True, "cellHeight": "md"},
          {"decimals": 1, "custom": {"cellOptions": {"type": "color-background", "mode": "gradient"}},
           "color": {"mode": "continuous-GrYlRd"}, "min": 0},
          "HU-03: mapa de calor franja x día; más rojo = más horas de uso."),
    panel(3, "Promedio académico por programa", "barchart", 0, 9, 12, 9, "03_promedio_por_programa.sql", 1,
          matriz("periodo", "programa", "promedio"),
          {"xField": "periodo\\programa", "legend": {"displayMode": "list", "placement": "bottom"}, "barWidth": 0.8},
          {"min": 2.5, "max": 5, "decimals": 2}),
    panel(4, "Horas de uso por laboratorio (último periodo)", "barchart", 12, 9, 12, 9, "04_horas_uso_por_laboratorio.sql", 1, [],
          {"xField": "laboratorio", "orientation": "horizontal", "legend": {"showLegend": False}, "barWidth": 0.7},
          {"unit": "h", "decimals": 1}),
  ],
}
out = raiz / "grafana" / "dashboards" / "indicadores.json"
out.write_text(json.dumps(dash, indent=2, ensure_ascii=False) + "\n")
print(out, len(dash["panels"]), "paneles")
