"""Strict, dependency-free evaluator for the supplied SPARQL basic graph patterns.

Not a complete SPARQL engine. Accepts SELECT DISTINCT with one triple pattern
per line, full IRIs, prefixed names, and plain literals. Rejects other syntax.
For production, run the same .rq files with a standards-compliant RDF engine.
"""
import re
from collections import defaultdict
from pathlib import Path

TOKEN = r'<[^<>\s]+>|"(?:[^"\\]|\\.)*"(?:\^\^<[^<>\s]+>)?|\?[A-Za-z_]\w*|[A-Za-z][\w-]*:[\w.-]+'
TRIPLE = re.compile(rf'({TOKEN})\s+({TOKEN})\s+({TOKEN})\s+\.')
NT = re.compile(r'(<[^<>\s]+>)\s+(<[^<>\s]+>)\s+(<[^<>\s]+>|"(?:[^"\\]|\\.)*"(?:\^\^<[^<>\s]+>)?)\s+\.')

class Graph:
    def __init__(self, path):
        self.s, self.po, self.p = defaultdict(list), defaultdict(list), defaultdict(list)
        self.triples=set()
        for i,line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(),1):
            m=NT.fullmatch(line)
            if not m: raise ValueError(f"Unsupported N-Triples line {i}")
            t=m.groups()
            if t in self.triples: raise ValueError(f"Duplicate triple {i}")
            self.triples.add(t)
            s,p,o=t
            self.s[s].append(t); self.po[p,o].append(t); self.p[p].append(t)

    def select(self, query):
        prefixes={}
        lines=[x.strip() for x in query.strip().splitlines() if x.strip()]
        while lines and lines[0].startswith("PREFIX "):
            m=re.fullmatch(r'PREFIX ([\w-]+): <([^>]+)>',lines.pop(0))
            if not m: raise ValueError("Invalid prefix")
            prefixes[m[1]]=m[2]
        m=re.fullmatch(r'SELECT DISTINCT (\?\w+(?:\s+\?\w+)*) WHERE \{',lines.pop(0))
        if not m or not lines or lines.pop()!="}": raise ValueError("Only SELECT DISTINCT basic graph patterns")
        cols=m[1].split()
        def expand(x):
            if x.startswith(("?","<",'"')):return x
            a,b=x.split(":",1)
            return "<"+prefixes[a]+b+">"
        patterns=[]
        for line in lines:
            m=TRIPLE.fullmatch(line)
            if not m:raise ValueError(f"Unsupported pattern: {line}")
            patterns.append(tuple(map(expand,m.groups())))
        rows=[{}]
        for pat in patterns:
            nxt=[]
            for row in rows:
                s,p,o=[row.get(x,x) for x in pat]
                if not s.startswith("?"):candidates=self.s.get(s,())
                elif not p.startswith("?") and not o.startswith("?"):candidates=self.po.get((p,o),())
                elif not p.startswith("?"):candidates=self.p.get(p,())
                else:candidates=self.triples
                for t in candidates:
                    b=row.copy()
                    for term,value in zip(pat,t):
                        if term.startswith("?"):
                            if term in b and b[term]!=value:break
                            b[term]=value
                        elif term!=value:break
                    else:nxt.append(b)
            rows=nxt
        return sorted({tuple(r[c] for c in cols) for r in rows})
