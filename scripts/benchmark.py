"""Offline synthetic persistence benchmark, not a live crawler speed measurement."""
import json
import tempfile
import time
from pathlib import Path
from registry import Registry
from discover import atomic_json

def run(pages=80,per_page=30):
    batches=[[{'repo':f'fixture/repo-{p*per_page+i:05d}','url':f'https://github.com/fixture/repo-{p*per_page+i:05d}','sources':['synthetic'], 'status':'unreviewed','id':p*per_page+i+1,'public_metadata_seen':True} for i in range(per_page)] for p in range(pages)]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);old={};total=0;start=time.perf_counter()
        for batch in batches:
            for r in batch:old[r['repo'].lower()]=r
            atomic_json(root/'legacy.json',sorted(old.values(),key=lambda r:r['repo'].lower()));total+=(root/'legacy.json').stat().st_size
        legacy=time.perf_counter()-start
        start=time.perf_counter();r=Registry(root/'db.sqlite3')
        matrix={'repository_queries':[],'code_queries':[],'readme_indexes':[]};run_id=r.start(matrix,'core',False)
        with r.db:r.add_tasks(run_id,[{'page':p,'type':'synthetic'} for p in range(pages)])
        for batch in batches:r.commit_task(r.pending(run_id),[],{'status':'complete'},batch)
        r.export(root/'new',run_id);r.close();sql=time.perf_counter()-start
        final=(root/'new/candidates.json').stat().st_size
        assert len(json.loads((root/'new/candidates.json').read_text()))==len(old)
    return {'scope':'Local synthetic persistence only; no GitHub requests. Legacy writes only full candidate JSON per page (conservative; v1 also wrote state/report). New writes SQLite transactions and final JSON export. Timing varies by machine and storage.', 'pages':pages,'records':pages*per_page,'legacy_seconds':round(legacy,4),'sqlite_seconds':round(sql,4),'observed_local_speed_ratio':round(legacy/sql,2),'legacy_candidate_json_bytes_serialized':total,'new_final_candidate_json_bytes':final,'legacy_full_exports':pages,'new_full_exports':1,'notice':'Byte totals compare candidate JSON serialization only, not SQLite disk writes or total I/O.'}

if __name__=='__main__': print(json.dumps(run(),indent=2))
