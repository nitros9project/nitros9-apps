#!/usr/bin/env python3
"""Run the ed command and file fixtures against one compiler's modules."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
p=argparse.ArgumentParser(description=__doc__)
for n in ('boot','firmware','emulator','os9','modules'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();out=a.modules.resolve()/'cli';out.mkdir(exist_ok=True);(out/'results.json').unlink(missing_ok=True)
disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args,check=True):return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=check)
def put(path,data):
    f=out/'upload';f.write_bytes(data);tool('copy','-r',f,str(disk)+','+path)
def fixture(value):
    if isinstance(value,dict):
        if 'hex' in value:return bytes.fromhex(value['hex'])
        value=value['text']
    return value.replace('\n','\r').encode('ascii')
def norm(value):return value.replace(b'\r\n',b'\n').replace(b'\r',b'\n')
for app in ('ed',):
    tool('copy','-r',a.modules/app,str(disk)+',CMDS/'+app);tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+app)
repo=Path(__file__).resolve().parents[2]
cases=json.loads(Path(__file__).with_name('cases.json').read_text())
if tool('dir',str(disk)+',EDTEST',check=False).returncode:tool('makdir',str(disk)+',EDTEST')
commands=['chx /dd/cmds'];checks=[]
for i,c in enumerate(cases):
    folder='EDTEST/case'+str(i);tool('makdir',str(disk)+','+folder);commands+=['chd /dd/'+folder,'echo EDCASE'+str(i)]
    replacements={};expected=[]
    for kind in ('files','output_files'):
        for token,value in c.get(kind,{}).items():
            name=value.get('path',token.lower()) if isinstance(value,dict) else token.lower();replacements['@'+token+'@']=name
            if kind=='files':put(folder+'/'+name,fixture(value))
            else:expected.append((folder+'/'+name,fixture(value)))
    text=c['input']
    for token,value in replacements.items():text=text.replace(token,value)
    put(folder+'/input',fixture(text));args=[replacements.get(s,s) for s in c['args']]
    commands.append(' '.join([c['app'],*args])+' <input >output')
    checks.append((c,folder,expected))
put('startup',fixture('\n'.join(commands+['echo EDDONE'])+'\n'));tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
fram=out/'state.fram';fram.unlink(missing_ok=True);log=out/'console.log'
with log.open('wb') as stream:
    proc=subprocess.Popen([str(a.emulator.resolve()),'--timeout=4000000000','-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+60
        while proc.poll() is None and time.monotonic()<deadline:
            if b'EDDONE\n' in norm(log.read_bytes()):break
            time.sleep(.05)
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait(timeout=10)
complete=b'EDDONE\n' in norm(log.read_bytes());results=[]
for i,(c,folder,expected) in enumerate(checks):
    f=out/('output'+str(i));f.unlink(missing_ok=True);found=tool('copy','-r',str(disk)+','+folder+'/output',f,check=False).returncode==0
    output=None
    good=complete and found
    if found:
        output=f.read_bytes()
        actual=norm(output)
        good=good and all(v.encode() in actual for v in c.get('output_contains',[]))
        if 'output' in c:good=good and output==fixture(c['output'])
    saved=[]
    for j,(path,wanted) in enumerate(expected):
        f=out/('file'+str(i)+'-'+str(j));f.unlink(missing_ok=True);found=tool('copy','-r',str(disk)+','+path,f,check=False).returncode==0
        good=good and found and f.read_bytes()==wanted
        if found:saved.append({'path':path,'bytes':len(f.read_bytes()),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
    r={'case':c['app']+'/'+c['id'],'passed':bool(good),'output_sha256':hashlib.sha256(output).hexdigest() if output is not None else None,'saved_files':saved};results.append(r);print(r['case'],'PASS' if good else 'FAIL',flush=True)
(out/'results.json').write_text(json.dumps({'complete':complete,'modules':{n:hashlib.sha256((a.modules/n).read_bytes()).hexdigest() for n in ('ed',)},'cases':results},indent=2)+'\n')
raise SystemExit(0 if complete and all(r['passed'] for r in results) else 1)
