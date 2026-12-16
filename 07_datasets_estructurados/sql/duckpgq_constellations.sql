-- Plantilla DuckDB 2.0+ con DuckPGQ sobre los artefactos Parquet de GH
-- Requisitos en entorno analítico:
--   INSTALL duckpgq FROM community;
--   LOAD duckpgq;
--   SET active_grammar_extensions = ['duckpgq'];

CREATE OR REPLACE TABLE sbs_nodes AS
SELECT * FROM read_parquet('../sbs_matrix.parquet');

CREATE OR REPLACE TABLE constellation_edges AS
SELECT * FROM read_parquet('../constellation_edges.parquet');

CREATE OR REPLACE PROPERTY GRAPH gh_graph
  VERTEX TABLES (
    sbs_nodes LABEL SBSProgram
  )
  EDGE TABLES (
    constellation_edges
      SOURCE KEY (sbs_id_a) REFERENCES sbs_nodes (sbs_id)
      DESTINATION KEY (sbs_id_b) REFERENCES sbs_nodes (sbs_id)
      LABEL FormsConstellation
  );

-- Consulta 1: Obtener todas las constelaciones posibles para un SBS concreto
SELECT *
FROM GRAPH_TABLE (gh_graph
  MATCH (a:SBSProgram)-[c:FormsConstellation]-(b:SBSProgram)
  WHERE a.sbs_id = 'SBS_ECTO_CORONARIAS_ART'
  COLUMNS (
    c.constellation_id,
    c.nombre_gh,
    a.organo_gh AS foco_a,
    b.organo_gh AS foco_b,
    c.manifestacion_psiquica,
    c.sha256_literal_fuente
  )
);
