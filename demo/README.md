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
