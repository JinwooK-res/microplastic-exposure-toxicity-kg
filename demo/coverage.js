// EWTEC aggregate fixture view: weighted calculation is independent of the DOM.
const EWTEC_STATES=["matched","unmatched","indeterminate"];
function ewtecCalc(assessments, weights){
  if(assessments.length!==weights.length||weights.some(w=>typeof w!=="number"||!Number.isFinite(w)||w<0))return {available:false,reason:"Invalid or missing weight — denominator unavailable"};
  const sums={matched:0,unmatched:0,indeterminate:0};
  for(let j=0;j<assessments.length;j++){
    const status=assessments[j][0];
    if(!EWTEC_STATES.includes(status))throw new Error("Invalid profile state");
    sums[status]+=weights[j];
  }
  const m=sums.matched,u=sums.unmatched,i=sums.indeterminate,total=m+u+i,ev=m+u;
  if(!Number.isFinite(total))return {available:false,reason:"Weight sum exceeds supported range"};
  return {available:total>0,weights:sums,total,evaluable:ev,conditional:ev>0?m/ev:null,lower:total>0?m/total:null,upper:total>0?(m+i)/total:null,indeterminate_share:total>0?i/total:null};
}
if(typeof document!=="undefined"){
  const EW=$, data=EWTEC_DATA, profiles=data.profiles;
  const defaultWeights=()=>({number:profiles.map(p=>p.weight_particles_week),mass:profiles.map(p=>p.weight_ug_week)});
  let weights=defaultWeights();
  const labels={matched:"Matched",unmatched:"Unmatched",indeterminate:"Indeterminate"};
  const units={number:"particles/week",mass:"µg/week",profiles:"profiles"};
  const basis=()=>EW("covBasis").value;
  const getKey=()=>["covLevel","covFactor","covRoute","covQuality","covDoi"].map(id=>EW(id).value).join("|");
  const selection=()=>data.scenarios[getKey()];
  const weightArray=()=>basis()==="profiles"?profiles.map(()=>1):weights[basis()];
  const percent=v=>v==null?"—":(100*v).toFixed(1)+"%";
  const num=v=>v==null?"—":new Intl.NumberFormat("en-US",{maximumFractionDigits:8}).format(v);
  const colors={matched:"yes",unmatched:"cov-status-unmatched",indeterminate:"unknown"};
  function sizeLabel(p){return p.size_low_um==null?"Unknown":p.size_low_um===p.size_high_um?String(p.size_low_um):p.size_low_um+"–"+p.size_high_um;}
  function buildRows(){
    EW("covWeightHeading").textContent="Weight ("+units[basis()]+")";
    const arr=weightArray();
    EW("covRows").innerHTML=profiles.map((p,i)=>'<tr><td><strong>'+esc(p.profile_id)+'</strong><br>'+esc(p.food_category)+'</td><td>'+esc(p.polymer||"Unknown")+'</td><td>'+esc(sizeLabel(p))+'</td><td>'+esc(p.shape||"Unknown")+'</td><td>'+esc(p.target_route||"Unknown")+'</td><td>'+(basis()==="profiles"?"1":'<input class="cov-weight" aria-label="'+esc(p.profile_id+" hypothetical "+units[basis()])+'" data-i="'+i+'" type="number" min="0" step="any" required value="'+(arr[i]==null?"":esc(String(arr[i])))+'">')+'</td><td id="covState'+i+'"></td><td id="covCand'+i+'"></td><td id="covPossible'+i+'"></td></tr>').join("");
    EW("covRows").querySelectorAll("input").forEach(el=>el.addEventListener("input",()=>{weights[basis()][Number(el.dataset.i)]=el.value.trim()===""||!el.validity.valid?null:Number(el.value);renderCoverage();}));
  }
  function renderCoverage(){
    const selected=selection();if(!selected)throw new Error("Unsupported scenario selection");
    const a=selected.assessment, result=ewtecCalc(a,weightArray()),unit=units[basis()];
    EW("covFactor").disabled=Number(EW("covLevel").value)<2;
    EW("covRoute").disabled=Number(EW("covLevel").value)<4;
    EW("covMetrics").innerHTML=card("Evaluable coverage",percent(result.conditional),"Matched / evaluable exposure")+card("Full-scenario bounds",result.lower==null?"—":percent(result.lower)+" – "+percent(result.upper),"Missingness identification bounds")+card("Indeterminate share",percent(result.indeterminate_share),"Unresolved weight / all weight")+card("Total scenario weight",result.total==null?"—":num(result.total),unit+" · hypothetical");
    if(result.available){
      EW("covCaption").textContent="Scenario total: "+num(result.total)+" "+unit+"; evaluable: "+num(result.evaluable)+" "+unit+".";
      EW("covStack").innerHTML=EWTEC_STATES.map(s=>'<div class="cov-seg cov-'+s+'" style="width:'+(100*result.weights[s]/result.total)+'%" title="'+labels[s]+': '+percent(result.weights[s]/result.total)+'"></div>').join("");
      EW("covLegend").innerHTML=EWTEC_STATES.map(s=>'<span><i class="cov-'+s+'"></i><b>'+labels[s]+'</b> '+num(result.weights[s])+' '+unit+' ('+percent(result.weights[s]/result.total)+')</span>').join("");
    }else{
      EW("covCaption").textContent=result.reason||"Total is zero. Coverage is undefined.";
      EW("covStack").innerHTML="";EW("covLegend").textContent="No evaluable weighted partition.";
    }
    for(let i=0;i<a.length;i++){
      const [status,rows,dois,unknown,possible]=a[i];
      EW("covState"+i).innerHTML='<span class="chip '+colors[status]+'">'+labels[status]+'</span>';
      EW("covCand"+i).textContent=num(rows)+" / "+dois;
      EW("covPossible"+i).textContent=String(possible);
    }
  }
  for(const id of ["covLevel","covFactor","covRoute","covQuality","covDoi"])EW(id).addEventListener("change",renderCoverage);
  EW("covBasis").addEventListener("change",()=>{buildRows();renderCoverage()});
  EW("covReset").addEventListener("click",()=>{const defaults=data.default.split("|");["covLevel","covFactor","covRoute","covQuality","covDoi"].forEach((id,i)=>EW(id).value=defaults[i]);EW("covBasis").value="number";weights=defaultWeights();buildRows();renderCoverage()});
  EW("covTemplate").addEventListener("click",()=>download("joint_profile_template.csv","profile_id,scenario_id,grain,food_category,polymer,size_low_um,size_high_um,shape,target_route,weight_particles_week,weight_ug_week,source_doi,source_locator,qa_status\n","text/csv"));
  EW("covExport").addEventListener("click",()=>{const s=selection(),b=basis(),w=weightArray();download("ewtec_illustrative_analysis.json",JSON.stringify({version:data.version,warning:data.warning,synthetic_occurrence:true,snapshot:data.snapshot,ruleset:getKey(),weight_basis:b,profiles:profiles.map((p,i)=>({...p,weight_particles_week:weights.number[i],weight_ug_week:weights.mass[i]})),assessment_columns:data.assessment_columns,assessment:s.assessment,coverage:ewtecCalc(s.assessment,w)},null,2),"application/json")});
  EW("coverageTab").addEventListener("click",()=>setView("coverage"));
  buildRows();renderCoverage();setView("coverage");
}
