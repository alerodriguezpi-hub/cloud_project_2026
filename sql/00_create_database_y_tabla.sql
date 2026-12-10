-- DDL de Athena. Los nombres de bucket/base de datos los define CloudFormation (iac/main.yaml);
-- aquí se muestran con los valores por defecto. Reemplace <BUCKET> si ejecuta esto a mano.

CREATE DATABASE IF NOT EXISTS indicadores_estudiantiles;

-- La Lambda registra cada semestre en Glue tras escribir el Parquet.
CREATE EXTERNAL TABLE IF NOT EXISTS indicadores_estudiantiles.indicadores (
  programa        string,
  matriculados    bigint,
  desertores      bigint,
  promedio        double,
  laboratorio     string,
  franja_horaria  string,
  dia             string,
  horas_uso       double
)
PARTITIONED BY (periodo string)
STORED AS PARQUET
LOCATION 's3://<BUCKET>/curated/'
TBLPROPERTIES ('parquet.compression' = 'SNAPPY');
