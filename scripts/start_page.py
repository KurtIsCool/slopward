"""Generate the offline copy page from the exact shipped prompt components."""
import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


EXAMPLE = 'Rewrite the following fictional notice in 40 words or fewer. Preserve all event details, including the restriction on walk-ins. Do not invent a link or a contact person. Return only the revised notice.\n\nWe are very happy to let everyone know that we will be holding a repair workshop at the community library on Saturday, 17 April, from 10 am to noon. There is no charge for this event. We kindly ask each person to bring just one small item. Please register by Friday. We cannot accept walk-ins.'

def github_example():
    prompt = (ROOT / 'SLOPWARD.txt').read_text(encoding='utf-8').rstrip()
    return '''# Can your AI shorten this without losing the deadline?

Copy the **whole code block** below using its copy button and paste it into a fresh AI chat. It combines the standard Slopward prompt with one fictional task. No private draft needed.

**Check the response:** 40 words or fewer; free repair workshop at the community library on Saturday, 17 April, 10 am to noon; one small item per person; registration by Friday; no walk-ins. No invented link or contact person.

```text
''' + prompt + '\n\n' + EXAMPLE + '''
```

Want a fairer comparison? In a second fresh chat with the same model, paste just the last two paragraphs, starting with “Rewrite the following fictional notice.” Compare the two replies against the same checklist. A single example cannot establish general effectiveness.

[Use your own task](../SLOPWARD.txt) · [Back to Slopward](../README.md) · [What the pilot found](EVALUATION.md)
'''


def render():
    version = html.escape((ROOT/'VERSION').read_text(encoding='utf-8').strip())
    index = json.loads((ROOT/'modules/index.json').read_text(encoding='utf-8'))
    data = {'default': (ROOT/'SLOPWARD.txt').read_text(encoding='utf-8'),
            'core': (ROOT/'core/protocol.md').read_text(encoding='utf-8'),
            'modules': {r['id']: (ROOT/r['path']).read_text(encoding='utf-8') for r in index['modules']}}
    encoded = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    options = ''.join('<label class="option"><input type="checkbox" name="module" value="'+html.escape(r['id'],quote=True)+'"> '+html.escape(r['title'])+'</label>' for r in index['modules'])
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark"><title>Slopward — Better work, deliberately</title>
<style>
:root{--paper:#f6f4ec;--ink:#152520;--muted:#52635c;--line:#bac4bc;--accent:#d7ee6b;--panel:#fffefa}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.6 system-ui,-apple-system,sans-serif}a{color:inherit;text-decoration-thickness:1px;text-underline-offset:.18em}a:hover{color:var(--muted)}.wrap{max-width:1130px;margin:auto;padding:26px 28px 60px}header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--ink);padding-bottom:20px;gap:16px}.brand{font-weight:850;letter-spacing:.12em;font-size:16px}.version{font:12px/1.4 ui-monospace,monospace;color:var(--muted)}main{display:grid;grid-template-columns:minmax(260px,.85fr) minmax(0,1.15fr);gap:64px;margin-top:60px}.eyebrow{font:12px/1.4 ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}h1{font-size:clamp(42px,5.3vw,66px);line-height:1.04;letter-spacing:-.055em;font-weight:700;margin:22px 0 28px;max-width:9ch}h2{font-size:19px;margin:0 0 8px}p{margin:0 0 20px}.intro{font-size:20px;line-height:1.5}.steps{padding-left:22px}.steps li{padding:0 0 12px 8px}.quiet{font-size:14px;color:var(--muted)}.prompt-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:12px}.prompt-head label{font-weight:700}textarea{width:100%;height:448px;padding:22px;border:1px solid var(--line);border-radius:0;background:var(--panel);color:var(--ink);font:13px/1.7 ui-monospace,SFMono-Regular,monospace;resize:vertical;tab-size:2}textarea:focus,button:focus-visible,a:focus-visible,summary:focus-visible,input:focus-visible{outline:3px solid #627b16;outline-offset:3px}.buttons{display:flex;gap:12px;flex-wrap:wrap;margin-top:15px}button{font:600 15px/1.4 system-ui,sans-serif;color:var(--ink);background:var(--accent);border:1px solid var(--ink);padding:13px 22px;cursor:pointer;border-radius:0}button.secondary{background:transparent}button:hover{filter:brightness(.96)}#status{min-height:24px;margin-top:9px}.note{border-left:3px solid var(--ink);padding-left:16px;margin:28px 0;font-size:15px}details{border-top:1px solid var(--line);padding-top:18px;margin-top:26px}summary{cursor:pointer;font-weight:600}.modules{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:18px 0}.option{display:flex;align-items:flex-start;gap:6px;font-size:14px}.option input{margin-top:6px;accent-color:var(--ink)}footer{border-top:1px solid var(--line);padding-top:20px;margin-top:60px;display:flex;justify-content:space-between;gap:20px;font-size:13px;color:var(--muted)}.example{font-size:15px;background:var(--panel);padding:18px;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}@media(max-width:780px){.wrap{padding:20px}main{grid-template-columns:1fr;gap:28px;margin-top:32px}h1{max-width:14ch;margin-top:16px}.intro{max-width:42ch}textarea{height:340px}footer{flex-direction:column;margin-top:36px}.modules{grid-template-columns:1fr 1fr}}@media(prefers-color-scheme:dark){:root{--paper:#14201c;--ink:#edf2e8;--muted:#afbeb2;--line:#53635a;--panel:#1b2b24;--accent:#d7ee6b}button{color:#152520}button.secondary{color:var(--ink)}textarea:focus,button:focus-visible,a:focus-visible,summary:focus-visible{outline-color:#d7ee6b}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
#demo{white-space:pre-line;margin-top:12px}#demo-status{margin:8px 0;color:var(--muted)}#demo-status:empty{display:none}#demo-text{height:150px}.example p:last-child{margin:14px 0 0}.example details{margin:12px 0 0;padding-top:10px}.example button{padding:12px 15px}h1{max-width:11ch}main{margin-top:40px;gap:48px}button{max-width:100%}@media(max-width:780px){main{margin-top:26px;gap:25px}h1{max-width:13ch}.steps li{padding-bottom:5px}}@media(max-width:400px){.modules{grid-template-columns:1fr}.prompt-head{flex-wrap:wrap;gap:4px}header{align-items:flex-start}.version{text-align:right}}
</style></head><body><div class="wrap">
<header><div class="brand">SLOPWARD</div><div class="version">'''+version+''' / PORTABLE QUALITY PROTOCOL</div></header>
<main><section aria-labelledby="headline"><div class="eyebrow">A free prompt for your AI</div><h1 id="headline">Keep the facts. Keep your voice.</h1>
<p class="intro">Ask your AI to check the result against your brief and flag what it could not verify.</p>
<ol class="steps"><li>Copy the protocol or attach its text file.</li><li>Send it to your AI with your task or draft.</li><li>Ask for the result. Review what matters.</li></ol>
<div class="example"><h2>Try it in 60 seconds</h2>
<p>Can your AI shorten a workshop notice without dropping the deadline? Paste this fictional test into a fresh AI chat.</p>
<details><summary>Read the example task</summary><p id="demo">'''+html.escape(EXAMPLE)+'''</p></details>
<div class="buttons"><button id="demo-copy" type="button">Copy Slopward + example</button></div>
<p id="demo-status" role="status" aria-live="polite"></p>
<div id="demo-fallback" hidden><label for="demo-text">Select and copy the complete example</label><textarea id="demo-text" readonly></textarea></div>
<noscript><p>Copy the protocol and example task separately when JavaScript is disabled.</p></noscript>
<p>Check the reply: 40 words or fewer, with the same date, time, place, free entry, one-item limit, Friday deadline and no walk-ins. No invented link or contact person.</p></div>
<p class="note">It asks for concrete checks and careful repairs. Your AI's capabilities and available evidence still determine what it can verify.</p>
<p class="quiet">No installation. This page works offline. Paste only what you can share with your AI service.</p>
<p class="quiet"><a href="docs/MASTER_PROMPT.md">Usage guide</a> · <a href="docs/EVALUATION.md">What has been tested</a></p></section>
<section aria-label="Copy the protocol"><div class="prompt-head"><label for="prompt">Your protocol</label><span id="count" class="quiet"></span></div>
<textarea id="prompt" readonly spellcheck="false" aria-describedby="status">'''+html.escape(data['default'])+'''</textarea>
<div class="buttons"><button id="copy" type="button">Copy Slopward</button><button id="download" class="secondary" type="button">Download .txt</button></div>
<p id="status" class="quiet" role="status" aria-live="polite"></p>
<details><summary>Optional: compose focused guidance</summary><p class="quiet">The default already adapts across tasks. Select modules only when you want more detail in those areas. This uses the compact core.</p>
<div class="modules">'''+options+'''</div><button id="reset" class="secondary" type="button">Restore default</button></details>
<noscript><p>JavaScript is disabled. Select and copy the text above, or open <a href="SLOPWARD.txt">the text file</a>.</p></noscript></section></main>
<footer><span>Preserve meaning. Check evidence. Make deliberate choices.</span><span><a href="README.md">Project guide</a> · <a href="docs/index.html">Research catalog</a></span></footer>
</div><script id="protocol-data" type="application/json">'''+encoded+r'''</script>
<script>
'use strict';
const data=JSON.parse(document.getElementById('protocol-data').textContent);
const field=document.getElementById('prompt');
const status=document.getElementById('status');
const choices=Array.from(document.querySelectorAll('input[name="module"]'));
function update(){const names=choices.filter(x=>x.checked).map(x=>x.value);field.value=names.length?[data.core,...names.map(x=>data.modules[x])].map(x=>x.trimEnd()).join('\n\n')+'\n':data.default;document.getElementById('count').textContent=Array.from(field.value).length.toLocaleString()+' characters';status.textContent='';}
choices.forEach(x=>x.addEventListener('change',update));
document.getElementById('reset').addEventListener('click',()=>{choices.forEach(x=>x.checked=false);update();});
document.getElementById('copy').addEventListener('click',async()=>{try{if(!navigator.clipboard)throw new Error('Clipboard unavailable');await navigator.clipboard.writeText(field.value);status.textContent='Copied. Paste it into your AI conversation with your task.';}catch(e){field.focus();field.select();status.textContent='Text selected. Press Ctrl+C (or Command+C) to copy.';}});
document.getElementById('demo-copy').addEventListener('click',async()=>{
  const result=data.default.trimEnd()+'\n\n'+document.getElementById('demo').textContent;
  const demoStatus=document.getElementById('demo-status');
  const fallback=document.getElementById('demo-fallback');
  try {
    if(!navigator.clipboard)throw new Error('Clipboard unavailable');
    await navigator.clipboard.writeText(result);fallback.hidden=true;
    demoStatus.textContent='Copied. Paste into your AI chat.';
  } catch {
    const manual=document.getElementById('demo-text');
    fallback.hidden=false;manual.value=result;manual.focus();manual.select();
    demoStatus.textContent='Text selected. Use your device’s Copy command.';
  }
});
document.getElementById('download').addEventListener('click',()=>{const blob=new Blob([field.value],{type:'text/plain;charset=utf-8'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='SLOPWARD.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status.textContent='Your text file is ready to save.';});
update();
</script></body></html>
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    outputs = {ROOT/'START.html': render(), ROOT/'docs'/'TRY.md': github_example()}
    for target, content in outputs.items():
        if a.check:
            if not target.exists() or target.read_text(encoding='utf-8') != content:
                raise SystemExit(f'Stale {target.name}; run scripts/start_page.py')
        else:
            target.write_text(content, encoding='utf-8', newline='\n')
    print('Offline copy page and GitHub example match shipped prompt components')


if __name__ == '__main__':
    main()
