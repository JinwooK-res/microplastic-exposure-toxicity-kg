# Exposure-to-toxicity evidence mapping: proposed research protocol (v0.3)

## Research objective

Quantify how strongly **observed, jointly characterized foodborne microplastic profiles** are represented in published human-health-relevant toxicity experiments as particle characteristics and experimental context are progressively aligned. This is an evidence-coverage study, not a human-health hazard threshold or risk calculation.

### Sources and current state
- **Exposure:** Pham DT, Kim J, et al. (2023), DOI 10.1016/j.envpol.2023.121153. Available published food-category aggregate values (Tables 1 and 2), not particle-level rows. The paper reports PE, PP and PET as dominant across foods and considers 20–1000 µm in its dietary-exposure assessment. This is a broad screen, not a joint distribution or statement that every detected particle has those attributes.
- **Toxicity:** Hampton LMT, Wyler DB, Almroth BC et al. (2025), DOI 10.1186/s43591-025-00145-6. ToMEx 2.0 app search RDS, pinned Git blob 9a368e96e5575d4657a3b771b5bacb2b5540744c. Decoded 7,499 records, 111 fields, 78 unique DOI strings; the paper Table 2 independently reports 7,499 data points and 78 publications, with 4,579 in vivo and 2,920 in vitro. The narrative sentence in the source article conflicts with Table 2; the snapshot matches Table 2.
- **Occurrence:** Search open food-occurrence repositories/supplementary tables using predefined eligibility. Obtain individual-particle observations or explicitly joint profiles only. Do not try to recover joint distributions from marginal frequencies. If private lab data are available, get authorization before including or sharing them.
- **Reuse:** The ToMEx paper states the database is open access and downloadable. We found no separate explicit license file for the app repository; the article license is CC BY-NC-ND 4.0 and is not assumed to grant dataset redistribution. Keep source RDS and record-level derivatives local until terms/permission are confirmed. The public project contains code, references and aggregate count statistics, not a copy of the source database.

## Stage 1 — acquisition and provenance

1. Store untouched inputs, source URL/DOI, download date, source version/commit or blob hash, SHA-256, original headers, extraction author and rights status. Record data-grain hierarchy: publication → experiment condition → endpoint/dose observation; food study → sample → individual particle or explicitly joint profile.
2. Retain original units and reported-versus-converted flags. Do not merge nominal and measured concentrations by default. Treat missing, not applicable, not reported and ambiguous categories distinctly in raw fields.
3. Freeze inclusion/exclusion criteria and search window before analysis. Include food occurrence data with validated particle identification and explicit size/shape/polymer provenance; exclude or flag incompatible detection limits, insufficient blanks, and unsupported joint information. Keep a screening decision ledger.

## Stage 2 — harmonization and local database

The implemented Python importer verifies the Git blob SHA before reading the RDS, validates dimensions and fields, retains raw source row content and creates a local SQLite database. Schema tables:
- source_snapshot (identity and data grain)
- study (DOI)
- toxicity_record (one source row, no assumed independence)
- occurrence_observation (empty until actual eligible particle or joint-profile records arrive)
- match_assessment (rule version, level, candidate/excluded/indeterminate, reason)

Canonical codes: normalized polymer aliases, shape classes, route scope, length units (µm), model system, endpoint hierarchy, effect reporting and quality flags. Preserve raw labels. For ToMEx search records the displayed particle length is a representative value, not independently validated measured min/max; cross-check original papers before final match assessment. Dose units must remain distinct by route/model. A gastrointestinal cell model does not automatically equal oral ingestion.

## Stage 3 — coarse real-data pilot (already executed)

Nested screening of the pinned ToMEx source snapshot:
1. all rows: 7,499 / 78 DOI
2. particle-only: 7,281 / 77 DOI
3. PE, PP or PET: 1,301 / 11 DOI
4. representative length 20–1000 µm: 904 / 8 DOI
5. in vivo ingestion proxy = Food, Drinking Water, Gavage: 641 / 4 DOI
6. all three source red flags equal Pass: 98 / 1 DOI

These are **candidate evidence record and DOI counts**, not occurrence coverage percentages and not risk estimates. The polymer set and size window were chosen for this pilot from Pham et al.'s broad published scope; the screening rules are illustrative and require preregistration/justification. Gavage, food and water differ in exposure kinetics. A pass on source quality flags is not independent validation or an accepted threshold suitability judgement. Exact duplicates (592 extra identical rows in the app view) are retained pending experimental-identity review; multiple endpoint/dose observations from one publication are dependent. The paper's Table 2 publication classifications and app row-derived category counts may differ; cite the data snapshot for this pilot rather than treating them as interchangeable.

## Stage 4 — knowledge graph and true overlap (planned, not computed)

Graph entities: Study, SourceSnapshot, FoodSample, ParticleObservation, Polymer, Shape, SizeObservation, ExperimentalContext, TestParticle, Dose, Endpoint, EvidenceRecord, QualityAssessment, MatchAssessment. Every assertion has a provenance pointer and explicit source-vs-derived status. Use stable IDs; map to controlled vocabularies (e.g., ChEBI or appropriate material/particle terms only where identifiers actually fit; investigate EFO/OBI/BAO for endpoints and experimental context). Use RDF/OWL/PROV-O and SHACL after source ontology mapping, not lookalike names invented as external identifiers.

Nested matching of occurrence profiles against eligible toxicity records:
- L1 known polymer equivalence with audited taxonomy.
- L2 particle size support overlap when both range bases are compatible; if only point estimates exist, predeclare tolerance (e.g., multiplicative sensitivity 1.5/2/3×) and label candidate, not equivalence.
- L3 known shape equivalence; do not impute missing shape.
- L4 justified exposure-context compatibility, separating in vivo ingestion, intestinal in vitro models and systemic routes. Add quality screening orthogonally rather than pretending quality equals similarity.
- Unknown field at a required level is *indeterminate*, not evidence of absence. Report missingness by source/category. The initial ruleset is conservative and requires manual audit.

Primary metric: number of eligible individual observations/profiles with at least one matched toxicity record / number of eligible observations/profiles; report indeterminate proportion separately. Secondary metrics: distinct DOI per profile, distribution of number of matched experimental contexts and endpoints, sensitivity by size criterion, route scope and QA screen. Do not count each repeated endpoint or dose row as an independent study; cluster/bootstrap on study and sampling source as appropriate. A weighted metric may be defined only with validated observation-level abundance/intake denominators. Do not weight particle-level coverage using food-level exposure aggregates without an explicit justified joint-distribution model.

## Stage 5 — validation and analysis plan

- Validate data hashes, row counts, units, missingness, allowed vocabulary, uniqueness and foreign keys. Add SHACL for provenance, grains, required IDs, dimensions and unit constraints.
- Pilot two independent reviewers to adjudicate source extraction and candidate link decisions in a stratified sample (polymer, size, shape, study and route). Document disagreements; report precision and recall against the consensus reference set, and agreement confidence intervals where size permits. Hold out studies (DOIs), not individual correlated rows, for method evaluation.
- Compare structured relational queries with graph/SPARQL implementation on identical data and competency questions. Validate parity of answers, provenance retrievability, time-to-answer and query extensibility. A knowledge graph is justified by semantics, provenance and linked queries, not automatically by higher predictive accuracy.
- Assess sensitivity to particle-size tolerance, missing fields, route compatibility, quality filters, data-source selection and duplicate handling. Report uncertainty and representativeness limitations.
- Prioritize evidence gaps for study design. Do not derive hazard thresholds or clinical advice from this descriptive linkage project.

## Planned paper structure

Tentative title: *Characterizing exposure-relevant microplastic toxicity evidence gaps through provenance-aware semantic integration of food occurrence and experimental data.*

1. Introduction: exposure–hazard disconnect and need for joint attributes.
2. Methods: systematic data sources, harmonization, semantic model, candidate rules, QA/validation.
3. Results: source data coverage and missingness, nested matches, distinct publication-level evidence, sensitivity.
4. Discussion: gaps, model and particle characterization comparability, interpretation limits.
5. Reproducibility: source manifest, importer, schema, tests, controlled vocabularies and versioned rule definitions.

Pilot counts are exploratory, not a novelty claim. Search prior work on evidence alignment/representativeness and existing microplastic ontologies, then consult the supervisor before committing to a systematic review or journal submission.

## Run the implementation

From the project demo directory:
```bash
python pipeline/ingest_tomex.py --download --summary data/tomex_2_screening_summary.json --db pipeline/private/tomex2.sqlite
```
Or download the exact RDS from the upstream source and use `--input /path/to/human_search_tomex2.RDS`. This implementation intentionally rejects changed source hashes; review version changes explicitly. The SQLite file contains original source row content and must remain local. The importer does not create occurrence records or scientific matches.

Dataset citation: https://doi.org/10.1186/s43591-025-00145-6 ; https://github.com/SCCWRP/ToMEx_HumanHealth/blob/main/human_search_tomex2.RDS

Exposure citation: https://doi.org/10.1016/j.envpol.2023.121153
