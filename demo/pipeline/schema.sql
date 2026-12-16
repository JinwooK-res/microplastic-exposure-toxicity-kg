PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS source_snapshot (
  snapshot_id TEXT PRIMARY KEY,
  source_url TEXT NOT NULL,
  publication_doi TEXT NOT NULL,
  blob_sha TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  data_grain TEXT NOT NULL,
  record_count INTEGER NOT NULL CHECK(record_count>=0),
  field_count INTEGER NOT NULL CHECK(field_count>0)
);
CREATE TABLE IF NOT EXISTS study (
  doi TEXT PRIMARY KEY
);
-- An app row is an endpoint/dose evidence record, NOT an independent experiment.
-- Preserve raw provenance and duplicate rows; do not infer an experimental-arm id.
CREATE TABLE IF NOT EXISTS toxicity_record (
  record_id TEXT PRIMARY KEY,
  snapshot_id TEXT NOT NULL REFERENCES source_snapshot(snapshot_id),
  source_row INTEGER NOT NULL CHECK(source_row>0),
  doi TEXT NOT NULL REFERENCES study(doi),
  evidence_source TEXT,
  polymer_raw TEXT, polymer_code TEXT,
  shape_raw TEXT, shape_code TEXT,
  particle_length_um REAL CHECK(particle_length_um IS NULL OR particle_length_um>0),
  length_basis TEXT NOT NULL,
  model_raw TEXT,
  species_raw TEXT,
  experiment_type TEXT,
  route_raw TEXT,
  route_scope TEXT,
  endpoint_raw TEXT,
  endpoint_broad TEXT,
  effect_raw TEXT,
  quality_particle_raw TEXT,
  quality_design_raw TEXT,
  quality_risk_raw TEXT,
  raw_record_json TEXT NOT NULL,
  UNIQUE(snapshot_id,source_row)
);
CREATE INDEX IF NOT EXISTS tox_polymer ON toxicity_record(polymer_code);
CREATE INDEX IF NOT EXISTS tox_study ON toxicity_record(doi);
CREATE INDEX IF NOT EXISTS tox_size ON toxicity_record(particle_length_um);
-- Empty until actual provenance-bearing individual-particle or explicitly supported profile data arrive.
CREATE TABLE IF NOT EXISTS occurrence_observation (
  observation_id TEXT PRIMARY KEY,
  source_doi TEXT NOT NULL,
  source_locator TEXT NOT NULL,
  source_sample_id TEXT NOT NULL,
  grain TEXT NOT NULL CHECK(grain IN ('individual_particle','joint_profile')),
  food_category TEXT NOT NULL,
  polymer_raw TEXT, polymer_code TEXT,
  shape_raw TEXT, shape_code TEXT,
  size_low_um REAL CHECK(size_low_um IS NULL OR size_low_um>0),
  size_high_um REAL CHECK(size_high_um IS NULL OR size_high_um>0),
  target_route_scope TEXT,
  qa_notes TEXT,
  CHECK(size_low_um IS NULL OR size_high_um IS NULL OR size_low_um<=size_high_um)
);
-- Candidate linkage is a hypothesis, never a causal/clinical exposure-risk relationship.
CREATE TABLE IF NOT EXISTS match_assessment (
  observation_id TEXT NOT NULL REFERENCES occurrence_observation(observation_id),
  record_id TEXT NOT NULL REFERENCES toxicity_record(record_id),
  ruleset_version TEXT NOT NULL,
  level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 4),
  state TEXT NOT NULL CHECK(state IN ('candidate','excluded','indeterminate')),
  reason_json TEXT NOT NULL,
  PRIMARY KEY(observation_id, record_id, ruleset_version, level)
);
