#!/usr/bin/env python3
"""Check sort output, exit status, merge evidence and temporary-file cleanup."""
import argparse,hashlib,json,re,shutil,subprocess,time
from pathlib import Path
from cases import cases
p=argparse.ArgumentParser(description=__doc__)
for n in ('boot','firmware','emulator','os9','module','launcher'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();out=a.module.resolve().parent/'runtime';out.mkdir(exist_ok=True);(out/'results.json').unlink(missing_ok=True)
disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args,check=True):return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=check)
def mkdir(path):
 if tool('dir',str(disk)+','+path,check=False).returncode:tool('makdir',str(disk)+','+path)
def put(path,data):
 f=out/'upload';f.write_bytes(data);tool('copy','-r',f,str(disk)+','+path)
def get(path):
 f=out/'download';f.unlink(missing_ok=True);r=tool('copy','-r',str(disk)+','+path,f,check=False)
 return f.read_bytes() if r.returncode==0 else None
for n,path in [('sort',a.module),('sortexec',a.launcher)]:
 tool('copy','-r',path,str(disk)+',CMDS/'+n);tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+n)
mkdir('SORTTEST');cs=cases();commands=['chx /dd/cmds']
for i,c in enumerate(cs):
 d='SORTTEST/c'+str(i);mkdir(d);mkdir(d+'/tmp');put(d+'/input',c['input'])
 for name,data in c['files'].items():put(d+'/'+name,data)
 commands+=['chd /dd/'+d,'echo SORTCASE'+str(i),'sortexec status sort '+ ' '.join(c['args'])+' <input >output']
commands+=['echo SORTDONE'];put('startup',('\r'.join(commands)+'\r').encode());tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
fram=out/'state.fram';fram.unlink(missing_ok=True);log=out/'console.log'
with log.open('wb') as stream:
 proc=subprocess.Popen([str(a.emulator.resolve()),'--timeout=16000000000','-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
 try:
  end=time.monotonic()+150
  while proc.poll() is None and time.monotonic()<end:
   if b'SORTDONE' in log.read_bytes():break
   time.sleep(.05)
 finally:
  if proc.poll() is None:proc.terminate()
  proc.wait(timeout=10)
complete=b'SORTDONE' in log.read_bytes();results=[]
for i,c in enumerate(cs):
 d='SORTTEST/c'+str(i);output=get(d+'/output');status=get(d+'/status');errors=get(d+'/status.err') or b'';saved=[]
 good=complete and output==c['expected'] and status is not None and int(status.strip())==c['status'] and all(s in errors for s in c['errors'])
 for name,wanted in c['saved'].items():
  data=get(d+'/'+name);good=good and data==wanted
  saved.append({'name':name,'sha256':hashlib.sha256(data).hexdigest() if data is not None else None})
 listings=b''.join(tool('dir',str(disk)+','+v).stdout for v in (d,d+'/tmp'))
 clean=re.search(rb'\bsort\d+\.\d+\b',listings) is None;good=good and clean
 r={'case':c['name'],'passed':bool(good),'status':int(status.strip()) if status is not None else None,'stdout_sha256':hashlib.sha256(output).hexdigest() if output is not None else None,'saved':saved,'temporary_files_removed':clean}
 results.append(r);print(c['name'],'PASS' if good else 'FAIL',r['status'],flush=True)
 (out/(c['name']+'.out')).write_bytes(output or b'');(out/(c['name']+'.err')).write_bytes(errors)
r={'complete':complete,'passed':complete and all(v['passed'] for v in results),'module_sha256':hashlib.sha256(a.module.read_bytes()).hexdigest(),'cases':results}
(out/'results.json').write_text(json.dumps(r,indent=2)+'\n');raise SystemExit(0 if r['passed'] else 1)
