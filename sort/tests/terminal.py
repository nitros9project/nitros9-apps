#!/usr/bin/env python3
"""Verify SCF line output and cleanup after an explicit OS-9 interrupt."""
import argparse,hashlib,json,os,re,select,shutil,subprocess,time,tty
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for n in ('boot','firmware','emulator','os9','module','launcher'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();out=a.module.resolve().parent/'terminal';out.mkdir(exist_ok=True);(out/'result.json').unlink(missing_ok=True)
disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args,check=True):return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=check)
def put(path,data):
 f=out/'upload';f.write_bytes(data);tool('copy','-r',f,str(disk)+','+path)
if tool('dir',str(disk)+',tmp',check=False).returncode:tool('makdir',str(disk)+',tmp')
for name,path in [('sort',a.module),('sortwatch',a.launcher)]:
 tool('copy','-r',path,str(disk)+',CMDS/'+name);tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+name)
put('small',b'beta\ralpha\r');large=b''.join(('%05d:'%((i*37)%10000)).encode()+b'x'*70+b'\r' for i in range(10000));put('large',large)
put('startup',b'chx /dd/cmds\rsortwatch\recho NORMALDONE\rsortwatch abort\recho SORTDONE\r');tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
link=out/'console.pty';link.unlink(missing_ok=True);fram=out/'state.fram';fram.unlink(missing_ok=True);raw=bytearray();fd=None
log=(out/'emulator.log').open('wb');proc=subprocess.Popen([str(a.emulator.resolve()),'--timeout=4000000000','--console-pty='+str(link),'-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
def drain(seconds=.03):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  if select.select([fd],[],[],.005)[0]:
   try:raw.extend(os.read(fd,65536))
   except BlockingIOError:pass
  if proc.poll() is not None:raise AssertionError('Emulator exited')
def wait(token,start=0):
 end=time.monotonic()+20
 while token not in raw[start:] and time.monotonic()<end:drain()
 assert token in raw[start:],(token,raw[-1400:])
def send(data):os.write(fd,data);drain(.05)
try:
 end=time.monotonic()+5
 while not link.exists() and time.monotonic()<end:time.sleep(.01)
 fd=os.open(link,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);tty.setraw(fd)
 wait(b'SORTGATE');send(b'g');wait(b'NORMALDONE');assert b'alpha\r\nbeta\r\n' in raw,raw[-600:]
 start=len(raw);wait(b'SORTGATE',start-30);send(b'g');wait(b'written as run 1',start-30);send(b'x');wait(b'SORTDONE',start-30)
 assert b'interrupted (signal 3)' in raw[start-30:] and raw.count(b'SORTRESTORE PASS')==2,raw[-1200:]
finally:
 if proc.poll() is None:proc.terminate()
 proc.wait(timeout=10);log.close()
 if fd is not None:os.close(fd)
 (out/'serial.bin').write_bytes(raw)
listing=tool('dir',str(disk)+',tmp').stdout;assert not re.search(rb'\bsort\d+\.\d+\b',listing),listing
f=out/'source';f.unlink(missing_ok=True);tool('copy','-r',str(disk)+',large',f);assert f.read_bytes()==large
r={'passed':True,'module_sha256':hashlib.sha256(a.module.read_bytes()).hexdigest(),'checks':['SCF CR/LF line output','interrupt after a completed temporary run','native exit status 3','all temporary files removed','input unchanged','two stdout option checks']}
(out/'result.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS:',a.module,r['checks'])
