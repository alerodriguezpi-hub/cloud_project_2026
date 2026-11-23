"""Lambda: valida un CSV en s3://<bucket>/raw/ y lo convierte a Parquet en curated/periodo=XXXX/.

Se dispara con eventos ObjectCreated de S3 sobre el prefijo `raw/`.
Variables de entorno (opcionales):
    CURATED_PREFIX  prefijo de salida (default: "curated")
"""
from __future__ import annotations

import io
import logging
import os
import re
import urllib.parse
from typing import Any

import boto3
import pandas as pd

logger = logging.getLogger()
logger.setLevel(logging.INFO)

CURATED_PREFIX = os.environ.get("CURATED_PREFIX", "curated")
PERIODO_RE = re.compile(r"^\d{4}-[12]$")

ESQUEMA = {
    "periodo": "string",
    "programa": "string",
    "matriculados": "int64",
    "desertores": "int64",
    "promedio": "float64",
    "laboratorio": "string",
    "franja_horaria": "string",
    "dia": "string",
    "horas_uso": "float64",
}


class ValidacionError(ValueError):
    """El CSV no cumple el contrato de datos."""


def validar_y_limpiar(df: pd.DataFrame) -> pd.DataFrame:
    """Valida columnas y tipos; devuelve un DataFrame nuevo y limpio."""
    faltantes = [c for c in ESQUEMA if c not in df.columns]
    if faltantes:
        raise ValidacionError(f"Faltan columnas: {faltantes}")
    if df.empty:
        raise ValidacionError("El CSV no tiene filas")

    limpio = df[list(ESQUEMA)].copy()
    for col, tipo in ESQUEMA.items():
        if tipo == "string":
            if limpio[col].isna().any():
                raise ValidacionError(f"Columna '{col}' contiene valores vacíos")
            limpio[col] = limpio[col].astype(str).str.strip()
            continue
        convertido = pd.to_numeric(limpio[col], errors="coerce")
        if convertido.isna().any():
            raise ValidacionError(f"Columna '{col}' contiene valores no numéricos o vacíos")
        limpio[col] = convertido.astype(tipo)

    if not limpio["periodo"].map(lambda p: bool(PERIODO_RE.match(p))).all():
        raise ValidacionError("Periodo inválido: se espera formato AAAA-1 o AAAA-2")
    if (limpio["matriculados"] < 0).any() or (limpio["desertores"] < 0).any() \
            or (limpio["desertores"] > limpio["matriculados"]).any():
        raise ValidacionError("Desertores debe estar entre 0 y matriculados")
    if not limpio["promedio"].between(0, 5).all():
        raise ValidacionError("Promedio fuera del rango 0-5")
    if (limpio["horas_uso"] < 0).any():
        raise ValidacionError("horas_uso no puede ser negativo")
    return limpio


def procesar_objeto(s3, bucket: str, key: str) -> list[str]:
    """Procesa un objeto CSV y devuelve las claves Parquet escritas."""
    cuerpo = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
    df = validar_y_limpiar(pd.read_csv(io.BytesIO(cuerpo)))

    escritas = []
    for periodo, grupo in df.groupby("periodo"):
        destino = f"{CURATED_PREFIX}/periodo={periodo}/datos.parquet"
        buf = io.BytesIO()
        # La partición vive en la ruta; se omite la columna del archivo.
        grupo.drop(columns=["periodo"]).to_parquet(buf, index=False, engine="pyarrow")
        s3.put_object(Bucket=bucket, Key=destino, Body=buf.getvalue())
        escritas.append(destino)
        logger.info("Escrito s3://%s/%s (%d filas)", bucket, destino, len(grupo))
    return escritas


def _registros_de_reproceso(s3, bucket: str) -> list[dict[str, Any]]:
    """Reto extra (EventBridge): arma eventos S3 sintéticos para cada CSV en raw/."""
    registros = []
    for pagina in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="raw/"):
        for obj in pagina.get("Contents", []):
            registros.append({"s3": {"bucket": {"name": bucket}, "object": {"key": obj["Key"]}}})
    return registros


def lambda_handler(event: dict[str, Any], context: Any = None, s3=None) -> dict[str, Any]:
    s3 = s3 or boto3.client("s3")
    resultado: dict[str, list[str]] = {}
    registros = event.get("Records", [])
    if event.get("accion") == "reprocesar":
        # Invocación programada por EventBridge: regenera curated/ desde todo raw/.
        registros = _registros_de_reproceso(s3, event.get("bucket") or os.environ["DATA_BUCKET"])
    for registro in registros:
        bucket = registro["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(registro["s3"]["object"]["key"])
        if not key.startswith("raw/") or not key.lower().endswith(".csv"):
            logger.info("Ignorado: %s", key)
            continue
        try:
            resultado[key] = procesar_objeto(s3, bucket, key)
        except ValidacionError as exc:
            # Un CSV inválido se copia a rejected/ junto con el motivo; no se reintenta.
            logger.error("CSV rechazado %s: %s", key, exc)
            destino = key.replace("raw/", "rejected/", 1)
            s3.copy_object(Bucket=bucket, Key=destino, CopySource={"Bucket": bucket, "Key": key})
            s3.put_object(Bucket=bucket, Key=destino + ".error.txt", Body=str(exc).encode("utf-8"))
            resultado[key] = []
    return {"procesados": resultado}
