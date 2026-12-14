"""First-party, read-only defect checks. No project Python code is executed."""
from fractions import Fraction
import json
import math
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
from quality import scan_text, inside, sha, probe_media


def finding(code, path, evidence, severity='error', location='', remediation='Review and correct the indicated defect.'):
    return dict(code=code, severity=severity, artifact=path, location=str(location), evidence=str(evidence)[:1000], remediation=remediation)


def strict_json(text):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError('duplicate JSON key: '+k)
            d[k]=v
        return d
    def invalid(x): raise ValueError('non-finite JSON value: '+x)
    def finite_float(x):
        value=float(x)
        if not math.isfinite(value):invalid(x)
        return value
    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid, parse_float=finite_float)


def load(path):
    return strict_json(Path(path).read_text(encoding='utf-8'))


def text_hints(root,path,options):
    return [finding(x['rule'],path,x['excerpt'] or 'Empty text', 'warning',x['line'],'Inspect in context; do not rewrite valid quoted text or intentional style.') for x in scan_text(inside(root,path))['findings']]


def plain_text(root,path,options):
    raw=inside(root,path).read_bytes(); out=[]
    text=raw.decode('utf-8')
    if not text.strip(): return [finding('empty-text',path,'No substantive text content')]
    if options.get('require_final_newline',False) and not raw.endswith(b'\n'):
        out.append(finding('missing-final-newline',path,'Explicit project policy requires a final newline.',remediation='Append one newline to the plain-text file.'))
    return out


def python_syntax(root,path,options):
    p=inside(root,path)
    try: compile(p.read_bytes(),path,'exec',dont_inherit=True)
    except (SyntaxError,ValueError) as e: return [finding('python-syntax',path,str(e),location=getattr(e,'lineno',''))]
    return []


def node_environment():
    """Do not let inherited Node preload/debug flags execute modules during parsing."""
    return {k:v for k,v in os.environ.items() if not k.upper().startswith('NODE_')}


def javascript_syntax(root,path,options):
    """Parse trusted local source in an empty directory; never execute the program.

    .mjs and .cjs choose their explicit grammar. For .js, acceptance by either
    grammar is only a syntax result; actual package mode stays unverified.
    Node's --check syntax mode and --input-type operate on stdin, so no project
    package.json, require hooks, loaders, or imported modules are loaded.
    """
    tool=shutil.which('node')
    if not tool:raise RuntimeError('Node.js unavailable; JavaScript syntax was not tested')
    p=inside(root,path)
    if p.stat().st_size>8*1024*1024:raise ValueError('JavaScript exceeds 8 MiB syntax inspection limit')
    source=p.read_bytes();source.decode('utf-8')
    suffix=p.suffix.lower()
    modes=['module'] if suffix=='.mjs' else ['commonjs'] if suffix=='.cjs' else ['commonjs','module']
    errors=[]
    with tempfile.TemporaryDirectory(prefix='slopward-js-') as temp:
        for mode in modes:
            cp=subprocess.run([tool,'--check','--input-type='+mode],input=source,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=temp,
                              env=node_environment(),timeout=10)
            if cp.returncode==0:return []
            message=cp.stderr.decode('utf-8',errors='replace')
            if cp.returncode!=1 or 'SyntaxError' not in message:
                raise RuntimeError('Node syntax check unavailable or failed: '+message[:600])
            errors.append(mode+': '+message[:900])
    return [finding('javascript-syntax',path,'\n'.join(errors),
                    remediation='Correct the syntax for the intended JavaScript module type, then run actual behavior tests separately.')]


def json_syntax(root,path,options):
    try: load(inside(root,path))
    except ValueError as e: return [finding('invalid-json',path,str(e),location=getattr(e,'lineno',''))]
    return []


def positive_number(v):
    return type(v) in (int,float) and math.isfinite(v) and v>0


def media_preflight(root,path,options):
    """Contract preflight for explicit media manifests, not visual inspection of source scenes."""
    m=load(inside(root,path)); out=[]; known=set(options['bound_paths']); kind=options['profile']
    def bad(code,msg,loc=''): out.append(finding(code,path,msg,location=loc))
    def need_file(p,label):
        if not isinstance(p,str) or p not in known or p==path:
            bad('unbound-file',f'{label}: not an explicitly bound input: {p}');return None
        try:
            f=inside(root,p)
            if not f.is_file() or f.stat().st_size==0: raise ValueError('missing or empty')
            return f
        except (OSError,ValueError) as e: bad('missing-file',f'{label}: {e}');return None
    def rows(key):
        v=m.get(key)
        if not isinstance(v,list) or not v or any(not isinstance(x,dict) for x in v):
            bad('manifest-schema',key+' must contain nonempty object records');return []
        return v
    if not isinstance(m,dict) or m.get('schema')!=1 or m.get('profile')!=kind:
        return [finding('manifest-schema',path,'Expected schema 1 and matching media profile')]
    fps=m.get('fps');duration=m.get('duration_frames')
    if not positive_number(fps) or type(duration)!=int or duration<=0: bad('invalid-timeline','Positive FPS and integer duration_frames required')
    shots=rows('shots'); cursor=0; seen=set(); claim_ids=set(); used_claims=set()
    for s in shots:
        sid=s.get('id');start=s.get('start');end=s.get('end')
        if not isinstance(sid,str) or not sid.strip() or sid in seen: bad('invalid-shot-id','Shot IDs must be unique, nonempty strings')
        else: seen.add(sid)
        if type(start)!=int or type(end)!=int or start!=cursor or end<=start:
            bad('shot-timeline','Shots must cover a continuous half-open frame range, in order, without overlaps.',sid)
        if type(end)==int:cursor=end
        if not isinstance(s.get('purpose'),str) or not s['purpose'].strip():bad('missing-shot-purpose','Every shot needs a narrative or evidence purpose.',sid)
    if cursor!=duration:bad('shot-timeline','Last shot must end at duration_frames')
    if kind=='asset-media':
        approval=need_file(m.get('approved_catalog'),'Approved asset manifest')
        approved={}
        if approval:
            try:
                cat=load(approval)
                if not isinstance(cat,dict) or cat.get('schema')!=1 or cat.get('revision')!=m.get('catalog_revision') or not isinstance(cat.get('revision'),str) or not cat['revision'].strip():bad('catalog-revision','Declared revision differs from approved catalog or is missing')
                else:
                    for a in cat.get('assets',[]):
                        state=a['state']
                        if state in approved:bad('duplicate-asset-state',str(state))
                        approved[state]=a
            except (ValueError,TypeError,KeyError,AttributeError):bad('manifest-schema','Invalid approved catalog')
        assets=rows('assets');ids=set()
        for a in assets:
            state=a.get('state'); file=a.get('file'); p=need_file(file,'Scene asset')
            if not isinstance(state,str) or not state.strip():bad('manifest-schema','Asset state must be nonempty string');continue
            if state in ids:bad('duplicate-asset-state',state)
            ids.add(state); entry=approved.get(state,{})
            if entry.get('status')!='approved' or not p or entry.get('sha256')!=sha(p):bad('unapproved-asset',f'{state}: missing approval or content hash mismatch')
        for s in shots:
            refs=s.get('asset_states')
            if not isinstance(refs,list) or not refs or any(not isinstance(x,str) or x not in ids for x in refs):bad('unknown-shot-asset','Shot references absent or unlisted asset states.',s.get('id',''))
    elif kind=='evidence-media':
        width,height=m.get('width'),m.get('height')
        if type(width)!=int or type(height)!=int or width<=0 or height<=0:
            bad('manifest-schema','Positive integer canvas dimensions required.')
        aspect=m.get('expected_aspect')
        if aspect is not None:
            if not isinstance(aspect,list) or len(aspect)!=2 or any(type(x)!=int or x<=0 for x in aspect):
                bad('manifest-schema','expected_aspect must contain two positive integers.')
            elif type(width)==int and type(height)==int and width>0 and height>0 and width*aspect[1]!=height*aspect[0]:
                bad('wrong-aspect','Manifest dimensions differ from the explicitly requested aspect ratio.')
        for c in rows('claims'):
            cid=c.get('id')
            if not isinstance(cid,str) or not cid.strip() or cid in claim_ids:bad('invalid-claim-id','Claim IDs must be unique and nonempty.');continue
            claim_ids.add(cid)
            if not isinstance(c.get('statement'),str) or not c['statement'].strip():bad('missing-claim','Claim statement required.',cid)
            if not isinstance(c.get('source_locator'),str) or not c['source_locator'].strip():bad('missing-source-locator','Source page, section or exact locator required.',cid)
            need_file(c.get('source_file'),'Claim source '+cid)
        for s in shots:
            sid=s.get('id','');refs=s.get('claims',[])
            if not isinstance(refs,list) or not refs or any(not isinstance(c,str) or c not in claim_ids for c in refs):bad('unknown-shot-claim','Every shot must reference listed claims.',sid)
            else:used_claims.update(refs)
            zoom=s.get('evidence_zoom')
            if zoom is not None:
                if not isinstance(zoom,dict) or any(not isinstance(zoom.get(k),str) or not zoom[k].strip() for k in ('subject','evidence','from_scale','to_scale')):bad('broken-evidence-zoom','Zoom needs visible subject, specific evidence and both scales.',sid)
        if claim_ids-used_claims:bad('unvisualized-claim','Claims without any linked shot: '+', '.join(sorted(claim_ids-used_claims)))
    return out


def media_metadata(root,path,options):
    if not shutil.which('ffprobe'):raise RuntimeError('ffprobe unavailable')
    p=inside(root,path)
    r=probe_media(p, options.get('width'),options.get('height'),options.get('require_audio',False))
    out=[finding('media-metadata',path,x) for x in r['problems']]
    if options.get('media_manifest') and r['video']:
        m=load(inside(root,options['media_manifest']));v=r['video'][0]
        if positive_number(m.get('fps')) and type(m.get('duration_frames'))==int and m['duration_frames']>0:
            fps=float(m['fps']);expected=m['duration_frames']/fps
            try:
                actual=float(Fraction(v['avg_frame_rate']));duration=float(v.get('duration') or r['duration'])
                if abs(actual-fps)>0.01:out.append(finding('wrong-fps',path,f'Encoded FPS {actual} differs from manifest {fps}'))
                if abs(duration-expected)>1/fps+0.02:out.append(finding('wrong-duration',path,f'Encoded duration {duration} differs from manifest {expected}'))
            except (ValueError,TypeError,ZeroDivisionError):out.append(finding('media-metadata',path,'Cannot establish FPS/duration from stream'))
        if m.get('profile')=='evidence-media' and (v.get('width'),v.get('height'))!=(m.get('width'),m.get('height')):out.append(finding('wrong-dimensions',path,'Encoded canvas differs from media manifest'))
    return out


def media_decode(root,path,options):
    """Decode all mapped A/V streams, no output files; optional expensive final-stage check."""
    tool=shutil.which('ffmpeg')
    if not tool:raise RuntimeError('ffmpeg unavailable')
    cp=subprocess.run([tool,'-nostdin','-hide_banner','-v','error','-xerror','-protocol_whitelist','file,pipe','-i',str(inside(root,path)),'-map','0:v?','-map','0:a?','-f','null','-'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=options.get('decode_timeout',120))
    return [] if cp.returncode==0 else [finding('media-decode',path,cp.stderr.decode(errors='replace')[-700:] or f'FFmpeg exit {cp.returncode}')]


ADAPTERS={
 'text-hints':text_hints,'plain-text':plain_text,'python-syntax':python_syntax,'json-syntax':json_syntax,
 'media-preflight':media_preflight,'media-metadata':media_metadata,'media-decode':media_decode,
}


def png_structure(root,path,options):
    import struct,zlib
    p=inside(root,path);limit=64*1024*1024
    if p.stat().st_size>limit:raise ValueError('PNG exceeds structural check size limit')
    data=p.read_bytes()
    def invalid(msg):return [finding('png-structure',path,msg)]
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):return invalid('Invalid PNG signature')
    pos=8;first=True;idat=False;end=False;dimensions=None
    while pos<len(data):
        if pos+12>len(data):return invalid('Truncated chunk')
        n,typ=struct.unpack('>I4s',data[pos:pos+8]);tail=pos+12+n
        if tail>len(data):return invalid('Truncated chunk payload')
        chunk=data[pos+8:pos+8+n];crc=struct.unpack('>I',data[pos+8+n:tail])[0]
        if zlib.crc32(typ+chunk)&0xffffffff!=crc:return invalid('Chunk checksum mismatch')
        if first:
            if typ!=b'IHDR' or n!=13:return invalid('Missing valid IHDR')
            w,h=struct.unpack('>II',chunk[:8]);dimensions=(w,h)
            if not w or not h:return invalid('Zero image dimension')
            first=False
        if typ==b'IDAT':idat=True
        if typ==b'IEND':
            if n or tail!=len(data):return invalid('Invalid IEND or trailing bytes')
            end=True;break
        pos=tail
    if not (idat and end and dimensions):return invalid('Missing IDAT or IEND')
    return []


def wav_structure(root,path,options):
    import wave
    try:
        with wave.open(str(inside(root,path)),'rb') as f:
            expected=f.getnframes()*f.getnchannels()*f.getsampwidth()
            if expected<=0 or f.getframerate()<=0:return [finding('wav-structure',path,'Empty or invalid audio metadata')]
            if expected>128*1024*1024:raise ValueError('WAV exceeds sample inspection limit')
            actual=0
            while True:
                b=f.readframes(8192)
                if not b:break
                actual+=len(b)
            if actual!=expected:return [finding('wav-structure',path,'Truncated PCM audio payload')]
    except (wave.Error,EOFError) as e:return [finding('wav-structure',path,str(e))]
    return []


def office_container(root,path,options):
    import zipfile
    p=inside(root,path);entry={'.docx':'word/document.xml','.pptx':'ppt/presentation.xml','.xlsx':'xl/workbook.xml'}[p.suffix.lower()]
    try:
        with zipfile.ZipFile(p) as z:
            files=z.infolist();names=[x.filename for x in files]
            if len(files)>10000 or sum(x.file_size for x in files)>256*1024*1024:raise ValueError('Office package exceeds integrity inspection limit')
            if len(names)!=len(set(names)) or entry not in names or '[Content_Types].xml' not in names:return [finding('office-container',path,'Missing required package part or duplicate entry')]
            corrupt=z.testzip()
            if corrupt:return [finding('office-container',path,'Corrupt archive member: '+corrupt)]
    except (zipfile.BadZipFile,RuntimeError) as e:return [finding('office-container',path,str(e))]
    return []

ADAPTERS.update({'png-structure':png_structure,'wav-structure':wav_structure,'office-container':office_container,'javascript-syntax':javascript_syntax})
