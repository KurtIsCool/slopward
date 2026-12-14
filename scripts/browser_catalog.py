"""Generate a standalone, offline searchable HTML snapshot; no external scripts."""
import argparse
import json
from pathlib import Path
from catalog import ROOT, CATEGORIES
from triage import all_rows

def render(rows):
    safe=[{'repo':r['repo'],'category':r['category'],'scope':r['scope'],'evidence':r.get('evidence','connector / unreviewed'),'description':r.get('description') or '', 'sources':r.get('sources',[]),'triage':r.get('triage_priority',0)} for r in rows]
    data=json.dumps(safe,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Slopward | Repository registry</title>
<style>
:root{color-scheme:light dark;--muted:#586374;--line:#cbd2dc;--accent:#075e55}*{box-sizing:border-box}body{font:15px/1.55 system-ui,sans-serif;margin:0;color:#17212d;background:#f5f7fa}main{max-width:1100px;margin:0 auto;padding:40px 24px 64px}h1{font-size:clamp(30px,4vw,46px);line-height:1.1;margin:0 0 12px;letter-spacing:-.03em}h2{font-size:17px}p{margin:0 0 16px}.intro{max-width:76ch;color:var(--muted)}.controls{display:flex;flex-wrap:wrap;gap:12px;padding:20px 0;align-items:end}label{display:grid;gap:4px;font-size:13px;font-weight:600}label:first-child{flex:1;min-width:200px}input,select,button{font:inherit;color:inherit;background:#fff;border:1px solid var(--line);border-radius:5px;padding:9px 11px}button{cursor:pointer}button:disabled{opacity:.5;cursor:default}a{color:var(--accent);font-weight:650;overflow-wrap:anywhere}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #1e90ff;outline-offset:2px}.row{border-top:1px solid var(--line);padding:14px 0;display:grid;grid-template-columns:minmax(0,1fr) 140px;gap:8px 16px}.row p{margin:3px 0 0}.meta{font-size:12px;color:var(--muted)}.pager{display:flex;align-items:center;gap:12px;margin:18px 0}.sr{position:absolute;clip:rect(0,0,0,0);width:1px;height:1px;overflow:hidden}details{font-size:12px;color:var(--muted);overflow-wrap:anywhere}summary{cursor:pointer}.notice{border-left:3px solid var(--line);padding-left:12px;font-size:14px}@media(max-width:620px){.row{grid-template-columns:1fr}main{padding:24px 16px}}@media(prefers-color-scheme:dark){:root{--muted:#a6b0bc;--line:#4d5967;--accent:#7ee2d2}body{background:#161d27;color:#eef3f8}input,select,button{background:#202a36}}
</style></head><body><main><h1>Slopward</h1><p><strong>Less slop. More craft.</strong></p><p class="intro">Search the bundled public-repository observations. Curated leads have editorial descriptions; unreviewed matches may be unrelated, duplicated forks or unsafe to install.</p><p class="notice">This catalog is not a certification, effectiveness ranking, or authorship detector. Inspect source, license and exact revision before adopting any tool.</p>
<div class="controls"><label>Search <input id="q" type="search" placeholder="animation, writing, anti-slop..." autocomplete="off"></label><label>Scope <select id="scope"><option value="all">All entries</option><option value="core">Core curated</option><option value="adjacent">Adjacent curated</option><option value="candidate">Unreviewed candidates</option></select></label><label>Category <select id="cat"><option value="all">All categories</option></select></label></div>
<p id="count" role="status" aria-live="polite"></p><div id="results"></div><div class="pager"><button id="prev">Previous</button><span id="page"></span><button id="next">Next</button></div><noscript>Enable local JavaScript to search. The CSV and JSON catalog files are also available in this repository.</noscript></main>
<script id="data" type="application/json">''' + data + '''</script>
<script>
'use strict'; const rows=JSON.parse(document.getElementById('data').textContent), byId=id=>document.getElementById(id), q=byId('q'),scope=byId('scope'),cat=byId('cat'),results=byId('results');let page=0; const pageSize=50;
const el=(tag,text,klass)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(klass)n.className=klass;return n;};
for(const name of [...new Set(rows.map(r=>r.category))].sort()){const o=el('option',name);o.value=name;cat.append(o)}
function filtered(){const words=q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);return rows.filter(r=>(scope.value==='all'||r.scope===scope.value)&&(cat.value==='all'||r.category===cat.value)&&words.every(w=>[r.repo,r.category,r.description,...r.sources].join(' ').toLowerCase().includes(w))).sort((a,b)=>{const rank=r=>r.scope==='core'?2:r.scope==='adjacent'?1:0;return rank(b)-rank(a)||b.triage-a.triage||a.repo.localeCompare(b.repo)})}
function render(){const f=filtered(),max=Math.max(1,Math.ceil(f.length/pageSize));page=Math.min(page,max-1);results.replaceChildren();byId('count').textContent=`${f.length} matches · ${rows.length} total repository names`;for(const r of f.slice(page*pageSize,(page+1)*pageSize)){const row=el('article',undefined,'row'),left=el('div'),a=el('a',r.repo);if(/^[A-Za-z0-9][A-Za-z0-9-]*\\/[A-Za-z0-9_.-]+$/.test(r.repo)){a.href='https://github.com/'+r.repo;a.rel='noopener noreferrer';}left.append(a,el('p',r.description||'Discovery lead only. Purpose and suitability not yet reviewed.'));const d=el('details'),s=el('summary','Discovery evidence');d.append(s);for(const src of r.sources)d.append(el('p',src));left.append(d);row.append(left,el('div',r.scope+' · '+r.category+' · '+r.evidence,'meta'));results.append(row)}byId('page').textContent=`Page ${page+1} of ${max}`;byId('prev').disabled=page===0;byId('next').disabled=page+1>=max;}
for(const c of [q,scope,cat])c.addEventListener(c===q?'input':'change',()=>{page=0;render()});byId('prev').addEventListener('click',()=>{page--;render()});byId('next').addEventListener('click',()=>{page++;render()});render();
</script></body></html>\n'''

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');p.add_argument('--candidates',type=Path);p.add_argument('--output',type=Path,default=ROOT/'docs/index.html');a=p.parse_args();text=render(all_rows(a.candidates));
    if a.check:
        if a.output.read_text(encoding='utf-8')!=text:raise SystemExit('Browser catalog is stale')
    else:a.output.write_text(text,encoding='utf-8',newline='\n')
if __name__=='__main__':main()
