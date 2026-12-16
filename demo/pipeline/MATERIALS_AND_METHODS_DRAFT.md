# Materials and methods (working manuscript, version 0.4)

**Working title:** Quantifying exposure-weighted gaps in dietary microplastic toxicity evidence through provenance-aware data integration

**Status:** Prospective methods draft. The ToMEx snapshot acquisition and prototype screening have been executed. The systematic evidence search, real joint dietary profiles, independent paper adjudication, formal graph and validation study have not yet been completed. Future methods use prospective wording. The seven example exposure profiles and their number/mass weights are fictional verification fixtures and cannot appear as empirical results. This draft is not a preregistration or a claim of methodological novelty.

## 2.1. Study design and estimand

We propose a cross-sectional evidence-mapping study to quantify the proportion of dietary microplastic exposure represented by published particle-only toxicological evidence as a function of particle identity, size, morphology, and exposure context. The unit of exposure analysis will be a nonoverlapping joint particle-characteristic stratum within a prespecified dietary scenario. A scenario defines the target population, dietary consumption model, time basis, food categories, detection-size window, study inclusion rules, and exposure metric. The primary initial scope will be food- and drinking-water-associated particles characterized within the 20–1000 µm domain used by Pham et al. [1]. Expansion to smaller sizes and alternative detection technologies will be reported as separate scenarios rather than silently extrapolated. A demonstration includes an illustrative submicrometre profile solely to exercise the engine outside the initial food study's detection domain.

The proposed estimand is exposure-weighted **candidate toxicity-evidence coverage** (EWTEC), not effect magnitude, internal dose, threshold adequacy, causal inference, or human-health risk. The matching stages address scientific representativeness in progressively more specific dimensions. Study quality is a separate screening dimension; the availability of evidence does not establish its relevance to a human adverse outcome, and absence of qualifying studies does not indicate safety.

## 2.2. Data sources and study eligibility

### 2.2.1. Occurrence and dietary exposure

The starting source is Pham et al. [1], which reports food-category estimates of particle count and mass intake for Korea and broad polymer and size information. The available Tables 1–2 are aggregate exposure estimates; a joint size × polymer × morphology distribution is not reconstructible from their separate marginal summaries. We will seek the original validated particle/sample records and, independently, review public food occurrence and dietary datasets, including Hayder et al. [2] and its supplementary materials. Accessibility, terms, granularity and completeness of these sources remain to be checked. A source without joint characteristics can inform descriptive totals or missingness but will not be transformed into synthetic joint strata for empirical EWTEC.

Before extraction we will freeze the search window, target population and eligibility rules in a versioned protocol. We propose searching PubMed, Web of Science and Scopus (subject to access), reference lists and data repositories, with a reproducible strategy such as:

```text
(microplastic* OR nanoplastic* OR "micro-plastic*" OR "nano-plastic*")
AND (food OR diet* OR drinking-water OR beverage* OR seafood OR ingestion)
AND (occurrence OR concentration OR abundance OR particle* OR exposure)
```

Database-specific field queries, dates, inclusion decisions and full-text exclusion reasons will be recorded, using PRISMA-compatible flow and reporting as appropriate to the final evidence-synthesis design [3]. Include studies that report original measured occurrence or source-traceable joint profiles, an interpretable food/sample unit, identification method, size measurement basis and food provenance. The QA form will record blanks/contamination correction, polymer confirmation, recovery, sampling/representativeness, detection-size window, analyzable fraction, reporting units, and preparation effects. Sources with insufficient information are retained in an extraction ledger but excluded from the primary eligible joint-profile analysis or assigned unresolved characteristic fields when weights can still be traced. No fabricated imputations will be treated as measured values. Two reviewers will independently pilot and refine inclusion and extraction decisions before the main search.

### 2.2.2. Toxicity evidence

We used a pinned ToMEx 2.0 Human Health app search dataset [4] for the prototype. The upstream source is `SCCWRP/ToMEx_HumanHealth/human_search_tomex2.RDS`; Git blob SHA `9a368e96e5575d4657a3b771b5bacb2b5540744c`, file SHA-256 `b260ba97ec960fea5e905279425b99b75ae2e713597c85220464d0a572617a62`. The importer verified the blob identity, decoded 7,499 rows with 111 fields, and identified 78 distinct DOI strings. The source snapshot is consistent with the row count and publication count in Table 2 of [4]. Row-level counts are not independent experiments or publications; multiple endpoints, doses and repeated rows may derive from the same study. All original records are preserved locally; 592 additional identical rows require source experiment-identity adjudication. The app's displayed representative length is not treated as a verified measured distribution. The importer and schema are versioned; the original RDS, raw records and local SQLite file are not redistributed pending explicit data reuse terms.

The primary prototype restricts comparison to particle-only exposures. Other studies (e.g., chemical co-exposure and leachate) are separately excluded, not taken as evidence of absent particle effects. We will check the DOI-linked papers to confirm experimental particle characteristics, nominal versus measured dose, dosing basis, species/model, exposure route, duration, endpoint definition, experimental controls, and reporting quality. For later hazard-specific analyses, dose and duration compatibility will require their own validated rules and models; these are not implemented in the current matching index.

## 2.3. Harmonization, scenario construction and provenance

Raw labels and original units will be stored alongside normalized values, source identifiers and extraction decisions. Polymer mapping uses audited canonical codes rather than unverified equivalence of subclasses (e.g., the prototype does not automatically collapse LDPE and HDPE into PE). Shape classes and route vocabulary are explicitly mapped; unresolvable values remain unknown. Sizes are normalized to µm only with a verified conversion and measurement basis. For a joint stratum i with observed or otherwise explicitly supported size bounds [a_i,b_i], both bounds must be positive and a_i ≤ b_i. Point-valued particles are represented as a_i = b_i. Aggregated abundance, mass, size distribution, sample-level observations and experimental records remain distinct grains.

For each nonoverlapping food-specific stratum, source-derived contribution to weekly intake may be calculated as:

- E_i^N = c_i^N × q_f, where c_i^N is particles per food consumption unit and q_f is that same consumption unit/week; or
- E_i^M = c_i^M × q_f, where c_i^M is µg per corresponding consumption unit.

For measured counts from a subsample, use an independently justified and documented weighting/expansion and consumption model. Consistent units, preparation, sampling weights and target population are required. For mass, use independently reported/validated mass or explicitly justified particle geometry and density calculations with their uncertainty, not arbitrary conversion of particle count. Number- and mass-weighted analyses will be separate. Each profile ID must be unique in a single scenario; profiles must be disjoint for the numerator and denominator. Technical replicates and alternative measurements of the same food intake cannot be added without an explicit estimator. When a characteristic is missing but the exposure contribution is known, retain its weight in the unresolved fraction. When a weight is missing, do not calculate that weighted metric or discard the stratum; report denominator unavailability until a documented model resolves it. A fully documented count of profiles can be reported separately as unweighted descriptive coverage.

We will model source provenance at study, sample/profile and toxicity evidence-row levels. The initial SQLite database separates `source_snapshot`, `study`, `toxicity_record`, `occurrence_observation` and `match_assessment`; the v0.4 CLI reads the toxicity store and a validated joint-profile CSV in memory and emits local JSON. It does not mutate the scientific match table. Proposed RDF/OWL terms will be mapped to validated external vocabularies (e.g., PROV-O for provenance, OBI/BAO for appropriate assays after checking terms), with stable internal IDs and SHACL constraints for required identifiers, units, grain and provenance. The current implementation does not claim an independently validated ontology or production graph query system.

## 2.4. Evidence comparison algorithm

The prototype uses four nested levels and an orthogonal quality policy. All comparisons are restricted to particle-only studies and are screening hypotheses, not proof of physical or biological equivalence.

| Rule | Criterion | Known contradiction | Unresolved |
|---|---|---|---|
| L1 | Equal audited polymer code | Different known polymers | Either unknown |
| L2 | L1 + whole exposure stratum contained within the toxicity point's tolerance band | Disjoint bands | Missing size or partial support |
| L3 | L2 + same mapped morphology | Different known shape | Missing/unsupported morphology |
| L4 | L3 + compatible experimental exposure context | Known noneligible route/model | Unresolved model/route |
| Q | Orthogonal option: all three ToMEx source flags Pass | Any Fail | Unknown, scoring not available or other unresolved value |

### 2.4.1. Size

For toxicity representative length t_j and multiplicative factor k ≥ 1, define T_j(k) = [t_j/k, k t_j]. Given exposure stratum S_i = [a_i,b_i], the size screen is positive when S_i is fully contained in T_j(k), negative when the intervals are disjoint, and unresolved when they intersect but the band does not fully cover the exposure stratum. Boundary touching is an intersection; for a point observation contained exactly on the boundary this is positive; a partially overlapping nonpoint stratum remains unresolved. For missing or invalid length metadata the size screen is unresolved. A support band is explicitly an operational sensitivity parameter, not a statistical confidence interval or proven equal toxicity. Using whole-bin containment avoids awarding full coverage to a wide bin with only a small overlap, but is conservative. The initial factor k=2 is a provisional implementation default, not an established scientific threshold. We will prespecify k=1,1.5,2,3 as sensitivity settings, report all outcomes, and validate size bases from the original papers. More defensible distribution-based overlap methods will be considered once actual joint distributions are available [5,6].

### 2.4.2. Route and quality

Direct mode requires in vivo food exposure for a food profile or drinking-water exposure for a water profile. Ingestion proxy mode permits food, drinking water, or gavage; it does not assume gavage and diet have equal toxicokinetics. In vitro exposure is not equated with ingestion. The primary scientific analysis should treat direct mode as the stricter interpretation, with proxy mode labeled sensitivity; the browser demonstration defaults to broader proxy mode to show workflow behavior. At L1–L3 route is not required; these levels are exploratory.

The quality screen uses the three existing ToMEx source flags (Particle Red Criteria Pass, Design Red Criteria Pass, Risk Red Criteria Pass), not a new independent QA score. In the strict setting all must equal Pass; any Fail excludes the row; unavailable scores are indeterminate. The unfiltered setting leaves quality unconstrained, not validated. QA and matching thresholds will be frozen with supervisor/independent reviewer input before empirical inference.

### 2.4.3. Three-state logic and DOI threshold

For any profile–record pair, a known contradiction on any required criterion excludes the pair even when another criterion is missing. If all required predicates are positive the pair is a candidate; otherwise it is indeterminate. At the profile level, a profile missing any required exposure characteristic is indeterminate. Otherwise let D_i be the set of distinct DOI strings among candidate rows; let P_i be the union of D_i and distinct DOI strings in indeterminate rows. For minimum d ≥ 1:

- matched if |D_i| ≥ d;
- indeterminate if |D_i| < d but |P_i| ≥ d;
- unmatched if |P_i| < d.

A completely empty toxicity reference set is rejected, and a nonempty snapshot with no matching rows does not imply absence of all global scientific evidence. The default d=1 tests evidence existence and d=2 assesses robustness to a minimum of two DOI strings. DOI counts do not prove independent experiments or independent evidence (multiple publications may reuse data). Full-text adjudication of study and experiment identity is required for inference.

## 2.5. Exposure-weighted evidence coverage and uncertainty

Let M, U and I be the matched, unmatched and indeterminate partition for a fixed scenario and ruleset. Let W_M = Σ_(i∈M) E_i, W_U and W_I analogously, and W = W_M + W_U + W_I. Define:

- Conditional evaluable coverage C_eval = W_M / (W_M + W_U), if W_M + W_U > 0.
- Indeterminate exposure share R_I = W_I / W, if W > 0.
- Full-scenario identification bounds C_lower = W_M / W and C_upper = (W_M + W_I) / W.

The bounds make two extreme assumptions (all indeterminate weight unresolved as nonmatching versus matching) and do not constitute a confidence interval. All three quantities are reported alongside the numerator, evaluated and total denominator in physical units. Empty and zero-weight denominators are undefined, never silently zero. With missing weights, both weighted metrics are analyzed independently; a missing mass weight invalidates the mass-weighted metric but not a fully specified number metric. Unknown attributes and low-confidence matches are not inferred as safe/unsafe. For profile counts set E_i=1; that is an unweighted index and must not be labeled particle- or mass-weighted.

The unit of statistical resampling for toxicity will be publication/independently adjudicated experimental source clusters, and for occurrence the food sampling unit or study, depending on the design. After obtaining sufficient data we will predefine a cluster-bootstrap scheme (e.g., 2,000 replications and a fixed seed) for sampling uncertainty, preserving paired attributes, weights and within-cluster dependence. We will report bootstrap intervals separately from identification bounds, monitor sparse/empty replicates, and will not bootstrap endpoint rows as if independent. Sensitivity will cover factor, route policy, quality, minimum DOI, size window, source inclusion, polymer mappings, analytical detection windows, handling of ambiguous records and alternative number/mass denominators. A prioritization table may rank food/particle strata by unmatched or unresolved exposure contribution, with separate status categories rather than ranking health risk.

## 2.6. Validation and knowledge-graph evaluation

A structured review form will guide two independent curators to code a stratified sample of papers and profiles, covering positive, negative and unresolved predictions across polymer, size and model. Before main analysis, we will agree on a target sample size and sampling probabilities using pilot prevalence and desired uncertainty in agreement/precision estimates. Reviewers will be blinded to algorithm outcomes where feasible; disagreements will be adjudicated. The reference labels will retain uncertainty and record reasons. Report full three-class confusion matrix, precision, recall, F1 per class and inter-reviewer agreement, with cluster-aware uncertainty and study-level holdouts. Avoid tuning matching rules on the same studies used for held-out validation. At prototype stage, Python tests cover tri-state logic, partial/full/disjoint size bands, missing inputs, DOI de-duplication, routes, quality, missing and zero weights and nested candidate monotonicity. The browser and Python weighted calculations will be checked on all predefined scenarios. These software tests are not validation of toxicological equivalence.

The graph's utility will be tested against a relational baseline using an identical evidence snapshot and predefined competency questions: retrieve matching DOI/record provenance; explain excluded/indeterminate cases; identify gaps after changing particle characteristic thresholds; retrieve studies/food categories with their source locators. Compare result-set agreement, provenance traceability and query performance using repeated timed runs and fixed hardware, documenting data/model versions and queries. KG does not inherently improve statistical accuracy; it must offer validated semantics or query/provenance value over SQL.

## 2.7. Reproducibility and current implementation

The prototype comprises a hash-pinned ToMEx ingestion pipeline, normalized local SQLite schema, versioned Python EWTEC engine, CSV schema and explicitly synthetic regression fixtures, plus a browser interface that computes weighted metrics from precomputed aggregate candidate summaries. The public/browser view deliberately cannot match arbitrary new particle profiles without the local source data; its controls adjust 128 fixed rule combinations and hypothetical weights. The arbitrary-profile matcher is the local CLI, which rejects food-category aggregates in real mode and requires explicit confirmation of validated joint disjoint profiles and common population/time-unit assumptions. Neither a software gate nor the user confirmation independently verifies those scientific assumptions. Real-source coverage output is not produced until actual eligible inputs are curated; real match results should be reviewed and remain local until authorization and data terms are confirmed. Code, ruleset version, source hashes, input provenance, and reproducible test commands will be archived; if permissions permit, provide suitable data access documentation.

```bash
# Reconstruct pinned dataset locally (do not commit DB/RDS)
python pipeline/ingest_tomex.py --download --db pipeline/private/tomex2.sqlite --summary data/tomex_2_screening_summary.json
# Run tested candidate-weighting engine (fictional inputs)
python pipeline/coverage_engine.py --db pipeline/private/tomex2.sqlite \
  --profiles data/synthetic_joint_profiles.csv --mode synthetic \
  --out pipeline/private/synthetic_result.json
# After source curation, run arbitrary validated joint profiles in real mode
python pipeline/coverage_engine.py --db pipeline/private/tomex2.sqlite \
  --profiles /private/validated_joint_profiles.csv --mode real \
  --confirm-joint-nonoverlap --route direct --out pipeline/private/real_result.json
python pipeline/test_coverage_engine.py
node validate.mjs
```

## 2.8. Planned result exhibits (not completed results)

1. Study inclusion flow, data provenance and completeness matrix.
2. Nested L1–L4 candidate/study availability by exposure stratum; number and mass coverage, indeterminate share and identification bounds for each rule.
3. Food-type × material/size/shape gap map weighted by intake contribution; uncertainty and sensitivity by detection window, quality and route.
4. Independent curator validation and SQL/KG comparison.

## References

1. Pham DT, Kim J, et al. (2023). Analysis of microplastics in various foods and assessment of aggregate human exposure via food consumption in Korea. *Environmental Pollution* 322, 121153. https://doi.org/10.1016/j.envpol.2023.121153
2. Hayder M, Laan MM, van Wezel AP (2026). Exposure to microplastics from food: Comparative analysis of food types and quantification techniques. *Journal of Hazardous Materials* 501, 140657. https://doi.org/10.1016/j.jhazmat.2025.140657
3. PRISMA 2020 guidance (and suitable extension for evidence synthesis design). https://www.prisma-statement.org/prisma-2020
4. Hampton et al. (2025). The Toxicity of Microplastics Explorer (ToMEx) 2.0. *Microplastics and Nanoplastics* 5, 38. https://doi.org/10.1186/s43591-025-00145-6 ; source repository https://github.com/SCCWRP/ToMEx_HumanHealth
5. Koelmans et al. (2022). Risk assessment of microplastic particles. *Nature Reviews Materials*. https://doi.org/10.1038/s41578-021-00411-y
6. Redondo-Hasselerharm PE et al. (2024). Source-specific probabilistic risk assessment of microplastics in soils applying quality criteria and data alignment methods. *Journal of Hazardous Materials* 467, 133732. https://doi.org/10.1016/j.jhazmat.2024.133732
7. Hapich H, Cowger W, Gray AB (2024). Microplastics and Trash Cleaning and Harmonization (MaTCH): Semantic Data Ingestion and Harmonization Using Artificial Intelligence. *Environmental Science & Technology* 58, 20502–20512. https://doi.org/10.1021/acs.est.4c02406
8. Gouin T et al. (2024). Addressing the relevance of polystyrene nano- and microplastic particles used to support exposure, toxicity and risk assessment: implications and recommendations. *Particle and Fibre Toxicology* 21, 39. https://doi.org/10.1186/s12989-024-00599-1

**Decisions pending supervisor consultation:** eligibility and analytical size domain; access and rights for occurrence data; whether reported representative lengths can support the size-band rule; grade of source quality and endpoints; direct versus proxy route primary analysis; minimum evidence threshold; population-specific consumption weights; validation sample design; prior-art comparison and journal target. The proposed EWTEC name and formulation are working concepts, not established or demonstrated novel.
