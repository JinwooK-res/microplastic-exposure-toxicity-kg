# v0.5: RDF evidence graph

## Reproduction
Use the existing hash-pinned ToMEx ingestion described in RESEARCH_PROTOCOL.md.
Keep the RDS/SQLite and generated row-level RDF outside this checkout.

```sh
python pipeline/kg_build.py --db ../private/tomex2_local.sqlite \
  --private-output ../private/evidence.nt --summary data/kg_aggregate_summary.json
# Optional independent strict syntax parser (Linux with libserd):
python pipeline/validate_rdf_serd.py ../private/evidence.nt pipeline/kg_ontology.ttl pipeline/kg_shapes.ttl
node validate.mjs
```

The current snapshot produced 165,274 unique RDF statements and 7,647 unique
subject IRIs. The local graph includes 7,499 ToMEx source records, 78 distinct
toxicity DOI, 26 category × method exposure estimates, 7 explicitly synthetic
joint profiles, and 690 synthetic profile-to-candidate-record links under
the default v0.4 rules. A record is not necessarily an independent experiment.
The source data remain distinct from the published food-category exposure
estimates (Pham et al., DOI 10.1016/j.envpol.2023.121153). No observed exposure
profile-to-toxicity relation has been asserted.

## Semantic design
- Provisional vocabulary: https://example.org/mp-evidence/vocab/ (not a
  resolved ontology service); individual DOI IRIs are normalized DOI links.
- ToxicityEvidenceRecord → reportedBy → ToxicityStudy; records retain source
  row and PROV wasDerivedFrom snapshot. Canonical polymer/shape are linked
  only when mapped. UNMAPPED is an administrative grouping, never a polymer.
- PublishedExposureEstimate → foodCategory, method, source table, number
  per person-week and mass g/person-week. The published original data's
  food-category grain precludes real particle-level joins.
- SyntheticJointProfile → MatchAssessment → candidateEvidence under an
  explicit ScreeningRuleset (level 4, factor 2, proxy ingestion, all three
  source quality flags Pass, minimum one DOI). This is screening, not causality.
- Preserve representative length, source quality fields and routes; do not
  infer experimental arms, measurement ranges, toxicological equivalence or risk.

## Validation
Strict independent libserd parser accepted the generated N-Triples graph
(165,274 statements), ontology Turtle (60) and SHACL Turtle (76).
Five supplied SPARQL basic graph pattern queries were executed by a restricted
Python SELECT DISTINCT evaluator against the serialized graph. Exact result
tuples were compared with the underlying SQLite/JSON or existing rule engine:
records 7,499; polymer/route 7,499; direct PE food + particle only + all flags
Pass 98 (1 DOI); published category-by-method 26; synthetic candidate pairs
690. No live endpoint, full SPARQL implementation, or SHACL engine is installed.
SHACL shapes are a draft, syntax validated only.

For a standards-compliant deployment, import private evidence.nt into an RDF
store on an authorized machine (e.g., Apache Jena/Fuseki, RDFLib). Execute
queries/*.rq and run SHACL separately. RDFLib and pySHACL were unavailable in
this execution environment; the supplied queries do not depend on our custom
evaluator syntax. Full external-engine parity has not been tested.
Official standards: https://www.w3.org/TR/rdf11-concepts/ ,
https://www.w3.org/TR/n-triples/ , https://www.w3.org/TR/sparql11-query/ ,
https://www.w3.org/TR/prov-o/ , https://www.w3.org/TR/shacl/ .

## Distribution policy
Only aggregate counts and query definitions are included in the demo JSON/JS.
No row-level ToMEx RDF, source database, individual DOI list, or raw records
are checked in or deployed. Confirm source terms before redistributing
row-level derived data. Real occurrence data must be recovered and verified
before calculating actual exposure-weighted evidence coverage.
