"""Generate a private, standalone, network-free review of Edu-ECG grades."""
import base64
import hashlib
import json
from pathlib import Path


def render(report, path):
    raw = json.dumps(report, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    raw = raw.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    digest = base64.b64encode(hashlib.sha256(_JS.encode()).digest()).decode()
    doc = _HTML.replace("%%SHA%%", digest).replace("%%JS%%", _JS).replace("%%DATA%%", raw)
    Path(path).write_bytes(doc.encode("utf-8"))


_HTML = r"""<!DOCTYPE html>
<html lang="fr"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-%%SHA%%'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; connect-src 'none'">
<meta name="referrer" content="no-referrer">
<title>Edu-ECG · Relecture des copies</title>
<style>
:root{--ink:#112f40;--teal:#00675e;--light:#e2f2ef;--rust:#9c4527;--peach:#fceddf;--line:#d5e0df;--soft:#f4f7f6;--grey:#526a76;--base:#edf2f2;--blue:#26536e}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:var(--base);font:14px/1.45 'Segoe UI',Arial,sans-serif;font-variant-numeric:tabular-nums}
button,select,input{font:inherit;color:inherit;background:white;border:1px solid #c8d6d7;border-radius:7px;min-width:0;padding:7px 10px}
button,select,summary{cursor:pointer}
button{font-weight:600;white-space:nowrap}
button:disabled{opacity:.42;cursor:default}
button:hover:enabled,select:hover{border-color:var(--teal);background:#f3fbf9}
:focus-visible{outline:3px solid #d99028;outline-offset:1px}
svg{display:block}
h1,h2,h3,p{margin:0}
[hidden]{display:none!important}
small,.muted{color:var(--grey)}
small{font-size:12px}
#frame{height:100dvh;max-width:1850px;margin:auto;display:flex;flex-direction:column;padding:0 clamp(14px,2.4vw,48px) 18px}
header{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:13px 0}
.logo{display:flex;align-items:center;font-size:17px;font-weight:780;letter-spacing:-.4px;color:var(--teal);gap:9px}
.logo svg{color:white;background:var(--teal);border-radius:8px;padding:4px}
h1{font-size:19px;letter-spacing:-.4px;padding-left:17px;border-left:1px solid #b2c3c4;margin-left:8px;line-height:1.3;color:var(--ink)}
.right{display:flex;align-items:center;gap:10px}
.conf{font-weight:600;color:var(--grey);display:flex;align-items:center;gap:5px;font-size:12px}
#help{font-size:12px}
dialog{border:none;border-radius:14px;max-width:min(660px,92vw);padding:24px;color:var(--ink);box-shadow:0 12px 70px #112f4060}
dialog::backdrop{background:#122c397a}
dialog p{margin:12px 0}
h2{font-size:18px;letter-spacing:-.25px}
.bar{display:flex;justify-content:space-between;align-items:center;gap:10px}
.box{background:white;border:1px solid var(--line);border-radius:12px;box-shadow:0 2px 3px #162d3605;min-width:0}
#summary{padding:12px 17px;margin-bottom:12px}
#modeTop{display:flex;align-items:center;gap:15px}
#modeTop p{font-size:13px;color:var(--grey);line-height:1.45}
.tabs{display:flex;gap:3px;padding:3px;background:var(--base);border-radius:9px;min-width:fit-content}
.tabs button{background:transparent;font-size:13px;border:0;padding:7px 13px;color:var(--grey)}
.tabs button[aria-pressed=true]{color:white;background:var(--ink)}
#numbers{display:grid;grid-template-columns:repeat(5,1fr);margin-top:12px;border-top:1px solid var(--line);padding-top:10px}
.stat{border-right:1px solid var(--line);padding:0 15px;display:flex;gap:7px;align-items:baseline;line-height:1.25}
.stat:first-child{padding-left:0}
.stat:last-child{padding-right:0;border:none}
.stat b{font-size:22px;letter-spacing:-.4px;font-weight:670;white-space:nowrap}
.stat span{font-size:12px;line-height:1.2;color:var(--grey)}
.up{color:var(--teal)}
.down{color:var(--rust)}
#workspace{display:grid;grid-template-columns:minmax(410px,41%) minmax(0,1fr);gap:12px;min-height:0;flex:1}
#list,#viewer{display:flex;flex-direction:column;min-height:0;overflow:hidden}
#filters{padding:14px;display:grid;gap:9px}
#filters h2{font-size:16px}
.link{background:transparent;border:none;color:var(--teal);padding:3px;font-size:12px;text-decoration:underline;text-underline-offset:3px}
#filters input,#filters select{font-size:13px;height:36px;width:100%;padding:0 7px;text-overflow:ellipsis}
.pair{display:grid;gap:8px;grid-template-columns:1fr 1fr}
#more.modes{grid-template-columns:1.1fr 1.03fr .92fr}#scroll,#detail{min-height:0;overflow:auto;scrollbar-color:#b9c9c7 transparent;scrollbar-width:thin}
#scroll{flex:1}
table{width:100%;border-spacing:0;border-collapse:separate;font-size:13px;table-layout:fixed}
th,td{text-align:right;border-bottom:1px solid #e3ebea;padding:9px 5px}
th:first-child,td:first-child{padding-left:13px;text-align:left;width:26%}
th:nth-child(2),td:nth-child(2){width:17%;text-align:left}
th:nth-child(3),td:nth-child(3),th:nth-child(4),td:nth-child(4){width:16%}
th:last-child,td:last-child{padding-right:14px}
th{background:var(--soft);border-top:1px solid var(--line);font-size:12px;color:var(--grey);font-weight:600;position:sticky;top:0;z-index:2}
tbody tr{cursor:pointer}
tbody tr:hover{background:#f3f8f7}
tbody tr.active{background:#e2f2ef}
tbody tr.active td:first-child{box-shadow:inset 4px 0 var(--teal)}
td button{font-weight:650;font-size:13px;display:block;line-height:1.55;border:0;color:var(--blue);background:transparent;padding:0;max-width:100%;text-overflow:ellipsis;overflow:hidden}
td b,.delta{display:inline-block;font-size:13px;padding:3px 7px;border-radius:6px;min-width:48px;text-align:center;background:var(--soft);border:1px solid #dce5e4}
b.up,.delta.up{background:var(--light);border-color:#c1e3dc}
b.down,.delta.down{background:var(--peach);border-color:#f6d5bd}
#listfooter{padding:10px 15px;border-top:1px solid var(--line);font-size:12px;color:var(--grey)}
#nav{padding:12px 18px;border-bottom:1px solid var(--line);gap:6px}
#nav strong{font-size:15px;overflow-wrap:anywhere}
#nav .right{gap:6px}
#nav button{padding:4px 9px;font-size:13px}
#nav #back{display:none}
#detail{padding:18px clamp(15px,1.8vw,32px) 32px;overflow-wrap:anywhere}
#detail h2{font:600 clamp(21px,1.85vw,30px)/1.22 Georgia,serif;letter-spacing:-.35px}
#detail h3,dialog h3{margin:18px 0 7px;font-size:14px;font-weight:720}
.meta{color:var(--grey);font-size:12px;margin-top:5px}
#score{display:flex;align-items:center;gap:15px;padding:14px 0}
#score>div{display:grid;gap:2px}
#score .grade{display:flex;gap:4px;align-items:baseline}
#score strong{font-size:29px;font-weight:680;line-height:1.1}
#score .v2{color:var(--teal)}
#score .arrow{color:#7b949e;font-size:23px;margin-top:13px}
#score .delta{margin-left:auto;font-size:16px;font-weight:650;padding:7px 12px}
.reason{padding:12px 15px;background:#eef5f8;border-radius:0 8px 8px 0;border-left:3px solid #547d95;line-height:1.5}
.reason p+p{margin-top:5px}
.answer{border:1px solid var(--line);padding:12px 16px;white-space:pre-wrap;background:#f9fbfa;border-radius:8px;font-size:15px;line-height:1.6}
mark{color:inherit;border-bottom:2px solid #5eb3a4;background:#ddf2eb}
mark.negative{border-color:#d99464;background:#ffefdb}
.chips{display:flex;gap:6px;flex-wrap:wrap}
.chip{display:inline-block;padding:4px 8px;border-radius:6px;border:1px solid #c9ded8;background:#f2f8f6;color:#19574b;font-size:12px;font-weight:560}
.chip.negative{color:#7c4224;background:#fdf4eb;border-color:#ecd8c4}
.note{padding:10px 12px;border-radius:6px;color:#664719;background:#fff6e3;font-size:13px;margin-top:10px}
.endnote{font-size:12px;color:var(--grey);border-top:1px solid var(--line);padding-top:12px;margin-top:18px}
.empty{padding:30px;text-align:center;color:var(--grey)}
@media(max-height:760px) and (min-width:881px){
 header{padding:8px 0}#summary{padding:8px 13px;margin-bottom:8px}
 #numbers{margin-top:8px;padding-top:7px}.stat b{font-size:18px}
 #filters{padding:9px 12px;gap:6px}#filters input,#filters select{height:33px;padding:0 7px}
 #nav{padding:8px 12px}#detail{padding-top:12px}#score{padding:9px 0}
}
@media(max-width:1100px){
 .stat{padding:0 9px;gap:3px;flex-direction:column}
 #modeTop p{font-size:12px}.tabs button{padding:7px 10px}
}
@media(max-width:880px){
 h1{font-size:16px;padding-left:10px;margin-left:0}.logo{font-size:15px;gap:6px}.conf{display:none}
 #frame{padding:0 10px 10px}#workspace{grid-template-columns:1fr}
 #modeTop{display:grid;gap:7px;grid-template-columns:minmax(0,1fr)}.tabs{display:grid;min-width:0;grid-template-columns:repeat(2,1fr)}#numbers{gap:6px}.stat{padding:0 4px}
 .stat b{font-size:18px}.stat span{font-size:11px}
 #summary{padding:10px}#nav #back{display:block}
 #viewer,body.reading #list,body.reading #summary{display:none}
 body.reading #viewer{display:flex}
 #nav{padding:10px;flex-wrap:wrap}#nav .right{margin-left:auto}
 #frame{height:100dvh;min-height:530px}
 body.reading #frame{min-height:330px}
 .tabs button{flex:1;font-size:12px;padding:7px}
}
@media(max-width:480px){
 .logo svg{display:none}header{padding:9px 0}#numbers{grid-template-columns:repeat(4,1fr)}
 .stat:last-child{display:none}.stat:nth-child(4){border:none}
 .stat b{font-size:17px}#filters{gap:6px;padding:10px}
 #score{gap:9px}#score .delta{font-size:14px;padding:6px}
 .tabs{min-width:0}.tabs button{white-space:normal}
 #nav strong{font-size:14px}#nav{gap:4px}
}
@media print{
 body,html,#frame,#workspace,#viewer,#detail{display:block!important;overflow:visible!important;height:auto!important;background:white;max-height:none;padding:0}
 #summary,#list,button,#nav .right,dialog,.logo svg{display:none!important}
 .box{border:0;box-shadow:none}.conf{display:block}#nav{padding:10px 0;margin-bottom:10px}
 #score,.reason,.note,.chips{break-inside:avoid}
 #detail h3{break-after:avoid}
}

.decomp{border:1px solid var(--line);border-radius:8px;display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0;padding:10px 12px;font-size:13px}
.decomp p{grid-column:1/-1;color:var(--grey);font-size:12px}
.decomp strong{display:block;font-size:14px}
.decomp div+div{border-left:1px solid var(--line);padding-left:12px}
#detail ul{padding-left:19px;margin:9px 0;font-size:13px}
#detail li+li{margin-top:5px}
#detail li::marker{color:var(--teal)}
.stat b{font-variant-numeric:tabular-nums}
#detail .cap{display:inline-block;text-transform:uppercase;letter-spacing:1.2px;font-size:11px;color:var(--teal);font-weight:700;margin-bottom:5px}
#detail .legend{font-size:12px;color:var(--grey);margin-top:6px}
@media(max-width:500px){#more.modes{grid-template-columns:1fr 1fr}#more.modes #order{grid-column:1/-1}.decomp{grid-template-columns:1fr}.decomp div+div{border:0;padding:0}}
</style></head>
<body><main id="frame">
<header><div class="logo"><svg width="35" height="35" viewBox="0 0 32 32" aria-hidden="true"><path d="M1 17h7l3-6 4 15 4-22 3 13h9" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/></svg>Edu-ECG<h1>Relecture des copies</h1></div>
<div class="right"><span class="conf"><svg width="14" height="16" viewBox="0 0 14 16"><rect x="1.5" y="6" width="11" height="8" rx="1" stroke="currentColor" fill="none" stroke-width="1.5"/><path d="M4 6V4a3 3 0 016 0v2" stroke="currentColor" fill="none" stroke-width="1.5"/></svg>Confidentiel · Hors ligne</span><button id="help">Méthode</button></div></header>
<noscript>Active JavaScript dans ton navigateur pour lire les copies hors ligne.</noscript>
<section class="box" id="summary"><div id="modeTop"><div class="tabs" id="tabs" aria-label="Comparaison"></div><p id="subtitle"></p></div><div id="numbers"></div></section>
<div id="workspace">
<section class="box" id="list"><div id="filters">
<div class="bar"><h2 id="count" aria-live="polite">Copies</h2><button class="link" id="clear">Réinitialiser</button></div>
<input type="search" id="query" placeholder="Rechercher un mot, une copie ou un motif…" aria-label="Chercher dans les copies">
<div class="pair"><select id="sign" aria-label="Sens de variation"><option value="changed">Notes modifiées</option><option value="up">Hausses</option><option value="down">Baisses</option><option value="equal">Notes identiques</option><option value="rubric">Effet du barème</option><option value="replay">Écart au rejeu V1</option><option value="review">À revoir</option><option value="missing">Sans paire de notes</option><option value="all">Toutes les copies</option></select><select id="cases" aria-label="Filtre par cas"></select></div>
<div class="pair" id="more"><select id="why" aria-label="Filtre par motif"></select>
<select id="mode" aria-label="Mode de réponse"></select><select id="order" aria-label="Tri des copies"><option value="abs">Écart maximal</option><option value="down">Fortes baisses</option><option value="up">Fortes hausses</option><option value="case">Par ECG</option><option value="id">Par copie</option></select></div></div>
<div id="scroll"><table aria-label="Comparaison des notes"><thead><tr><th>Copie</th><th>ECG</th><th>V1</th><th>V2</th><th>Écart</th></tr></thead><tbody id="lines"></tbody></table><p id="none" class="empty" hidden>Aucune copie ne répond aux filtres.</p></div>
<div id="listfooter"></div></section>
<article class="box" id="viewer"><div class="bar" id="nav"><button id="back">Liste</button><strong id="id"></strong><div class="right"><button id="print">Imprimer</button><small id="pos"></small><button id="prev" aria-label="Copie précédente">←</button><button id="next" aria-label="Copie suivante">→</button></div></div><div id="detail" tabindex="0"></div></article>
</div></main>
<dialog id="method"><div class="bar"><h2>Méthode de comparaison</h2><button id="close">Fermer</button></div><div id="how"></div></dialog>
<script id="data" type="application/json">%%DATA%%</script>
<script>%%JS%%</script></body></html>"""


_JS = r"""
'use strict';
const $=id=>document.getElementById(id);
const {title,sets}=JSON.parse($('data').textContent);
if(title) document.title=title;
const el=(tag,txt,cls)=>{
  const e=document.createElement(tag);
  if(txt!=null)e.textContent=txt;
  if(cls)e.className=cls;
  return e;
};
const small=window.matchMedia?.('(max-width:880px)')||{matches:false};
const norm=s=>String(s??'').toLocaleLowerCase('fr').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
const num=(n,k=0)=>Number.isFinite(n)?n.toLocaleString('fr-FR',{maximumFractionDigits:k}):'—';
const signed=n=>Number.isFinite(n)?(n<0?'−':n>0?'+':'')+num(Math.abs(n),1):'—';
const diff=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)?b-a:null;
const cls=d=>d>0?'up':d<0?'down':'';
const compare=(a,b)=>String(a).localeCompare(String(b),'fr',{numeric:true});
const rowsWith=(rows,f)=>rows.filter(f).length;
const changed=r=>r.delta!==null&&r.delta!==0;
const signs={changed,rubric:r=>changed(r)&&Number.isFinite(r.paired)&&r.paired!==r.v2,replay:r=>changed(r)&&Number.isFinite(r.paired)&&r.paired!==r.v1,up:r=>r.delta>0,down:r=>r.delta<0,equal:r=>r.delta===0,review:r=>r.review,missing:r=>r.delta===null,all:r=>true};
let current=0, shown=[], index=0, active=null;
const opts=(id,label,pairs)=>{
  const field=$(id); field.replaceChildren(new Option(label,''));
  for(const [code,name] of pairs)field.add(new Option(name,String(code)));
};
const distinct=(rows,field)=>Array.from(new Set(rows.map(r=>r[field]).filter(Boolean))).sort(compare);
const records=sets.map(s=>s.rows.map(r=>({...r,delta:diff(r.v1,r.v2),search:norm([r.key,r.label,r.category,r.text,r.reason,r.mastery,...(r.details||[]),...(r.evidence||[]).map(e=>e.label)].join(' '))})));
function stats(){
  const rows=records[current], ok=rows.filter(r=>r.delta!==null);
  const items=[
   [num(rows.length),'copies', ''],
   [num(rowsWith(rows,changed)),'notes modifiées',''],
   [num(rowsWith(rows,signs.up)),'hausses','up'],
   [num(rowsWith(rows,signs.down)),'baisses','down'],
   [num(ok.length),'paires notées','']
  ];
  $('numbers').replaceChildren(...items.map(([n,desc,c])=>{
    const d=el('div',null,'stat');d.append(el('b',n,c),el('span',desc));return d;
  }));
}
function init(k,key){
  current=k;
  const rows=records[k],s=sets[k];
  document.body.classList.remove('reading');
  Array.from($('tabs').children).forEach((btn,i)=>btn.setAttribute('aria-pressed',String(k===i)));
  $('subtitle').textContent=s.description;
  stats();
  const cases=new Map(rows.map(r=>[r.case,r.label]));
  opts('cases','Tous les ECG',[...cases].sort(([a],[b])=>compare(a,b)).map(([i,label])=>[i,'ECG '+i+' · '+label]));
  opts('why','Tous les motifs',distinct(rows,'category').map(x=>[x,x]));
  const modes=distinct(rows,'mode');
  opts('mode','Tous modes',modes.map(x=>[x,x]));
  $('mode').hidden=modes.length<2;
  $('more').classList.toggle('modes',modes.length>1);
  $('query').value='';$('order').value='abs';
  const hasReplay=sets[k].history&&rows.some(r=>Number.isFinite(r.paired));
  for (const id of ['rubric','replay']){
    const option=Array.from($('sign').options).find(o=>o.value===id);
    option.hidden=!hasReplay;option.disabled=!hasReplay;
  }
  const chosen=rows.find(r=>r.key===key);
  if(!chosen&&location.hash){try{history.replaceState(null,'',location.href.split('#')[0]);}catch(_){}}
  $('sign').value=(chosen&&!changed(chosen))||!rows.some(changed)?'all':'changed';
  filter(key);
  if(chosen&&small.matches)document.body.classList.add('reading');
}
function filter(key){
  const q=norm($('query').value), sign=signs[$('sign').value];
  const cas=$('cases').value,why=$('why').value,mode=$('mode').value;
  shown=records[current].filter(r=>sign(r)&&(!cas||cas===String(r.case))&&(!why||r.category===why)&&(!mode||r.mode===mode)&&(!q||r.search.includes(q)));
  const byKey=(a,b)=>compare(a.key,b.key);
  const byCase=(a,b)=>compare(a.case,b.case)||byKey(a,b);
  const orders={abs:(a,b)=>Math.abs(b)-Math.abs(a),up:(a,b)=>b-a,down:(a,b)=>a-b};
  const order=$('order').value;
  shown.sort(order==='id'?byKey:order==='case'?byCase:(a,b)=>Number(a.delta===null)-Number(b.delta===null)||orders[order](a.delta,b.delta)||byKey(a,b));
  $('count').textContent=num(shown.length)+(shown.length===1?' copie':' copies')+' sur '+num(records[current].length);
  const ok=shown.filter(r=>r.delta!==null),n=ok.length;
  const nNo=shown.length-n;
  const avg=n?ok.reduce((sum,r)=>sum+Math.abs(r.delta),0)/n:0;
  $('listfooter').textContent=[n?'Écart absolu moyen de la sélection · '+num(avg,1)+' pt'+(avg>1?'s':''):'',nNo?nNo+' sans paire de notes':''].filter(Boolean).join(' · ')||'Aucune note sélectionnée';
  const special={rubric:'Sélection limitée aux notes modifiées pour lesquelles V1 et V2 donnent une note différente sur les mêmes concepts.',replay:'Sélection limitée aux notes modifiées pour lesquelles la V1 rejouée diffère de la V1 enregistrée.'};
  if(special[$('sign').value])$('listfooter').append(el('p',special[$('sign').value]));
  $('none').hidden=!!shown.length;
  const frag=document.createDocumentFragment();
  shown.forEach((r,i)=>{
    const line=el('tr'), cell=el('td'),btn=el('button',r.key);
    btn.title=r.label||'';btn.setAttribute('aria-label','Lire la copie '+r.key);
    cell.append(btn);
    const delta=el('td');
    delta.append(el('b',r.delta==null?'N. C.':signed(r.delta),cls(r.delta)));
    if(r.delta===null)delta.title='Comparaison impossible, une note au moins est manquante';
    line.append(cell,el('td',r.case),el('td',num(r.v1)),el('td',num(r.v2)),delta);
    line.onclick=()=>select(i,true);frag.append(line);
  });
  $('lines').replaceChildren(frag);
  $('scroll').scrollTop=0;active=null;
  select(Math.max(0,shown.findIndex(r=>r.key===key)),false);
}
function highlight(container,text,ev){
  const letters=Array.from(text);
  let stop=0,marks=0;
  const order=ev.filter(e=>Number.isInteger(e.start)&&Number.isInteger(e.end)&&e.start>=0&&e.end>e.start&&e.end<=letters.length).sort((a,b)=>a.start-b.start||b.end-a.end);
  for(const e of order){
    if(e.start<stop||letters.slice(e.start,e.end).join('')!==e.quote)continue;
    const mark=el('mark',e.quote,e.status==='present'?'':'negative');
    mark.title=e.label+' · '+statusLabel(e.status);
    container.append(letters.slice(stop,e.start).join(''),mark);
    stop=e.end;marks++;
  }
  container.append(letters.slice(stop).join(''));return marks;
}
const statusLabel=s=>({absent:'nié',hypothese:'hypothèse',present:'affirmé'}[s]||s||'');
function grade(name,n,c){
  const d=el('div'), g=el('div',null,'grade');g.append(el('strong',num(n),c),el('small','/ 100'));d.append(el('small',name),g);return d;
}
function renderCopy(r){
  const d=$('detail');
  const label=sets[current].history?'Note enregistrée':'V1 rejouée';
  const history=sets[current].history;
  const heading=el('h2',r.label||'ECG '+r.case);
  d.append(el('span','ECG '+r.case+(r.mode?' · '+r.mode:''),'cap'),heading);
  const scores=el('div');scores.id='score';
  scores.append(grade(label,r.v1),el('span','→','arrow'),grade('V2 expérimentale',r.v2,'v2'),el('span',r.delta===null?'N. C.':signed(r.delta)+' pt'+(Math.abs(r.delta)>1?'s':''),'delta '+cls(r.delta)));
  d.append(scores);
  if(r.delta===null)d.append(el('p','Comparaison impossible. Une note absente ne vaut pas zéro.','note'));
  const box=el('div',null,'reason');
  if(r.category)box.append(el('strong',r.category));
  if(r.reason)box.append(el('p',r.reason));
  if(box.childElementCount)d.append(box);
  if(history&&Number.isFinite(r.paired)&&Number.isFinite(r.v2)){
    const parts=el('div',null,'decomp');
    const a=el('div'),b=el('div');
    a.append(el('small','V1 sur les concepts de la V2'),el('strong',num(r.paired)+' / 100'));
    const rule=diff(r.paired,r.v2),other=diff(r.v1,r.paired);
    b.append(el('small','Effet du barème à concepts identiques'),el('strong',signed(rule)+' pt'+(Math.abs(rule)>1?'s':''),cls(rule)));
    parts.append(a,b);
    if(other!==null&&other!==0)parts.append(el('p','Le passage de la V1 enregistrée à la V1 rejouée représente '+signed(other)+' pt'+(Math.abs(other)>1?'s':'')+'. Les traces ne permettent pas d’en identifier précisément la cause.'));
    else if(other===0)parts.append(el('p','La V1 rejouée retrouve la note enregistrée. Cela ne garantit pas que les concepts extraits à l’époque étaient identiques.'));
    d.append(parts);
  } else if(history&&r.delta!==null) {
    d.append(el('p','Le motif décrit la décision V2. La part exacte de chaque cause dans l’écart avec la note historique reste inconnue.','legend'));
  }
  const ev=r.evidence||[];
  const textBox=el('div',null,'answer');
  const marks=highlight(textBox,r.text||'',ev);
  if(!r.text)textBox.textContent='Texte indisponible.';
  d.append(el('h3','Réponse de l’étudiant'),textBox);
  if(marks)d.append(el('p','Les passages surlignés correspondent aux extraits repérés. Le beige signale une négation ou une hypothèse.','legend'));
  if(r.details?.length){
    const ul=el('ul');for(const line of r.details)ul.append(el('li',line));
    d.append(el('h3','Détail de la correction'),ul);
  }
  if(ev.length){
    const chips=el('div',null,'chips'),seen=new Set();
    ev.forEach(e=>{
      const tag=(e.label||e.quote||'')+(e.status==='present'?'':' · '+statusLabel(e.status));
      if(!tag||seen.has(tag))return;
      seen.add(tag);
      const c=el('span',tag,'chip '+(e.status==='present'?'':'negative'));
      if(e.quote)c.title=e.quote;chips.append(c);
    });
    d.append(el('h3','Concepts repérés'),chips);
  }
  if(r.feedback)d.append(el('h3','Commentaire proposé'),el('p',r.feedback));
  if(r.mastery)d.append(el('h3','Validation du parcours'),el('p',r.mastery));
  if(r.review)d.append(el('p','Relecture enseignante recommandée avant toute décision.','note'));
  d.append(el('p','Confidentiel · '+sets[current].name+' · '+sets[current].description,'endnote'));
}
function select(i,open){
  index=i;const r=shown[i],d=$('detail');
  $('prev').disabled=i<=0;$('next').disabled=i>=shown.length-1;$('print').disabled=!r;
  $('pos').textContent=r?(i+1)+' / '+shown.length:'';
  d.replaceChildren();d.scrollTop=0;
  if(!r){$('id').textContent='Aucune sélection';d.append(el('p','Modifiez les filtres pour afficher une copie.','empty'));return;}
  if(active){active.classList.remove('active');active.querySelector('button').removeAttribute('aria-current');}
  active=$('lines').children[i];
  active.classList.add('active');active.querySelector('button').setAttribute('aria-current','true');
  const sc=$('scroll');
  const rect=active.getBoundingClientRect(),area=sc.getBoundingClientRect();
  if(rect.top<area.top+38)sc.scrollTop+=rect.top-area.top-38;
  else if(rect.bottom>area.bottom)sc.scrollTop+=rect.bottom-area.bottom+3;
  $('id').textContent='Copie '+r.key;
  renderCopy(r);
  if(open){
    if(small.matches)document.body.classList.add('reading');
    try{history.replaceState(null,'','#'+encodeURIComponent(r.key));}catch(_){}
  }
}
function goHash(){
  let key='';
  try{key=decodeURIComponent(location.hash.slice(1));}catch(_){}
  const i=records.findIndex(s=>s.some(r=>r.key===key));
  init(i<0?0:i,key);
}
sets.forEach((s,i)=>{
  const tab=el('button',s.name);tab.onclick=()=>init(i);$('tabs').append(tab);
  $('how').append(el('h3',s.name),el('p',s.description));
});
$('how').append(
 el('p','Le recueil est réparti entre la série principale et les autres saisies. Les identifiants L correspondent aux numéros de ligne du relevé. Les autres onglets réutilisent des copies et ne doivent pas être additionnés.'),
 el('p','Sur les ECG 24, 25, 26, 28, 37 et 48, 70 points portent sur la conclusion et 30 sur les arguments. Ailleurs, le diagnostic porte les 100 points. Sans conclusion aux cas 3, 8, 38 et 39, le descriptif peut rapporter jusqu’à 40 points. Dans les exercices dédiés au SCA ST+, le sus-ST explicite reçoit le crédit prévu par l’arbitrage pédagogique d’octobre. Le crédit est réparti entre critères distincts. Un diagnostic de niveau plus général vaut au plus la moitié du critère. Une hypothèse reçoit 70 % du crédit de l’affirmation. Certaines discordances plafonnent le résultat. Cette grille expérimentale reste à valider.'),
 el('p','Les extraits surlignés proviennent d’un repérage lexical hors ligne ou des concepts archivés. Une preuve peut être manquée ou mal comprise. Un simple silence du moteur n’établit pas une erreur de l’étudiant. Les statuts de parcours sont simulés.'),
 el('p','Les compteurs du haut portent sur le jeu entier. La liste affiche par défaut les seuls changements de note, du plus grand au plus petit en valeur absolue. La moyenne en bas de liste porte sur les copies filtrées disposant de deux notes.'),
 el('p','L’écart représente la note V2 moins la note V1. Une hausse apparaît en vert et une baisse en brun. Le sens de la variation ne suffit pas à juger si la nouvelle note est meilleure. N. C. signifie que les deux notes ne sont pas disponibles.'),
 el('p','Pour les notes historiques, la V1 rejouée sur les concepts de la V2 sert à isoler l’effet du barème. Le reste de la variation peut dépendre de l’extraction ou de la version utilisée au moment de la soumission. Les motifs expliquent le calcul expérimental. Les filtres « Effet du barème » et « Écart au rejeu V1 » portent sur les notes modifiées. Une même copie peut relever des deux.'),
 el('p','Les flèches gauche et droite permettent de parcourir les copies sélectionnées. L’impression concerne uniquement la fiche affichée. Ce fichier contient des textes d’étudiants et doit rester confidentiel.')
);
$('help').onclick=()=>$('method').showModal();$('close').onclick=()=>$('method').close();
$('print').onclick=()=>window.print();
$('back').onclick=()=>document.body.classList.remove('reading');
$('clear').onclick=()=>init(current);
$('prev').onclick=()=>select(index-1,true);$('next').onclick=()=>select(index+1,true);
$('query').oninput=()=>filter();for(const id of ['cases','why','order','mode','sign'])$(id).onchange=()=>filter();
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||e.shiftKey||$('method').open||['INPUT','SELECT'].includes(e.target.tagName))return;
  if(e.key==='ArrowRight'&&index+1<shown.length)select(index+1,true);
  if(e.key==='ArrowLeft'&&index>0)select(index-1,true);
  if(e.key==='Escape')document.body.classList.remove('reading');
});
window.addEventListener('hashchange',goHash);goHash();
"""
