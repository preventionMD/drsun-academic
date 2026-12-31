(() => {
'use strict';
const $=id=>document.getElementById(id), root=document.documentElement;
const controls=['pub-search','pub-year','pub-type','pub-sort'].map($);
const valid=d=>d && d.schema===1 && d.orcid==='0000-0003-3812-3164' && Array.isArray(d.publications) && d.publications.length>0 && d.publications.every(p=>typeof p.title==='string');
const tr=(en,zh)=>root.dataset.lang==='zh'?zh:en;
const types={journal:['Journal work','期刊成果'],conference:['Conference','会议成果'],preprint:['Preprint','预印本'],other:['Other / unclear','其他／未分类']};
let data=window.PUBLICATION_SEED, page=1, mode='seed', list=[];
const cacheKey='cs-publications-v2';
try {const cached=JSON.parse(localStorage.getItem(cacheKey));if(valid(cached)&&Date.parse(cached.last_attempt)>Date.parse(data.last_attempt)){data=cached;mode='cache'}} catch{}
const dateText=d=>d?new Date(d).toLocaleString(root.dataset.lang==='zh'?'zh-CN':'en-US',{dateStyle:'medium',timeStyle:'short'}):tr('Not yet synced','尚未同步');
const elem=(tag,t,cls)=>{const n=document.createElement(tag);if(t!==undefined)n.textContent=t;if(cls)n.className=cls;return n};
function filters(){
  const prev=controls[1].value;
  controls[1].replaceChildren(new Option(tr('All years','全部年份'),'all'));
  [...new Set(data.publications.map(p=>p.year).filter(Boolean))].sort().reverse().forEach(y=>controls[1].add(new Option(y,y)));
  if([...controls[1].options].some(o=>o.value===prev))controls[1].value=prev;
  controls[0].placeholder=tr('Title, journal, author, DOI','标题、期刊、作者、DOI');
  const options=[[tr('All types','全部类型'),...Object.values(types).map(a=>tr(...a))],[tr('Newest','最新'),tr('Oldest','最早'),tr('Crossref citations','Crossref 引用')]];
  [controls[2],controls[3]].forEach((s,i)=>[...s.options].forEach((o,j)=>o.text=options[i][j]));
}
function stats(){
  const a=data.publications, cited=a.filter(p=>Number.isInteger(p.crossref_citations)&&p.crossref_citations>=0).map(p=>p.crossref_citations).sort((a,b)=>b-a);
  $('metric-total').textContent=a.length.toLocaleString();
  $('metric-pubmed').textContent=a.filter(p=>p.pmid).length.toLocaleString();
  $('metric-citations').textContent=cited.length?cited.reduce((a,b)=>a+b,0).toLocaleString():'—';
  $('metric-h').textContent=cited.length?cited.filter((c,i)=>c>=i+1).length:'—';
  $('metric-coverage').textContent=tr('Crossref metrics cover '+cited.length+' of '+a.length+' listed outputs only; not a comprehensive author citation count.','Crossref 指标仅覆盖 '+a.length+' 项成果中的 '+cited.length+' 项，不代表作者的完整引用统计。');
  const stale=!data.last_success||Date.now()-Date.parse(data.last_success)>40*24*3600000;
  const labels={seed:tr('Bundled snapshot','随网站附带的快照'),cache:tr('Cached snapshot','缓存快照'),live:tr('Synced feed','自动同步数据'),offline:tr('Feed unavailable · retained snapshot','数据源暂不可用 · 已保留快照')};
  $('sync-status').textContent=labels[mode]+' · '+tr('Last successful source sync: ','最近成功同步：')+dateText(data.last_success)+(stale?' · '+tr('May be outdated','可能已过期'):'');
  const ul=$('source-status');ul.replaceChildren();
  ['ORCID','Crossref','PubMed'].forEach(name=>{const s=data.sources?.[name]||{};ul.append(elem('li',name+' · '+(s.status==='ok'?tr('Success','成功'):s.status==='failed'?tr('Failed; prior data retained','失败，保留历史数据'):tr('Not yet checked','尚未检查'))+' · '+dateText(s.last_success)))});
}
function links(p,box){
  const div=elem('div',undefined,'paper-links');
  const link=(label,url)=>{const a=elem('a',label);a.href=url;a.target='_blank';a.rel='noopener noreferrer';div.append(a)};
  if(/^\d+$/.test(p.pmid||''))link('PubMed','https://pubmed.ncbi.nlm.nih.gov/'+p.pmid+'/');
  if(/^10\.\d{4,9}\/.+/.test(p.doi||''))link('DOI','https://doi.org/'+encodeURI(p.doi));
  if(!div.children.length)link('ORCID','https://orcid.org/0000-0003-3812-3164');
  box.append(div);
}
function render(){
  const q=controls[0].value.toLowerCase().trim(), year=controls[1].value, type=controls[2].value, sort=controls[3].value;
  list=data.publications.filter(p=>(year==='all'||p.year===year)&&(type==='all'||p.type===type)&&[p.title,p.journal,p.doi,p.pmid,...(p.authors||[])].join(' ').toLowerCase().includes(q));
  list.sort((a,b)=>sort==='cited'?((b.crossref_citations??-1)-(a.crossref_citations??-1)):sort==='oldest'?String(a.date||a.year).localeCompare(String(b.date||b.year)):String(b.date||b.year).localeCompare(String(a.date||a.year)));
  const max=Math.max(1,Math.ceil(list.length/12));page=Math.max(1,Math.min(page,max));$('pub-count').textContent=tr(list.length+' matching outputs',list.length+' 项匹配成果');
  const dest=$('publication-list');dest.replaceChildren();
  for(const p of list.slice((page-1)*12,page*12)){
    const card=elem('article',undefined,'publication-item'); card.append(elem('span',[p.year,p.journal].filter(Boolean).join(' · ')),elem('h3',p.title),elem('span',tr(...(types[p.type]||types.other))+' · '+(p.sources||[]).join(' / '),'paper-type'));
    if(p.authors?.length)card.append(elem('p',p.authors.join(', ')));
    if(Number.isInteger(p.crossref_citations))card.append(elem('p',tr('Crossref citations: ','Crossref 引用：')+p.crossref_citations));
    links(p,card);dest.append(card);
  }
  if(!list.length)dest.append(elem('p',tr('No matching publications.','没有匹配的成果。')));
  $('page-info').textContent=page+' / '+max;$('pub-prev').disabled=page===1;$('pub-next').disabled=page===max;$('export-csv').disabled=!list.length;
}
controls.forEach(c=>c.addEventListener(c.tagName==='INPUT'?'input':'change',()=>{page=1;render()}));
$('pub-prev').onclick=()=>{page--;render()};$('pub-next').onclick=()=>{page++;render()};
$('export-csv').onclick=()=>{
  const keys=['year','title','journal','type','authors','doi','pmid','crossref_citations','sources'];
  const quote=v=>'"'+String(v??'').replace(/^[=+@\-\t\r]/,"'$&").replace(/"/g,'""')+'"';
  const csv=[keys.join(','),...list.map(p=>keys.map(k=>quote(Array.isArray(p[k])?p[k].join('; '):p[k])).join(','))].join('\r\n');
  const url=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'}));const a=elem('a');a.href=url;a.download='chenyu-sun-publications.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
function refresh(){filters();stats();render()}
new MutationObserver(refresh).observe(root,{attributes:true,attributeFilter:['data-lang']});
refresh();
async function sync(){
  try{
    const url=window.PUBLICATION_FEED;
    if(!url)return;
    const response=await fetch(url,{cache:'no-cache',signal:AbortSignal.timeout(10000)});
    if(!response.ok)throw Error('Feed HTTP '+response.status);
    const feed=await response.json();
    if(!valid(feed)||Date.parse(feed.last_attempt)<Date.parse(data.last_attempt))throw Error('Invalid or older feed');
    data=feed;mode='live';try{localStorage.setItem(cacheKey,JSON.stringify(feed))}catch{};refresh();
  }catch{mode='offline';stats()}
}
sync();
})();
