"""Reproducible import of one verified ToMEx 2.0 app data snapshot.

Only standard-library Python is required. The narrow XDR parser accepts the fixed,
hash-verified search RDS, not arbitrary R objects. No R code is evaluated.
Do not publish the source RDS, raw records or local SQLite file without confirming
the database's reuse terms. This tool is for local research.
"""
from __future__ import annotations
import argparse, base64, collections, gzip, hashlib, json, math, sqlite3, struct
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen

BLOB_SHA="9a368e96e5575d4657a3b771b5bacb2b5540744c"
SOURCE_URL="https://github.com/SCCWRP/ToMEx_HumanHealth/blob/main/human_search_tomex2.RDS"
BLOB_URL=f"https://api.github.com/repos/SCCWRP/ToMEx_HumanHealth/git/blobs/{BLOB_SHA}"
PAPER_DOI="10.1186/s43591-025-00145-6"
SNAPSHOT_ID="tomex2-search-"+BLOB_SHA[:12]
EXPECTED=(7499,111)
POLYMER={"Polystyrene":"PS","Polypropylene":"PP","Polyethylene":"PE","Polyvinylchloride":"PVC","Polymethylmethacrylate":"PMMA","Polyamide":"PA","Polyurathane":"PU","Tire Rubber":"TR","Polyethylene Terephthalate":"PET"}
SHAPE={"Sphere":"sphere","Fragment":"fragment","Fiber":"fiber","Fibre":"fiber"}
INGESTION={"Food","Drinking Water","Gavage"}
QUALITY_FIELDS=("Particle Red Criteria Pass","Design Red Criteria Pass","Risk Red Criteria Pass")
MATCH_POLYMERS={"PE","PP","PET"}

@dataclass
class Sexp:
    kind:int
    value:object=None
    attrs:object=None
    tag:object=None

class XdrReader:
    def __init__(self,data:bytes):
        self.data=data; self.pos=0; self.refs=[]
        if self.take(2)!=b"X\n":raise ValueError("Expected XDR R serialization")
        version=self.integer();self.integer();self.integer()
        if version!=3:raise ValueError("Expected R serialization version 3")
        if self.take(self.integer())!=b"UTF-8":raise ValueError("Expected UTF-8")
    def take(self,n):
        if n<0 or self.pos+n>len(self.data):raise ValueError("Malformed source")
        d=self.data[self.pos:self.pos+n];self.pos+=n;return d
    def integer(self):return struct.unpack(">i",self.take(4))[0]
    def read(self):
        flags=self.integer();kind=flags&255;has_attrs=bool(flags&512);has_tag=bool(flags&1024)
        if kind==255:
            idx=(flags>>8) or self.integer()
            if not 1<=idx<=len(self.refs):raise ValueError("Invalid object reference")
            return self.refs[idx-1]
        if kind in (0,254):return Sexp(kind)
        if kind==1:
            node=Sexp(kind,self.read());self.refs.append(node);return node
        if kind==2:
            attrs=self.read() if has_attrs else None; tag=self.read() if has_tag else None
            return Sexp(kind,(self.read(),self.read()),attrs,tag)
        if kind==9:
            n=self.integer();return Sexp(kind,None if n==-1 else self.take(n).decode("utf-8"))
        if kind not in (10,13,14,16,19):raise ValueError(f"Unsupported fixed-snapshot R type {kind}")
        n=self.integer()
        if not 0<=n<=100000:raise ValueError("Unexpected vector size")
        if kind in (10,13):value=struct.unpack(">"+str(n)+"i",self.take(n*4))
        elif kind==14:value=struct.unpack(">"+str(n)+"d",self.take(n*8))
        else:value=[self.read() for _ in range(n)]
        attrs=self.read() if has_attrs else None
        return Sexp(kind,value,attrs)

def attributes(node):
    result={}
    while node and node.kind==2:
        car,cdr=node.value
        if node.tag is None or node.tag.kind!=1:raise ValueError("Expected named attribute")
        result[node.tag.value.value]=car;node=cdr
    return result

def col_values(node):
    a=attributes(node.attrs)
    if node.kind==16:return [v.value for v in node.value]
    if node.kind==13 and "levels" in a:
        levels=col_values(a["levels"])
        return [levels[i-1] if 1<=i<=len(levels) else None for i in node.value]
    if node.kind in (10,13):return [None if x==-2147483648 else x for x in node.value]
    if node.kind==14:return [x if math.isfinite(x) else None for x in node.value]
    raise ValueError("Unsupported column")

def git_blob_sha(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def download():
    req=Request(BLOB_URL,headers={"Accept":"application/vnd.github+json","User-Agent":"microplastic-evidence-research"})
    with urlopen(req,timeout=60) as r: payload=json.load(r)
    if payload["sha"]!=BLOB_SHA or payload["encoding"]!="base64":raise ValueError("Unexpected GitHub blob response")
    return base64.b64decode(payload["content"],validate=False)

def decode(raw):
    if git_blob_sha(raw)!=BLOB_SHA:raise ValueError("Source blob hash mismatch; review any new release before changing this pin.")
    reader=XdrReader(gzip.decompress(raw))
    root=reader.read()
    if root.kind!=19 or reader.pos!=len(reader.data):raise ValueError("Unexpected R object structure or unread bytes")
    names=col_values(attributes(root.attrs)["names"])
    columns=[col_values(node) for node in root.value]
    if len(names)!=EXPECTED[1] or len(set(names))!=len(names) or any(len(c)!=EXPECTED[0] for c in columns):raise ValueError("Shape mismatch")
    return [dict(zip(names,row)) for row in zip(*columns)],names

def clean_str(v):
    if v is None:return None
    s=str(v).strip()
    return None if not s or s.lower() in {"na","n/a","not reported","unknown","not applicable"} else s

def route_scope(record):
    raw=record["Exposure Route"]
    if record["In Vitro or In Vivo?"]=="In Vitro":return "in_vitro"
    if record["In Vitro or In Vivo?"]=="In Vivo" and raw in INGESTION:return "in_vivo_ingestion"
    return "other_or_unknown"

def normalize(row,i):
    length=row["Particle Length (μm)"]
    if not isinstance(length,(int,float)) or not math.isfinite(length) or length<=0:length=None
    doi=clean_str(row["DOI"])
    if not doi:raise ValueError(f"Missing DOI at source row {i}")
    return dict(record_id=f"{SNAPSHOT_ID}:{i:05}",source_row=i,doi=doi.lower(),
      evidence_source=clean_str(row["Source"]),polymer_raw=clean_str(row["Polymer"]),polymer_code=POLYMER.get(row["Polymer"]),
      shape_raw=clean_str(row["Shape"]),shape_code=SHAPE.get(row["Shape"]),
      particle_length_um=length,length_basis="ToMEx app representative length; measurement/range basis not independently verified",
      model_raw=row["In Vitro or In Vivo?"],species_raw=row["Species"],experiment_type=row["Experiment Type"],
      route_raw=clean_str(row["Exposure Route"]),route_scope=route_scope(row),endpoint_raw=clean_str(row["Endpoint"]),
      endpoint_broad=clean_str(row["Broad Endpoint Category"]),effect_raw=clean_str(row["Effect"]),
      quality_particle_raw=row[QUALITY_FIELDS[0]],quality_design_raw=row[QUALITY_FIELDS[1]],quality_risk_raw=row[QUALITY_FIELDS[2]])

def distinct(records):return len({r["doi"] for r in records})
def counts(records,key):
    groups=collections.defaultdict(list)
    for r in records:groups[r[key] or "Not reported / unmapped"].append(r)
    return sorted([dict(label=k,records=len(rs),doi=distinct(rs)) for k,rs in groups.items()],key=lambda x:(-x["records"],x["label"]))
def all_pass(r):
    return all(r[k]=="Pass" for k in ("quality_particle_raw","quality_design_raw","quality_risk_raw"))

def screening(records):
    stages=[("all","All database records",lambda r:True),
      ("particle_only","Particle only",lambda r:r["experiment_type"]=="Particle Only"),
      ("polymers","PE / PP / PET",lambda r:r["polymer_code"] in MATCH_POLYMERS),
      ("size","Representative length 20–1000 µm",lambda r:r["particle_length_um"] is not None and 20<=r["particle_length_um"]<=1000),
      ("ingestion","In vivo ingestion (food/water/gavage)",lambda r:r["route_scope"]=="in_vivo_ingestion"),
      ("quality","All three ToMEx red flags = Pass",all_pass)]
    current=records;results=[]
    for key,title,fn in stages:
        current=[r for r in current if fn(r)]
        results.append(dict(key=key,label=title,records=len(current),doi=distinct(current),
           polymers=[dict(label=p,records=sum(r["polymer_code"]==p for r in current),doi=distinct([r for r in current if r["polymer_code"]==p])) for p in ["PE","PP","PET"]]))
    return results

def summary(raw,rows,names,records):
    unique_raw={json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(",",":")) for row in rows}
    return {
      "snapshot":{"id":SNAPSHOT_ID,"blob_sha":BLOB_SHA,"sha256":hashlib.sha256(raw).hexdigest(),"source_url":SOURCE_URL,"paper_doi":PAPER_DOI,"row_count":len(rows),"field_count":len(names),"distinct_doi":distinct(records)},
      "grain":"One ToMEx app evidence row; not an independent experiment or study",
      "screening_scope":"Provisional candidate search only; no food-particle matching; no risk or effect inference",
      "quality_note":"Three source red criteria Pass flags are combined only as a screening proxy; not independent study validation or suitability for a regulatory threshold",
      "rows_identical_to_another":len(rows)-len(unique_raw),
      "duplicates_policy":"Retain; a full-row duplicate need not establish duplicate scientific observation",
      "missing":{"polymer_code":sum(r["polymer_code"] is None for r in records),"shape_code":sum(r["shape_code"] is None for r in records),"length_um":sum(r["particle_length_um"] is None for r in records)},
      "by_polymer":counts(records,"polymer_code"),"by_shape":counts(records,"shape_code"),"by_model":counts(records,"model_raw"),"by_route":counts(records,"route_raw"),
      "by_endpoint":counts(records,"endpoint_broad"),"by_quality_particle":counts(records,"quality_particle_raw"),"by_quality_design":counts(records,"quality_design_raw"),"by_quality_risk":counts(records,"quality_risk_raw"),
      "stages":screening(records)
    }

def write_sqlite(path,raw,rows,names,records):
    if path.exists():raise FileExistsError("Refusing to overwrite existing research database: "+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(path) as db:
        db.executescript(Path(__file__).with_name("schema.sql").read_text())
        db.execute("INSERT INTO source_snapshot VALUES (?,?,?,?,?,?,?,?)",(SNAPSHOT_ID,SOURCE_URL,PAPER_DOI,BLOB_SHA,hashlib.sha256(raw).hexdigest(),"ToMEx app evidence row",len(rows),len(names)))
        db.executemany("INSERT INTO study(doi) VALUES (?)",[(d,) for d in sorted({r["doi"] for r in records})])
        payload=[dict(**r,snapshot_id=SNAPSHOT_ID,raw_record_json=json.dumps(row,ensure_ascii=False,allow_nan=False)) for r,row in zip(records,rows)]
        cols=list(payload[0]);sql=f"INSERT INTO toxicity_record ({','.join(cols)}) VALUES ({','.join(':'+c for c in cols)})"
        db.executemany(sql,payload)
        assert db.execute("SELECT COUNT(*) FROM toxicity_record").fetchone()[0]==EXPECTED[0]
        assert db.execute("SELECT COUNT(*) FROM study").fetchone()[0]==78
        assert db.execute("SELECT COUNT(*) FROM occurrence_observation").fetchone()[0]==0
        assert db.execute("PRAGMA foreign_key_check").fetchall()==[]

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--input",type=Path,help="Hash-pinned human_search_tomex2.RDS")
    g.add_argument("--download",action="store_true",help="Acquire exact pinned blob from public upstream GitHub")
    p.add_argument("--db",type=Path,help="Optional local SQLite output (no overwrite)")
    p.add_argument("--summary",type=Path,required=True,help="Aggregate-only JSON")
    a=p.parse_args()
    raw=download() if a.download else a.input.read_bytes()
    rows,names=decode(raw);records=[normalize(row,i) for i,row in enumerate(rows,1)]
    report=summary(raw,rows,names,records)
    observed=[(s["records"],s["doi"]) for s in report["stages"]]
    assert observed==[(7499,78),(7281,77),(1301,11),(904,8),(641,4),(98,1)],observed
    if a.db:write_sqlite(a.db,raw,rows,names,records)
    a.summary.parent.mkdir(parents=True,exist_ok=True);a.summary.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(f"PASS: {len(rows)} rows, {len(names)} fields, {distinct(records)} DOIs; SHA verified; stage counts {observed}")
if __name__=="__main__":main()
