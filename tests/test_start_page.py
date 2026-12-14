"""Exercise the generated page script, rather than just its Python template."""
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from start_page import render, github_example, EXAMPLE
from context import compose


class Parser(HTMLParser):
    def __init__(self):
        super().__init__();self.scripts=[];self.current=None;self.attrs=None
    def handle_starttag(self,tag,attrs):
        if tag=='script':self.current='';self.attrs=dict(attrs)
    def handle_data(self,data):
        if self.current is not None:self.current+=data
    def handle_endtag(self,tag):
        if tag=='script' and self.current is not None:
            self.scripts.append((self.attrs,self.current));self.current=None


class StartPageTests(unittest.TestCase):
    def test_github_example_is_complete_and_matches_offline(self):
        prompt = (ROOT/'SLOPWARD.txt').read_text(encoding='utf-8').rstrip()
        demo = github_example()
        self.assertEqual(demo.split('```text\n')[1].split('\n```')[0], prompt + '\n\n' + EXAMPLE)
        self.assertEqual(demo, (ROOT/'docs'/'TRY.md').read_text(encoding='utf-8'))
        self.assertIn(EXAMPLE, render())

    def test_embedded_prompt_matches_shipped_file(self):
        p=Parser();p.feed(render())
        data=json.loads(next(content for attrs,content in p.scripts if attrs.get('id')=='protocol-data'))
        self.assertEqual(data['default'],compose()['text'])
        self.assertTrue(data['modules'])

    @unittest.skipUnless(shutil.which('node'),'Node unavailable for page script test')
    def test_generated_javascript_syntax_and_interactions(self):
        p=Parser();p.feed(render())
        data=next(content for attrs,content in p.scripts if attrs.get('id')=='protocol-data')
        source=next(content for attrs,content in p.scripts if not attrs.get('type'))
        setup=r'''
const assert=require('node:assert/strict');
const nodes={};
function element(id){return nodes[id]||(nodes[id]={value:'',textContent:'',events:{},addEventListener(n,f){this.events[n]=f;},focus(){this.focused=true;},select(){this.selected=true;}});}
element('protocol-data').textContent=DATA;
const choicesFixture=['writing','research'].map(value=>({value,checked:false,events:{},addEventListener(n,f){this.events[n]=f;}}));
global.document={getElementById:element,querySelectorAll:()=>choicesFixture,createElement:()=>({click(){global.clickedDownload=true;}})};
Object.defineProperty(global,'navigator',{value:{clipboard:{writeText:async text=>{global.clipboardText=text;}}},configurable:true});
global.URL={createObjectURL:()=>"blob:test",revokeObjectURL:()=>{}};
'''.replace('DATA',json.dumps(data))
        checks=r'''
(async()=>{
assert.equal(element('prompt').value,JSON.parse(DATA).default);
choicesFixture.forEach(x=>x.checked=true);choicesFixture[0].events.change();
assert.equal(element('prompt').value,EXPECTED);
await element('copy').events.click();assert.equal(global.clipboardText,EXPECTED);
element('demo').textContent='A sample task';
await element('demo-copy').events.click();
const expectedDemo=JSON.parse(DATA).default.trimEnd()+'\n\nA sample task';
assert.equal(global.clipboardText,expectedDemo);
assert.equal(element('prompt').value,EXPECTED);
navigator.clipboard=null;
await element('demo-copy').events.click();
assert.equal(element('demo-fallback').hidden,false);
assert.equal(element('demo-text').value,expectedDemo);
assert.equal(element('demo-text').selected,true);
await element('copy').events.click();assert.equal(element('prompt').selected,true);
element('download').events.click();assert.equal(global.clickedDownload,true);
element('reset').events.click();assert.equal(element('prompt').value,JSON.parse(DATA).default);
})().catch(e=>{console.error(e);process.exitCode=1;});
'''.replace('DATA',json.dumps(data)).replace('EXPECTED',json.dumps(compose(['writing','research'])['text']))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'page-test.cjs';path.write_text(setup+'\n'+source+'\n'+checks,encoding='utf-8')
            checked=subprocess.run(['node','--check',str(path)],capture_output=True,text=True,timeout=10)
            self.assertEqual(checked.returncode,0,checked.stderr)
            result=subprocess.run(['node',str(path)],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
