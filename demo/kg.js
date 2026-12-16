(() => {
  const d=KG_DATA, el=id=>document.getElementById(id), fmt=n=>n.toLocaleString('en-US');
  const scopes=[['in_vivo_ingestion','In vivo · ingestion'],['in_vitro','In vitro'],['other_or_unknown','Other / unknown']];
  const select=el('kg-polymer'), query=el('kg-query'), colors=['#0c786e','#446e9b','#9b6f39'];
  const title=(p)=>p==='UNMAPPED'?'Unmapped':p;
  for(const p of d.polymers){const o=document.createElement('option');o.value=p.polymer;o.textContent=title(p.polymer)+' · '+fmt(p.rows)+' rows';select.append(o);}
  select.value='PE';
  for(const c of d.checks){const o=document.createElement('option');o.value=c.query;o.textContent=c.query;query.append(o);}
  for(const [id,n] of [['kg-triples',d.triples],['kg-records',d.record_count],['kg-studies',d.study_count],['kg-estimates',d.exposure_estimates]])el(id).textContent=fmt(n);
  const svgNS='http://www.w3.org/2000/svg';
  const svg=(name,attrs={},value)=>{const n=document.createElementNS(svgNS,name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(value!==undefined)n.textContent=value;return n;};
  function draw(){
    const p=d.polymers.find(x=>x.polymer===select.value), g=el('kg-graph');g.replaceChildren();
    const rowgroups=scopes.map(([key,label],i)=>({label,color:colors[i],...(d.groups.find(x=>x.polymer===p.polymer&&x.scope===key)||{rows:0,dois:0})}));
    function node(x,y,w,h,fill,stroke,heading,sub,extra){
      g.append(svg('rect',{x,y,width:w,height:h,rx:12,fill,stroke,'stroke-width':1.4}));
      g.append(svg('text',{x:x+14,y:y+28,fill:'#12384b','font-size':15,'font-weight':750},heading));
      g.append(svg('text',{x:x+14,y:y+50,fill:'#4b6672','font-size':12.5},sub));
      if(extra)g.append(svg('text',{x:x+14,y:y+68,fill:'#4b6672','font-size':12},extra));
    }
    function line(x1,y1,x2,y2,col,width,opacity){
      g.append(svg('path',{d:`M${x1},${y1} C${x1+55},${y1} ${x2-55},${y2} ${x2},${y2}`,stroke:col,'stroke-width':width,opacity,fill:'none','stroke-linecap':'round'}));
    }
    line(204,140,300,140,'#8ba8ad',3,1);
    rowgroups.forEach((r,i)=>line(484,140,602,56+84*i,r.color,r.rows?2+6*Math.sqrt(r.rows/p.rows):1,r.rows?0.8:0.2));
    node(14,100,190,80,'#e8f4ee','#9bc9be','ToMEx 2.0',fmt(d.record_count)+' evidence rows',d.study_count+' distinct DOI');
    node(300,100,184,80,'#ffffff','#8bbcc4',title(p.polymer),fmt(p.rows)+' evidence rows',p.dois+' distinct DOI');
    rowgroups.forEach((r,i)=>node(602,16+84*i,220,80,r.rows?'#fff':'#f3f6f6',r.rows?r.color:'#cad8dc',r.label,fmt(r.rows)+' evidence rows',r.dois+' distinct DOI'));
    g.setAttribute('aria-label',`ToMEx snapshot, ${title(p.polymer)}: ${p.rows} evidence rows; `+rowgroups.map(r=>r.label+' '+r.rows+' rows').join('; '));
    el('kg-selected').textContent=title(p.polymer)+' · '+fmt(p.rows)+' rows · '+p.dois+' distinct DOI';
    const tbody=el('kg-route-rows');tbody.replaceChildren();
    for(const r of rowgroups){const tr=document.createElement('tr');for(const v of [r.label,fmt(r.rows),fmt(r.dois),(100*r.rows/p.rows).toFixed(1)+'%']){const td=document.createElement('td');td.textContent=v;tr.append(td);}tbody.append(tr);}
  }
  function showQuery(){
    const c=d.checks.find(x=>x.query===query.value);
    el('kg-query-code').textContent=d.queries[c.query];
    el('kg-query-result').textContent=fmt(c.result)+' '+c.unit;
    el('kg-query-check').textContent='Exact identifier/value parity · '+c.comparison;
  }
  select.addEventListener('change',draw);query.addEventListener('change',showQuery);
  el('kg-summary-download').addEventListener('click',()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)+'\n'],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='kg_aggregate_summary.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  el('kg-copy-query').addEventListener('click',async()=>{
    const b=el('kg-copy-query');try{await navigator.clipboard.writeText(d.queries[query.value]);b.textContent='Copied';}catch{b.textContent='Select query text to copy';}setTimeout(()=>b.textContent='Copy query',1800);
  });
  el('kgTab').addEventListener('click',()=>setView('kg'));
  draw();showQuery();setView('kg');
})();
