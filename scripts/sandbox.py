"""Opt-in Docker adapter boundary; refuse when isolation is unavailable. Never auto-install."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
from quality import inside, sha
from engine import normalize_path
from adapters import load

IMAGE=re.compile(r'[a-z0-9][a-z0-9./:_-]*@sha256:[a-f0-9]{64}')


def command(manifest,staging,name,docker):
    image=manifest.get('image','');args=manifest.get('args',[])
    if not isinstance(image,str) or not IMAGE.fullmatch(image):raise ValueError('image must be pinned by SHA-256 digest')
    if not isinstance(args,list) or any(not isinstance(x,str) or '\x00' in x or len(x)>1000 for x in args) or len(args)>40:raise ValueError('invalid adapter arguments')
    if ',' in str(staging):raise ValueError('staging path contains mount delimiter')
    return [docker,'run','--name',name,'--rm','--pull','never','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','65534:65534','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=32m','--mount',f'type=bind,src={staging},dst=/input,readonly','--workdir','/input','--log-driver','none',image]+args


def bounded_process(args,timeout,env,limit=1024*1024):
    p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
    outputs=[bytearray(),bytearray()];exceeded=threading.Event()
    def reader(stream,buf):
        while True:
            chunk=stream.read(8192)
            if not chunk:break
            if len(buf)+len(chunk)>limit:
                exceeded.set();p.kill();break
            buf.extend(chunk)
    threads=[threading.Thread(target=reader,args=(s,b),daemon=True) for s,b in zip((p.stdout,p.stderr),outputs)]
    for t in threads:t.start()
    try:p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:p.kill();p.wait();raise RuntimeError('adapter timed out')
    finally:
        for t in threads:t.join(timeout=2)
        p.stdout.close();p.stderr.close()
    if exceeded.is_set():raise RuntimeError('adapter output limit exceeded')
    return p.returncode,bytes(outputs[0]),bytes(outputs[1])


def run_sandbox(root,manifest,execute=False):
    if not execute:raise ValueError('sandbox execution requires explicit --execute; never runs from discovery')
    if not isinstance(manifest,dict) or manifest.get('schema')!=1 or set(manifest)-{'schema','image','args','inputs','timeout_seconds'}:raise ValueError('invalid adapter manifest')
    timeout=manifest.get('timeout_seconds',30)
    if type(timeout)!=int or not 1<=timeout<=120:raise ValueError('invalid timeout')
    files=manifest.get('inputs',[])
    if not isinstance(files,list) or not files or len(files)>100 or len(set(files))!=len(files):raise ValueError('explicit unique input file list required')
    docker=shutil.which('docker')
    if not docker:return {'status':'NOT_TESTED','reason':'Docker unavailable; no unsandboxed fallback'}
    # Deliberately do not inherit API tokens, Docker context overrides, or host config.
    env={k:os.environ[k] for k in ('PATH','SystemRoot','WINDIR','TEMP','TMP') if k in os.environ}
    name='slopward-'+uuid.uuid4().hex; hashes={};total=0
    with tempfile.TemporaryDirectory() as temp:
        stage=Path(temp)/'input';stage.mkdir(mode=0o755);dc=Path(temp)/'docker-config';dc.mkdir();env['DOCKER_CONFIG']=str(dc);env['HOME']=str(Path(temp));
        args=command(manifest,stage,name,docker)
        for f in files:
            normalize_path(root,f);p=inside(root,f);total+=p.stat().st_size
            if total>32*1024*1024:raise ValueError('input size limit exceeded')
            target=stage/f;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target);target.chmod(0o444);hashes[f]=sha(target)
            if hashes[f]!=sha(p):raise ValueError('input changed during staging')
        try:
            code,out,err=bounded_process(args,timeout,env)
            if code:return {'status':'NOT_TESTED','reason':f'isolated adapter exited {code}','diagnostic':err.decode(errors='replace')[:400]}
            payload=json.loads(out)
            if not isinstance(payload,dict) or set(payload)!={'findings'} or not isinstance(payload['findings'],list) or len(payload['findings'])>1000:raise ValueError('invalid finding payload')
            fields={'code','severity','artifact','location','evidence','remediation'}
            for f in payload['findings']:
                if not isinstance(f,dict) or set(f)!=fields or any(not isinstance(x,str) or len(x)>1000 for x in f.values()) or f['artifact'] not in hashes or f['severity'] not in ('error','warning','info'):raise ValueError('invalid finding')
            return {'status':'MEASURED_UNQUALIFIED','image':manifest['image'],'input_hashes':hashes,'findings':payload['findings'],'notice':'Untrusted adapter output, not release approval.'}
        except (OSError,RuntimeError,ValueError) as e:return {'status':'NOT_TESTED','reason':str(e)}
        finally:
            try:subprocess.run([docker,'rm','-f',name],env=env,timeout=10,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except (OSError,subprocess.SubprocessError):pass
