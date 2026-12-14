"""Small, purpose-routed stacks; not a popularity ranking or install command."""
import argparse
import json
from catalog import ROOT, seed_records
from quality import profile
STACKS={
 'universal':[('direction and review','miqdadbadjuber/anti-slop'),('substance checks','AgriciDaniel/anti-slop')],
 'writing':[('writing guidance','blader/humanizer'),('deterministic diagnostics','bdouble/anti-slop'),('meaning preservation','conorbronsdon/avoid-ai-writing')],
 'code':[('behavior and verification','Mo-Awadalla/anti-slop'),('lint candidate','antfu/eslint-plugin-slop'),('staged TypeScript/React checks','gretchenfitze/anti-slop')],
 'web-ui':[('visual direction','Leonxlnx/taste-skill'),('review and iteration','pbakaus/impeccable'),('DOM diagnostic','hayattcodes/Slop-Detector')],
 'research':[('claim checking research','Liyan06/MiniCheck'),('substance checks','AgriciDaniel/anti-slop')],
 'documents-slides':[('editorial and layout review','jhuse25/anti-slop-design-skills'),('technical prose diagnostics','adewale/anti-slop-writing')],
 'image':[('visual review','ALVZ93/anti-slop'),('provenance','contentauth/c2patool')],
 'animation':[('motion reference (UI/web, not film)','AThevon/genjutsu'),('adjacent generated video benchmark','Vchitect/VBench')],
 'asset-media':[('cross-domain direction','miqdadbadjuber/anti-slop'),('adjacent generated video benchmark','Vchitect/VBench'),('pipeline code audit','Mo-Awadalla/anti-slop')],
 'evidence-media':[('claims','Liyan06/MiniCheck'),('script and captions','adewale/anti-slop-writing'),('adjacent generated video benchmark','Vchitect/VBench')],
 'audio':[('provenance research','contentauth/c2patool')],
 'agent-workflow':[('modular routing','Quegenx/agent-skills'),('engineering verification','DevgenX/slop-skills')],
}

def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',choices=sorted(STACKS));a=p.parse_args(argv)
 rows={r['repo'].lower():r for r in seed_records()}
 tools=[{'role':role,'repo':repo,'url':rows[repo.lower()]['url'],'scope':rows[repo.lower()]['scope'],'evidence':rows[repo.lower()]['evidence']} for role,repo in STACKS[a.profile]]
 print(json.dumps({'profile':a.profile,'tools_to_inspect':tools,'gates':profile(a.profile)['gates'],'notice':'These are documentation-based starting points, not tested effectiveness rankings. Inspect pinned source, compare overlap, and adopt at most one tool per purpose initially. The local evidence gates are independent of upstream tool installation.'},indent=2));return 0
