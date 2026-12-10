#!/usr/bin/env python3
"""Genera CSV ficticios por periodo para el Dashboard de indicadores estudiantiles.

Uso:
    python scripts/generar_datos.py [--salida data] [--semilla 42]

Produce un archivo `indicadores_<periodo>.csv` por cada periodo 2022-1 .. 2024-2.
Todos los datos son ficticios y reproducibles (semilla fija).
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

SEMILLA_POR_DEFECTO = 42

PERIODOS = [f"{anio}-{sem}" for anio in (2022, 2023, 2024) for sem in (1, 2)]
PROGRAMAS = {
    # programa: (matriculados base, tasa de desercion base, promedio base)
    "Ingeniería de Sistemas": (320, 0.11, 3.75),
    "Ingeniería Industrial": (280, 0.09, 3.70),
    "Ingeniería Civil": (240, 0.13, 3.60),
}
LABORATORIOS = ["Lab Redes", "Lab Software", "Lab Electrónica", "Lab Cómputo"]
FRANJAS = ["06:00-08:00", "08:00-10:00", "10:00-12:00", "14:00-16:00", "16:00-18:00", "18:00-20:00"]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]

# Las franjas centrales del día se usan más; el sábado menos.
PESO_FRANJA = np.array([0.55, 1.00, 1.15, 0.90, 1.05, 0.70])
PESO_DIA = np.array([1.0, 1.1, 1.15, 1.1, 0.85, 0.35])

COLUMNAS = [
    "periodo",
    "programa",
    "matriculados",
    "desertores",
    "promedio",
    "laboratorio",
    "franja_horaria",
    "dia",
    "horas_uso",
]


def generar_periodo(periodo: str, indice: int, rng: np.random.Generator) -> pd.DataFrame:
    """Genera las filas de un periodo: programa x laboratorio x franja x día."""
    filas = []
    for programa, (base_mat, base_des, base_prom) in PROGRAMAS.items():
        # Crecimiento leve de matrícula y deserción que sube un poco con el tiempo.
        matriculados = int(base_mat * (1 + 0.02 * indice) + rng.integers(-8, 9))
        tasa = np.clip(base_des + 0.004 * indice + rng.normal(0, 0.008), 0.03, 0.30)
        desertores = int(round(matriculados * tasa))
        promedio = round(float(np.clip(base_prom + rng.normal(0, 0.06), 2.5, 4.8)), 2)
        for laboratorio in LABORATORIOS:
            for i_f, franja in enumerate(FRANJAS):
                for i_d, dia in enumerate(DIAS):
                    horas = 6.0 * PESO_FRANJA[i_f] * PESO_DIA[i_d] * rng.uniform(0.7, 1.3)
                    filas.append(
                        {
                            "periodo": periodo,
                            "programa": programa,
                            "matriculados": matriculados,
                            "desertores": desertores,
                            "promedio": promedio,
                            "laboratorio": laboratorio,
                            "franja_horaria": franja,
                            "dia": dia,
                            "horas_uso": round(float(horas), 1),
                        }
                    )
    return pd.DataFrame(filas, columns=COLUMNAS)


def generar_todo(semilla: int = SEMILLA_POR_DEFECTO) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(semilla)
    return {p: generar_periodo(p, i, rng) for i, p in enumerate(PERIODOS)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", default="data", help="carpeta de salida (default: data)")
    parser.add_argument("--semilla", type=int, default=SEMILLA_POR_DEFECTO)
    parser.add_argument("--periodo", help="genera un solo semestre AAAA-1 o AAAA-2")
    args = parser.parse_args()
    if args.periodo and not re.fullmatch(r"[0-9]{4}-[12]", args.periodo):
        parser.error("--periodo debe tener formato AAAA-1 o AAAA-2")

    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    datos = generar_todo(args.semilla)
    if args.periodo and args.periodo not in datos:
        rng = np.random.default_rng(args.semilla)
        datos[args.periodo] = generar_periodo(args.periodo, len(PERIODOS), rng)
    if args.periodo:
        datos = {args.periodo: datos[args.periodo]}
    for periodo, df in datos.items():
        ruta = salida / f"indicadores_{periodo}.csv"
        df.to_csv(ruta, index=False)
        print(f"{ruta}  ({len(df)} filas)")


if __name__ == "__main__":
    main()
