# Microplastic Evidence Explorer v0.1

A dependency-free, browser-based research demonstrator for the microplastic exposure–toxicity knowledge graph project.

**All records are simulated fixtures.** They are not paper-derived data, and the coverage values do not represent actual scientific evidence or human health risk.

## Run

Open `index.html` in a modern web browser. No API keys, backend or network access are required. In the hosted-site checkout the HTML file is under `dist/`.

For the repository demo:
```bash
cd demo
node validate.mjs
```

The test suite checks the four coverage levels, interval overlap (including touching boundaries), missing-data exclusions, normalization, route matching, empty denominators, RDF output and JavaScript syntax.

## Five-minute demo

1. Start with all occurrence profiles and the strictest level (L4).
2. Select L1, L2, L3 and L4 to demonstrate nested evidence coverage.
3. At L3 select O02 (Drinking water) and inspect E03; switch to L4 to see how the unknown experimental route prevents a strict match.
4. Filter by food category or polymer and inspect a matched/unsupported profile.
5. Export RDF/Turtle or JSON to show traceable records and matching links.

## Matching definition

- L1: same normalized, known polymer.
- L2: L1 plus inclusive intersection of valid measured size intervals (micrometres).
- L3: L2 plus same normalized, known shape.
- L4: L3 plus same normalized, known relevant route.
- Coverage: number of filtered occurrence profiles with at least one matching experiment / number of filtered occurrence profiles (unweighted).
- Empty denominators are reported as unavailable, not zero.
- Unknown values fail comparisons at levels requiring those fields.

The synthetic dataset has eight occurrence profiles and eight toxicity experiment fixtures; coverage across levels is 8/8, 5/8, 4/8, 2/8. These values intentionally illustrate the workflow, not scientific outcomes.

The minimal RDF export is a demonstration vocabulary with stable fixture identifiers, attributes, source IDs, synthetic flags and current-level matching edges. It is **not yet a validated OWL ontology or SHACL-conformant production dataset**.

## Scientific limits and follow-up

Size-range overlap is a provisional rule; it does not quantify distribution similarity. Matching route or particle characteristics does not establish dosimetric, biological or causal equivalence. No study-quality criteria, dose-response relationship, exposure weighting, or quantitative risk assessment are implemented.

Replace fixtures with traceable published data, confirm schema and taxonomy, harmonize size and shape fields, record study-level provenance, formalize ontology and SHACL constraints, and conduct robustness/sensitivity analysis before making any scientific claims.

## v0.2 — published exposure layer

The default view now contains real food-category aggregate estimates transcribed from **Pham DT, Kim J, et al. (2023), Environmental Pollution 322:121153**, DOI [10.1016/j.envpol.2023.121153](https://doi.org/10.1016/j.envpol.2023.121153). [Author-lab PDF](https://eco.korea.ac.kr/wp-content/uploads/2023/03/2023-04-EP-MPs_analysis_exposure.pdf).

- Table 1: 13 categories, deterministic means (particles/week and grams/week).
- Table 2: 13 categories, Monte Carlo means and category-specific 95th percentiles.
- Sections 3.5.3: full aggregate mean estimates of 219.8 particles/week and 139.9 µg/week (deterministic), and 385.8 particles/week and 305.6 µg/week (Monte Carlo).
- Sections 2.5.3 and 3.5.3: ten calculation categories from eight measured food types plus three literature-derived categories (fish, shellfish, water).
- Section 3.4: polymer and size distributions are separately aggregated. They cannot be joined into joint particle-level observations.

Row values are transcribed from the tables rather than narrative text, which has slight inconsistencies (e.g., deterministic soy sauce). Full-scope totals use reported text means; partial-scope sums use rounded table rows and are flagged approximate. No aggregation of individual-category 95th percentiles is performed.

The actual data are **food-category exposure estimates, not measured individual-particle records or measured human doses**. The published view exposes aggregate JSON/RDF with article DOI and table provenance; no synthetic links or scientific toxicity coverage claims are included. A CSV header template specifies the next particle-level evidence inputs and is empty by design. The matching demo remains separate and explicitly synthetic.

## v0.3 — ToMEx human-health toxicity snapshot and research pipeline

A new view presents reproducible aggregate counts from ToMEx 2.0 Human Health's actual 7,499-row, 111-field app search snapshot, with 78 DOI strings. It distinguishes exploratory source screening from true exposure–toxicity matching. See `pipeline/RESEARCH_PROTOCOL.md`, `pipeline/ingest_tomex.py` and `pipeline/schema.sql`. The raw third-party RDS and local row-level SQLite data are not redistributed here; the pinned source-hash importer reconstructs the database locally. The scientific occurrence–toxicity match table remains empty until provenance-bearing joint food particle data have been obtained and validated.

## v0.4 — weighted evidence coverage engine (EWTEC prototype)

The new EWTEC view uses **fictional jointly specified exposure profiles and editable hypothetical number/mass weights**, screened locally against the actual pinned ToMEx snapshot. It exposes aggregate candidate/possible DOI counts, not raw ToMEx rows. The real published food-category and ToMEx census views remain separate. No empirical dietary evidence coverage or risk estimate has been calculated.

- `pipeline/MATERIALS_AND_METHODS_DRAFT.md`: prospective manuscript methods (including identification bounds, uncertainty and validation).
- `pipeline/coverage_engine.py`: arbitrary-profile CLI, tri-state pair and profile logic, whole-stratum size containment, quality and route options, DOI minimum, independent exposure weights and missing-denominator checks.
- `data/joint_profile_template.csv`: blank input contract for validated, nonoverlapping joint strata (single population/scenario). Do not transform food-category marginals into joint profiles.
- `data/synthetic_joint_profiles.csv`: explicitly fictional profile data and independent hypothetical number/mass weights.
- `data/coverage_demo_matrix.json`: aggregate 128-rule-combination fixture matrix derived from actual pinned ToMEx data, no raw row identifiers or DOI lists.

From the demo directory:
```bash
python pipeline/test_coverage_engine.py
python pipeline/coverage_engine.py --db pipeline/private/tomex2.sqlite --profiles data/synthetic_joint_profiles.csv --mode synthetic --out pipeline/private/synthetic_result.json
# In a separate output path, recreate aggregate demo matrix
python pipeline/coverage_engine.py --db pipeline/private/tomex2.sqlite --profiles data/synthetic_joint_profiles.csv --mode synthetic --demo-matrix --out pipeline/private/coverage_demo_matrix.json
node validate.mjs
```

Weighted conditional coverage = matched weight / evaluable weight. Full-scenario lower and upper identification bounds = matched weight / total, and (matched + indeterminate weight) / total. Distinguish bounds from confidence intervals and never interpret coverage as health risk. Count- and mass-based weights are never pooled. Missing weight invalidates that weighted denominator. Browser controls only recompute using the pre-screened fixed illustrative profile library; arbitrary new profiles are supported via local Python, not by redistributing the ToMEx rows. For empirical use, curate sources and validate rule thresholds with experts, then use `--mode real --confirm-joint-nonoverlap`. The primary scientific route interpretation is direct; the broader proxy route is a sensitivity case and the illustrative demo default.

## v0.5 RDF knowledge graph
A private, deterministic N-Triples graph has been generated from the pinned ToMEx
snapshot and published exposure summaries. 165,274 triples; 7,499 source rows;
78 toxicity DOI; 26 published estimates; 690 explicitly synthetic candidate
pairs. Five query results passed identifier/value parity. The graph page
visualizes only aggregate grouping counts and verified query presets.
See pipeline/KG_GUIDE.md, kg_build.py, kg_query.py, queries/, kg_ontology.ttl,
and kg_shapes.ttl. Independent RDF syntax validation passed; complete SPARQL
and SHACL engines remain future work.
