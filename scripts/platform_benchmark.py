"""Reproducible local cold/warm cache experiment on synthetic files and an optional generated video."""
import argparse,json,shutil,statistics,subprocess,tempfile,time
from pathlib import Path
from engine import run
from discover import atomic_json


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);files=[]
        for i in range(80):
            name=f'item-{i}.txt';(root/name).write_text(f'Fixture {i}. A complete plain text record.\n',encoding='utf-8');files.append(name)
        media=bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))
        if media:
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=640x360:r=24:d=3','-c:v','mpeg4',str(root/'sample.mp4')],check=True,timeout=30);files.append('sample.mp4')
        cfg={'schema':1,'profile':'universal','artifacts':files,'require_final_newline':True}
        cache=root/'cache.sqlite3';cold=[];warm=[]
        for _ in range(3):
            t=time.perf_counter();a=run(root,cfg,cache,4,True);cold.append(time.perf_counter()-t)
            t=time.perf_counter();b=run(root,cfg,cache,4);warm.append(time.perf_counter()-t)
        if a['blockers'] or b['blockers']:raise RuntimeError('benchmark fixture did not pass')
        def med(xs):return round(statistics.median(xs)*1000,3)
        (root/'item-0.txt').write_text('One edited record.\n',encoding='utf-8');changed=run(root,cfg,cache,4)
        return {'workload':{'plain_text_files':80,'generated_video':media,'repeats':3,'jobs':4},'full_median_ms':med(cold),'warm_median_ms':med(warm),'full_over_warm_ratio':round(statistics.median(cold)/statistics.median(warm),3),'cold_executed':a['executed'],'warm_executed':b['executed'],'warm_hits':b['cache_hits'],'one_text_edit_executed':changed['executed'],'one_text_edit_hits':changed['cache_hits'],'notice':'Synthetic local workload, measured here. Includes hashing, process startup, SQLite and FFmpeg when available. Not a production render-speed claim.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);a=p.parse_args();r=benchmark();print(json.dumps(r,indent=2));
    if a.output:atomic_json(a.output,r)
