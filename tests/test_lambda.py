"""Pruebas locales de la Lambda con moto (S3 simulado) y del generador de datos."""
import io
import os
import sys
from pathlib import Path

import boto3
import pandas as pd
import pytest
from moto import mock_aws

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src" / "lambda"))
sys.path.insert(0, str(RAIZ / "scripts"))

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")  # credenciales falsas solo para moto
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")

import generar_datos  # noqa: E402
import handler  # noqa: E402

BUCKET = "bucket-prueba"


def _csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def _evento(key: str) -> dict:
    return {"Records": [{"s3": {"bucket": {"name": BUCKET}, "object": {"key": key}}}]}


@pytest.fixture()
def s3():
    with mock_aws():
        cliente = boto3.client("s3", region_name="us-east-1")
        cliente.create_bucket(Bucket=BUCKET)
        yield cliente


@pytest.fixture(scope="module")
def datos():
    return generar_datos.generar_todo(semilla=1)


# ---- generador -------------------------------------------------------------


def test_generador_es_reproducible():
    a = generar_datos.generar_todo(semilla=7)["2022-1"]
    b = generar_datos.generar_todo(semilla=7)["2022-1"]
    pd.testing.assert_frame_equal(a, b)


def test_generador_cubre_periodos_y_programas(datos):
    assert list(datos) == ["2022-1", "2022-2", "2023-1", "2023-2", "2024-1", "2024-2"]
    assert datos["2024-2"]["programa"].nunique() == 3
    assert list(datos["2022-1"].columns) == generar_datos.COLUMNAS


def test_generador_datos_validos_para_lambda(datos):
    for df in datos.values():
        handler.validar_y_limpiar(df)


# ---- validación ------------------------------------------------------------


def test_validar_rechaza_columnas_faltantes(datos):
    df = datos["2022-1"].drop(columns=["horas_uso"])
    with pytest.raises(handler.ValidacionError, match="Faltan columnas"):
        handler.validar_y_limpiar(df)


def test_validar_rechaza_desertores_mayor_que_matriculados(datos):
    df = datos["2022-1"].copy()
    df.loc[0, "desertores"] = df.loc[0, "matriculados"] + 1
    with pytest.raises(handler.ValidacionError, match="Desertores"):
        handler.validar_y_limpiar(df)


def test_validar_rechaza_tipos_invalidos(datos):
    df = datos["2022-1"].copy()
    df["promedio"] = df["promedio"].astype(object)
    df.loc[0, "promedio"] = "abc"
    with pytest.raises(handler.ValidacionError, match="no numéricos"):
        handler.validar_y_limpiar(df)


def test_validar_rechaza_periodo_invalido(datos):
    df = datos["2022-1"].copy()
    df["periodo"] = "2022-3"
    with pytest.raises(handler.ValidacionError, match="Periodo"):
        handler.validar_y_limpiar(df)


def test_validar_no_muta_la_entrada(datos):
    df = datos["2022-1"].copy()
    antes = df.copy()
    handler.validar_y_limpiar(df)
    pd.testing.assert_frame_equal(df, antes)


# ---- handler con S3 simulado ----------------------------------------------


def test_handler_escribe_parquet_particionado(s3, datos):
    df = pd.concat([datos["2022-1"], datos["2022-2"]])
    s3.put_object(Bucket=BUCKET, Key="raw/dos_periodos.csv", Body=_csv(df))

    res = handler.lambda_handler(_evento("raw/dos_periodos.csv"), s3=s3)

    assert sorted(res["procesados"]["raw/dos_periodos.csv"]) == [
        "curated/periodo=2022-1/datos.parquet",
        "curated/periodo=2022-2/datos.parquet",
    ]
    cuerpo = s3.get_object(Bucket=BUCKET, Key="curated/periodo=2022-1/datos.parquet")["Body"].read()
    salida = pd.read_parquet(io.BytesIO(cuerpo))
    assert len(salida) == len(datos["2022-1"])
    assert "periodo" not in salida.columns  # vive en la ruta de la partición
    assert salida["horas_uso"].dtype == "float64"


def test_handler_decodifica_claves_con_espacios(s3, datos):
    s3.put_object(Bucket=BUCKET, Key="raw/mi archivo.csv", Body=_csv(datos["2023-1"]))
    res = handler.lambda_handler(_evento("raw/mi+archivo.csv"), s3=s3)
    assert res["procesados"]["raw/mi archivo.csv"] == ["curated/periodo=2023-1/datos.parquet"]


def test_handler_mueve_csv_invalido_a_rejected(s3, datos):
    malo = datos["2022-1"].drop(columns=["dia"])
    s3.put_object(Bucket=BUCKET, Key="raw/malo.csv", Body=_csv(malo))

    res = handler.lambda_handler(_evento("raw/malo.csv"), s3=s3)

    assert res["procesados"]["raw/malo.csv"] == []
    claves = {o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET)["Contents"]}
    assert "rejected/malo.csv" in claves
    assert "rejected/malo.csv.error.txt" in claves
    assert not any(k.startswith("curated/") for k in claves)


def test_handler_reprocesa_todo_raw_desde_evento_programado(s3, datos):
    s3.put_object(Bucket=BUCKET, Key="raw/a.csv", Body=_csv(datos["2022-1"]))
    s3.put_object(Bucket=BUCKET, Key="raw/b.csv", Body=_csv(datos["2024-2"]))

    res = handler.lambda_handler({"accion": "reprocesar", "bucket": BUCKET}, s3=s3)

    assert set(res["procesados"]) == {"raw/a.csv", "raw/b.csv"}
    claves = {o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET, Prefix="curated/")["Contents"]}
    assert claves == {
        "curated/periodo=2022-1/datos.parquet",
        "curated/periodo=2024-2/datos.parquet",
    }


def test_handler_ignora_objetos_fuera_de_raw_o_no_csv(s3):
    s3.put_object(Bucket=BUCKET, Key="curated/x.csv", Body=b"a,b\n1,2\n")
    s3.put_object(Bucket=BUCKET, Key="raw/nota.txt", Body=b"hola")
    assert handler.lambda_handler(_evento("curated/x.csv"), s3=s3) == {"procesados": {}}
    assert handler.lambda_handler(_evento("raw/nota.txt"), s3=s3) == {"procesados": {}}


def test_handler_registra_semestre_nuevo_en_glue_sin_duplicar(s3, datos, monkeypatch):
    glue = boto3.client("glue", region_name="us-east-1")
    glue.create_database(DatabaseInput={"Name": "indicadores_estudiantiles"})
    glue.create_table(
        DatabaseName="indicadores_estudiantiles",
        TableInput={
            "Name": "indicadores",
            "PartitionKeys": [{"Name": "periodo", "Type": "string"}],
            "StorageDescriptor": {"Columns": [{"Name": "programa", "Type": "string"}]},
        },
    )
    monkeypatch.setenv("GLUE_DATABASE", "indicadores_estudiantiles")
    monkeypatch.setenv("GLUE_TABLE", "indicadores")
    key = "raw/indicadores_2027-1.csv"
    s3.put_object(Bucket=BUCKET, Key=key, Body=_csv(datos["2024-2"].assign(periodo="2027-1")))

    handler.lambda_handler(_evento(key), s3=s3, glue=glue)
    handler.lambda_handler(_evento(key), s3=s3, glue=glue)

    partitions = glue.get_partitions(
        DatabaseName="indicadores_estudiantiles", TableName="indicadores"
    )["Partitions"]
    assert [partition["Values"] for partition in partitions] == [["2027-1"]]
    assert partitions[0]["StorageDescriptor"]["Location"] == f"s3://{BUCKET}/curated/periodo=2027-1/"
