"""EWTEC v0.4: provenance-aware screening and weighted evidence coverage.

Run against the local, hash-pinned ToMEx SQLite snapshot. The scientific
quantity is candidate-evidence coverage, never health risk. Source-row data
stay local; the public demonstration exports only coarse aggregate counts
on explicitly synthetic occurrence profiles and weights.
"""
from __future__ import annotations
import argparse, csv, json, math, sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from collections import Counter
from ingest_tomex import BLOB_SHA, SNAPSHOT_ID

VERSION = "ewtec-v0.4.0"
POLYMERS = {"PE","PP","PET","PS","PVC","PMMA","PA","PU","TR","HDPE","LDPE","PC","PTFE","PLA","POM","PVA"}
SHAPES = {"sphere","fragment","fiber","film","foam","pellet","irregular"}
ROUTES = {"food","water","oral_unspecified"}
WEIGHTS = {"number":"weight_particles_week","mass":"weight_ug_week"}
SOURCE_COLUMNS = ("profile_id","scenario_id","grain","food_category","polymer","size_low_um","size_high_um","shape","target_route","weight_particles_week","weight_ug_week","source_doi","source_locator","qa_status")
MISSING = {"","unknown","na","n/a","not reported","not applicable","unmapped"}
YES, NO, UNKNOWN = "candidate", "excluded", "indeterminate"
MATCHED, UNMATCHED, INDET = "matched", "unmatched", "indeterminate"

@dataclass(frozen=True)
class Rules:
    level:int=4
    factor:float=2.0
    route_policy:str="proxy"
    quality:str="all_pass"
    min_dois:int=1
    def __post_init__(self):
        if self.level not in range(1,5):raise ValueError("level must be 1–4")
        if not math.isfinite(self.factor) or self.factor<1:raise ValueError("factor must be finite and >=1")
        if self.route_policy not in {"direct","proxy"}:raise ValueError("unknown route policy")
        if self.quality not in {"any","all_pass"}:raise ValueError("unknown quality policy")
        if not isinstance(self.min_dois,int) or self.min_dois<1:raise ValueError("minimum DOI count must be positive")

def known(v):
    return None if v is None or str(v).strip().lower() in MISSING else str(v).strip()

def positive(v, name, allow_zero=False):
    if known(v) is None:return None
    try:x=float(v)
    except (ValueError,TypeError):raise ValueError(f"{name}: expected a number or blank")
    if not math.isfinite(x) or x<0 or (not allow_zero and x==0):
        raise ValueError(f"{name}: invalid value {v!r}")
    return x

def canonical(v, vocabulary, name, upper=False):
    k=known(v)
    if k is None:return None
    k=k.upper() if upper else k.lower()
    if k not in vocabulary:raise ValueError(f"{name}: unmapped label {v!r}; map explicitly or use blank")
    return k

def load_profiles(path, mode, confirm_joint=False):
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames) or not set(SOURCE_COLUMNS)<=set(reader.fieldnames):
            raise ValueError("Missing or duplicate CSV columns; use joint_profile_template.csv")
        profiles=[];seen=set()
        for row_no,row in enumerate(reader,2):
            if None in row:raise ValueError(f"CSV row {row_no} has extra values")
            p={k:known(row[k]) for k in SOURCE_COLUMNS}
            if any(p[k] is None for k in ("profile_id","scenario_id","food_category","grain","source_locator")):
                raise ValueError(f"Row {row_no}: missing ID, scenario, grain, food or provenance")
            if p["profile_id"] in seen:raise ValueError("Duplicate profile_id")
            seen.add(p["profile_id"])
            if mode=="synthetic":
                if p["grain"]!="synthetic_joint_profile" or p["qa_status"]!="fixture":
                    raise ValueError("Synthetic input must be synthetic_joint_profile/fixture")
            elif mode=="real":
                if not confirm_joint:raise ValueError("Real mode requires explicit confirmation of disjoint, validated joint exposure strata and units")
                if p["grain"]!="joint_profile" or p["qa_status"]!="verified" or not (p["source_doi"] or "").lower().startswith("10."):
                    raise ValueError("Real rows require verified joint profiles, DOI and source locator; food-level marginals are ineligible")
            else:raise ValueError("Unknown data mode")
            p["polymer"]=canonical(p["polymer"],POLYMERS,"polymer",upper=True)
            p["shape"]=canonical(p["shape"],SHAPES,"shape")
            p["target_route"]=canonical(p["target_route"],ROUTES,"target_route")
            for k in ("size_low_um","size_high_um"):p[k]=positive(p[k],k)
            lo,hi=p["size_low_um"],p["size_high_um"]
            if (lo is None)!=(hi is None):raise ValueError("Size interval must have both bounds or neither")
            if lo is not None and hi<lo:raise ValueError("Reversed size interval")
            for k in WEIGHTS.values():p[k]=positive(p[k],k,allow_zero=True)
            profiles.append(p)
    if len({p["scenario_id"] for p in profiles})>1:raise ValueError("Do not combine different populations/scenarios in one denominator")
    return profiles

def read_tox(path):
    uri=Path(path).resolve().as_uri()+"?mode=ro"
    with sqlite3.connect(uri,uri=True) as con:
        con.row_factory=sqlite3.Row
        meta=con.execute("SELECT * FROM source_snapshot").fetchall()
        if len(meta)!=1 or meta[0]["snapshot_id"]!=SNAPSHOT_ID or meta[0]["blob_sha"]!=BLOB_SHA:
            raise ValueError("Unsupported toxicity snapshot")
        rows=[dict(r) for r in con.execute("""SELECT doi,experiment_type,polymer_code,shape_code,particle_length_um,model_raw,route_raw,
           quality_particle_raw,quality_design_raw,quality_risk_raw FROM toxicity_record""")]
        if len(rows)!=7499 or len({r["doi"] for r in rows})!=78:raise ValueError("Unexpected snapshot dimensions")
        return rows,dict(meta[0])

def equal(a,b):
    return UNKNOWN if a is None or b is None else YES if a==b else NO

def required_profile_known(p,r):
    return (p["polymer"] is not None and
            (r.level<2 or p["size_low_um"] is not None) and
            (r.level<3 or p["shape"] is not None) and
            (r.level<4 or (p["target_route"] is not None and not (r.route_policy=="direct" and p["target_route"]=="oral_unspecified"))))

def size_check(p,t,factor):
    """Conservative whole-bin containment in a multiplicative tolerance;
    partial support is indeterminate, not full support or evidence absence."""
    lo,hi=p["size_low_um"],p["size_high_um"]; t=t["particle_length_um"]
    if lo is None or hi is None or t is None or not math.isfinite(t) or t<=0:return UNKNOWN
    lower,upper=t/factor,t*factor
    if hi<lower or lo>upper:return NO
    if lo>=lower and hi<=upper:return YES
    return UNKNOWN

def route_check(p,t,policy):
    model=t["model_raw"];route=known(t["route_raw"]);target=p["target_route"]
    if model is None:return UNKNOWN
    if model!="In Vivo":return NO
    if target is None or route is None:return UNKNOWN
    if policy=="proxy":return YES if route in {"Food","Drinking Water","Gavage"} else NO
    direct={"food":"Food","water":"Drinking Water"}
    return UNKNOWN if target not in direct else YES if direct[target]==route else NO

def quality_check(t,policy):
    if policy=="any":return YES
    qs=[t[k] for k in ("quality_particle_raw","quality_design_raw","quality_risk_raw")]
    if "Fail" in qs:return NO
    if all(v=="Pass" for v in qs):return YES
    return UNKNOWN

def pair_state(p,t,r):
    decisions=[equal("Particle Only",known(t["experiment_type"])),equal(p["polymer"],t["polymer_code"]),quality_check(t,r.quality)]
    if r.level>=2:decisions.append(size_check(p,t,r.factor))
    if r.level>=3:decisions.append(equal(p["shape"],t["shape_code"]))
    if r.level>=4:decisions.append(route_check(p,t,r.route_policy))
    # Known contradiction takes precedence over unknown for this pair.
    return NO if NO in decisions else UNKNOWN if UNKNOWN in decisions else YES

def assess(p,rows,r):
    candidate,possible=set(),set();counts=Counter()
    for t in rows:
        state=pair_state(p,t,r)
        counts[state]+=1
        if state==YES:candidate.add(t["doi"])
        elif state==UNKNOWN:possible.add(t["doi"])
    potential=candidate|possible
    if not required_profile_known(p,r):status=INDET;why="missing required exposure attribute"
    elif len(candidate)>=r.min_dois:status=MATCHED;why="minimum candidate DOI count satisfied"
    elif len(potential)>=r.min_dois:status=INDET;why="unresolved evidence fields or partial size support"
    else:status=UNMATCHED;why="candidate and possible DOI count below threshold in this snapshot"
    return {"profile_id":p["profile_id"],"status":status,"reason":why,
            "candidate_rows":counts[YES],"candidate_dois":len(candidate),
            "indeterminate_rows":counts[UNKNOWN],"possible_dois_including_candidates":len(potential)}

def coverage(profiles, assessments, basis):
    """No imputation, no missing-weight drop, no mixing number and mass."""
    if basis not in {"number","mass","profiles"}:raise ValueError("unknown basis")
    if len(profiles)!=len(assessments) or any(p["profile_id"]!=a["profile_id"] for p,a in zip(profiles,assessments)):
        raise ValueError("Profile/assessment IDs differ")
    key=WEIGHTS.get(basis)
    if key is not None and any(p[key] is None for p in profiles):
        return {"available":False,"basis":basis,"reason":"missing weight; complete denominator unavailable"}
    totals={s:0.0 for s in (MATCHED,UNMATCHED,INDET)}
    for p,a in zip(profiles,assessments):
        w=1.0 if key is None else p[key]
        if not math.isfinite(w) or w<0:raise ValueError("weight invalid")
        totals[a["status"]]+=w
    m,u,i=(totals[s] for s in (MATCHED,UNMATCHED,INDET))
    total=m+u+i;ev=m+u
    return {"available":total>0,"basis":basis,"weights":totals,"total":total,"evaluable":ev,
            "conditional":m/ev if ev>0 else None,"lower":m/total if total>0 else None,
            "upper":(m+i)/total if total>0 else None,"indeterminate_share":i/total if total>0 else None}

def analyze(profiles,rows,r):
    if not rows:raise ValueError("Empty toxicity DB: no meaningful assessment")
    assessment=[assess(p,rows,r) for p in profiles]
    return {"rules":asdict(r),"assessments":assessment,
            "coverage":{b:coverage(profiles,assessment,b) for b in ("number","mass","profiles")}}

def demo_matrix(profiles,rows,meta):
    # Coarse aggregate counts per synthetic profile; no record IDs, DOI lists or raw rows.
    scenarios={}
    for level in range(1,5):
      for factor in (1.0,1.5,2.0,3.0):
       for route in ("direct","proxy"):
        for quality in ("any","all_pass"):
         for min_dois in (1,2):
          r=Rules(level,factor,route,quality,min_dois)
          key=f"{level}|{factor:g}|{route}|{quality}|{min_dois}"
          result=analyze(profiles,rows,r)
          scenarios[key]={
              "assessment":[[a["status"],a["candidate_rows"],a["candidate_dois"],a["indeterminate_rows"],a["possible_dois_including_candidates"]] for a in result["assessments"]],
              "reference":[[result["coverage"][b].get(k) for k in ("conditional","lower","upper","indeterminate_share")] for b in ("number","mass","profiles")]
          }
    return {"version":VERSION,"synthetic_occurrence":True,
            "warning":"Fictional joint profiles and exposure weights screened against actual pinned ToMEx aggregate candidate counts. Not observed exposure coverage, toxicological equivalence, health risk or independent quality validation.",
            "snapshot":{"id":meta["snapshot_id"],"sha256":meta["sha256"],"source_url":meta["source_url"],"row_count":len(rows),"distinct_dois":len({r["doi"] for r in rows})},
            "profiles":profiles,"scenarios":scenarios,"default":"4|2|proxy|all_pass|1",
            "assessment_columns":["status","candidate_rows","candidate_dois","indeterminate_rows","possible_dois_including_candidates"],
            "reference_bases":["number","mass","profiles"],"reference_columns":["conditional","lower","upper","indeterminate_share"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True);p.add_argument("--profiles",type=Path,required=True)
    p.add_argument("--mode",choices=("synthetic","real"),required=True)
    p.add_argument("--confirm-joint-nonoverlap",action="store_true",help="Confirm real profiles are disjoint, jointly observed or supported and population/units verified")
    p.add_argument("--level",type=int,default=4);p.add_argument("--factor",type=float,default=2)
    p.add_argument("--route",choices=("direct","proxy"),default="proxy");p.add_argument("--quality",choices=("any","all_pass"),default="all_pass")
    p.add_argument("--min-dois",type=int,default=1);p.add_argument("--demo-matrix",action="store_true")
    p.add_argument("--out",required=True,type=Path,help="Local JSON output; never publish real sensitive inputs or matches without permission")
    a=p.parse_args()
    profiles=load_profiles(a.profiles,a.mode,a.confirm_joint_nonoverlap);rows,meta=read_tox(a.db)
    if a.demo_matrix and a.mode!="synthetic":p.error("--demo-matrix is only permitted for synthetic profiles")
    if a.demo_matrix:result=demo_matrix(profiles,rows,meta)
    else:result={"version":VERSION,"mode":a.mode,"snapshot":meta["snapshot_id"],"profiles":profiles,
                 **analyze(profiles,rows,Rules(a.level,a.factor,a.route,a.quality,a.min_dois))}
    if a.out.exists():raise FileExistsError("Refusing to overwrite existing analysis output")
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=None if a.demo_matrix else 2,separators=(",",":") if a.demo_matrix else None,ensure_ascii=False,allow_nan=False)+"\n")
    print(f"PASS: {len(profiles)} {a.mode} joint profiles, {len(rows)} ToMEx rows; {len(result.get('scenarios',{})) or 1} scenario(s).")
if __name__=="__main__":main()
