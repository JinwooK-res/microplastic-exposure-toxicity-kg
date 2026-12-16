"""Generate a private RDF 1.1 N-Triples graph from the pinned ToMEx SQLite DB.

Only aggregate counts are exported for the demo. No raw ToMEx rows or DOI
lists are published. Synthetic profiles are explicitly separate entities.
"""
import argparse, json, sqlite3, math, hashlib
from pathlib import Path
from urllib.parse import quote
from collections import defaultdict
from coverage_engine import load_profiles, Rules, pair_state, assess, YES, read_tox
from kg_query import Graph

ROOT=Path(__file__).resolve().parent.parent
V="https://example.org/mp-evidence/vocab/"
I="https://example.org/mp-evidence/id/"
RDF="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
RDFS="http://www.w3.org/2000/01/rdf-schema#"
XSD="http://www.w3.org/2001/XMLSchema#"
PROV="http://www.w3.org/ns/prov#"

def iri(url):return "<"+url+">"
def node(kind,key):return iri(I+kind+"/"+quote(str(key),safe=""))
def doi(v):return iri("https://doi.org/"+quote(v,safe="/:.-_()"))
def literal(v):
    if isinstance(v,bool):return '"'+str(v).lower()+'"^^'+iri(XSD+"boolean")
    if isinstance(v,int):return '"'+str(v)+'"^^'+iri(XSD+"integer")
    if isinstance(v,float):
        if not math.isfinite(v):raise ValueError("Invalid number")
        return '"'+repr(v)+'"^^'+iri(XSD+"double")
    # JSON escapes for control characters, quotes and backslashes also satisfy N-Triples
    return json.dumps(str(v),ensure_ascii=False)

class Writer:
    def __init__(self):self.t=set()
    def add(self,s,p,o):self.t.add((s,iri(p),o))
    def val(self,s,p,o):
        if o is not None:self.add(s,V+p,literal(o))
    def type(self,s,k):self.add(s,RDF+"type",iri(V+k))
    def concept(self,kind,code,cls):
        n=node(kind,code);self.type(n,cls);self.add(n,RDFS+"label",literal(code));return n
    def save(self,path):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text("".join(" ".join(t)+" .\n" for t in sorted(self.t)),encoding="utf-8")

def build(db,profiles_path,private,summary):
    _,meta=read_tox(db)
    con=sqlite3.connect(Path(db).resolve().as_uri()+"?mode=ro",uri=True);con.row_factory=sqlite3.Row
    rows=[dict(r) for r in con.execute("SELECT * FROM toxicity_record ORDER BY source_row")]
    g=Writer();snap=node("snapshot",meta["snapshot_id"])
    g.type(snap,"SourceSnapshot")
    g.add(snap,PROV+"wasDerivedFrom",doi(meta["publication_doi"]))
    for k in ("source_url","blob_sha","sha256","data_grain","record_count","field_count"):
        g.val(snap,k,meta[k])
    for r in rows:
        n=node("record",r["record_id"]);s=doi(r["doi"])
        g.type(n,"ToxicityEvidenceRecord");g.type(s,"ToxicityStudy")
        g.add(n,PROV+"wasDerivedFrom",snap);g.add(n,V+"reportedBy",s)
        g.val(n,"sourceRow",r["source_row"])
        # Unknown/unmapped is an explicit grouping bucket; it is NOT a polymer identity.
        g.add(n,V+"polymerGroup",g.concept("polymer",r["polymer_code"] or "UNMAPPED","PolymerGroup"))
        if r["polymer_code"]:g.add(n,V+"hasPolymer",g.concept("polymer",r["polymer_code"],"Polymer"))
        if r["shape_code"]:g.add(n,V+"hasShape",g.concept("shape",r["shape_code"],"Shape"))
        g.add(n,V+"routeScope",g.concept("route",r["route_scope"],"RouteScope"))
        for src,dst in {"polymer_raw":"polymerRaw","shape_raw":"shapeRaw","particle_length_um":"representativeLengthUm",
            "length_basis":"lengthBasis","model_raw":"modelRaw","species_raw":"speciesRaw","experiment_type":"experimentType",
            "route_raw":"routeRaw","endpoint_raw":"endpointRaw","endpoint_broad":"endpointBroad","effect_raw":"effectRaw",
            "quality_particle_raw":"qualityParticle","quality_design_raw":"qualityDesign","quality_risk_raw":"qualityRisk"}.items():
            g.val(n,dst,r[src])
    pham=json.loads((ROOT/"data/pham_2023_published_exposure.json").read_text())
    paper=doi(pham["doi"]);g.type(paper,"ExposureStudy");g.val(paper,"title",pham["title"])
    for r in pham["records"]:
        food=g.concept("food",r["food"],"FoodCategory")
        for method,nk,mk in [("deterministic","detN","detG"),("monte_carlo","mcN","mcG")]:
            n=node("estimate",r["id"]+"-"+method);g.type(n,"PublishedExposureEstimate")
            g.add(n,PROV+"wasDerivedFrom",paper);g.add(n,V+"foodCategory",food)
            g.val(n,"method",method);g.val(n,"sourceTable","Table 1" if method=="deterministic" else "Table 2")
            g.val(n,"numberPerPersonWeek",float(r[nk]));g.val(n,"massGPerPersonWeek",float(r[mk]))
    profiles=load_profiles(profiles_path,"synthetic");rules=Rules();rule=node("ruleset","ewtec-v0.4-default")
    g.type(rule,"ScreeningRuleset")
    for k,v in vars(rules).items():g.val(rule,k,v)
    expected={}
    for p in profiles:
        n=node("synthetic-profile",p["profile_id"]);a=node("assessment",p["profile_id"]+"-default")
        g.type(n,"SyntheticJointProfile");g.val(n,"synthetic",True)
        for k,v in p.items():g.val(n,k,v)
        g.type(a,"MatchAssessment");g.add(a,V+"assessesProfile",n);g.add(a,V+"usesRuleset",rule)
        g.add(a,PROV+"wasDerivedFrom",snap)
        result=assess(p,rows,rules);g.val(a,"assessmentStatus",result["status"])
        expected[n]=set()
        for r in rows:
            if pair_state(p,r,rules)==YES:
                rec=node("record",r["record_id"]);g.add(a,V+"candidateEvidence",rec)
                expected[n].add((rec,doi(r["doi"])))
    g.save(private)
    # Parse the serialized RDF independently; all subsequent queries read graph only.
    graph=Graph(private)
    def q(name):return graph.select((ROOT/"pipeline/queries"/(name+".rq")).read_text())
    records=q("records");groups=q("polymer_route");direct=q("direct_pe");pub=q("published");candidates=q("candidates")
    # Verify actual identifiers, not just counts, across the relational-to-RDF boundary.
    assert set(records)=={(node("record",r["record_id"]),doi(r["doi"]),snap) for r in rows}
    sql_groups=con.execute("SELECT record_id,doi,COALESCE(polymer_code,'UNMAPPED'),route_scope FROM toxicity_record").fetchall()
    assert set(groups)=={(node("record",r[0]),doi(r[1]),node("polymer",r[2]),node("route",r[3])) for r in sql_groups}
    direct_sql=con.execute("""SELECT record_id,doi FROM toxicity_record WHERE polymer_code='PE' AND route_raw='Food'
       AND experiment_type='Particle Only' AND quality_particle_raw='Pass' AND quality_design_raw='Pass' AND quality_risk_raw='Pass'""").fetchall()
    assert set(direct)=={(node("record",r[0]),doi(r[1])) for r in direct_sql}
    expected_pub={(node("estimate",r["id"]+"-"+m),node("food",r["food"]),literal(m),literal(float(r[n])),literal(float(r[g])))
      for r in pham["records"] for m,n,g in [("deterministic","detN","detG"),("monte_carlo","mcN","mcG")]}
    assert set(pub)==expected_pub
    assert set(candidates)=={(p,r,s) for p,rs in expected.items() for r,s in rs}
    # Cardinality / provenance checks directly on RDF triples; no SHACL engine here.
    for rec,study,snapshot in records:
        byp=defaultdict(list)
        for _,p,o in graph.s[rec]:byp[p].append(o)
        for p in (V+"sourceRow",V+"reportedBy",PROV+"wasDerivedFrom",V+"polymerGroup",V+"routeScope"):
            assert len(byp[iri(p)])==1
        assert snapshot==snap
        assert not (iri(V+"hasPolymer") in byp and node("polymer","UNMAPPED") in byp[iri(V+"hasPolymer")])
    assert not any(p==iri(V+"candidateEvidence") and
                   (s,iri(RDF+"type"),iri(V+"PublishedExposureEstimate")) in graph.triples for s,p,o in graph.triples)
    # Aggregate projection only. No individual-record IRIs, DOI lists, or raw rows.
    labels={node("polymer",r[2]):r[2] for r in sql_groups}
    route_labels={node("route",r[3]):r[3] for r in sql_groups}
    by=defaultdict(lambda:[set(),set()])
    poly=defaultdict(lambda:[set(),set()])
    for r,s,p,route in groups:
        by[p,route][0].add(r);by[p,route][1].add(s)
        poly[p][0].add(r);poly[p][1].add(s)
    aggregate=[{"polymer":labels[p],"scope":route_labels[route],"rows":len(vals[0]),"dois":len(vals[1])} for (p,route),vals in by.items()]
    totals=[{"polymer":labels[p],"rows":len(vals[0]),"dois":len(vals[1])} for p,vals in poly.items()]
    checks=[{"query":"records.rq","result":len(records),"unit":"evidence rows","comparison":"SQLite row, DOI and snapshot identifiers"},
            {"query":"polymer_route.rq","result":len(groups),"unit":"row / grouping tuples","comparison":"SQLite row, DOI, polymer and route identifiers"},
            {"query":"direct_pe.rq","result":len(direct),"unit":"rows","comparison":"SQLite PE + food route + particle only + all 3 quality flags Pass"},
            {"query":"published.rq","result":len(pub),"unit":"category × method estimates","comparison":"Published JSON category, method and both numeric values"},
            {"query":"candidates.rq","result":len(candidates),"unit":"synthetic-profile candidate pairs","comparison":"Existing v0.4 rule engine candidate identifiers"}]
    out={"version":"0.5.0","snapshot":meta["snapshot_id"],"source_sha256":meta["sha256"],"record_count":len(records),
         "study_count":len(set(x[1] for x in records)),"triples":len(graph.triples),"subject_count":len(graph.s),
         "exposure_estimates":len(pub),"profiles":len(profiles),"candidate_pairs":len(candidates),
         "direct_pe_dois":len({x[1] for x in direct}),"checks":checks,
         "polymers":sorted(totals,key=lambda x:-x["rows"]),"groups":sorted(aggregate,key=lambda x:(x["polymer"],x["scope"])),
         "profile_counts":[{"id":p["profile_id"],"rows":len(expected[node("synthetic-profile",p["profile_id"])]),
          "dois":len({x[1] for x in expected[node("synthetic-profile",p["profile_id"])]})} for p in profiles],
         "graph_sha256":hashlib.sha256(private.read_bytes()).hexdigest(),
         "query_engine":"Restricted SELECT DISTINCT basic graph pattern evaluator; not full SPARQL/SHACL",
         "queries":{name:(ROOT/"pipeline/queries"/name).read_text() for name in ["records.rq","polymer_route.rq","direct_pe.rq","published.rq","candidates.rq"]}}
    summary.parent.mkdir(parents=True,exist_ok=True);summary.write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:out[k] for k in ("record_count","study_count","triples","subject_count","exposure_estimates","candidate_pairs","direct_pe_dois","checks")},indent=2))
    con.close()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True,type=Path)
    p.add_argument("--profiles",default=ROOT/"data/synthetic_joint_profiles.csv",type=Path)
    p.add_argument("--private-output",required=True,type=Path)
    p.add_argument("--summary",required=True,type=Path)
    a=p.parse_args()
    if a.private_output.resolve().is_relative_to(ROOT.resolve()):p.error("Keep row-level RDF outside the distributable checkout")
    build(a.db,a.profiles,a.private_output,a.summary)
