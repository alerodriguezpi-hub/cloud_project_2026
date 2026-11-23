-- DDL de Athena. Los nombres de bucket/base de datos los define CloudFormation (iac/main.yaml);
-- aquí se muestran con los valores por defecto. Reemplace <BUCKET> si ejecuta esto a mano.

CREATE DATABASE IF NOT EXISTS indicadores_estudiantiles;

-- Partition projection: Athena descubre las particiones sin MSCK REPAIR ni crawlers.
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
TBLPROPERTIES (
  'parquet.compression'         = 'SNAPPY',
  'projection.enabled'          = 'true',
  'projection.periodo.type'     = 'enum',
  'projection.periodo.values'   = '2022-1,2022-2,2023-1,2023-2,2024-1,2024-2,2025-1,2025-2,2026-1,2026-2',
  'storage.location.template'   = 's3://<BUCKET>/curated/periodo=${periodo}/'
);
