#!/usr/bin/env python3
"""Exercise ed interactively, including SIGINT/longjmp and saved file bytes."""
import argparse,hashlib,json,os,re,select,shutil,subprocess,time,tty
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for n in ('boot','firmware','emulator','os9','module','launcher'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();out=a.module.resolve().parent/'terminal';out.mkdir(exist_ok=True);(out/'result.json').unlink(missing_ok=True)
disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args):return subprocess.run([str(a.os9.resolve()),*map(str,args)],check=True,capture_output=True)
def put(path,data):
 f=out/'upload';f.write_bytes(data);tool('copy','-r',f,str(disk)+','+path)
for name,path in [('ed',a.module),('edexec',a.launcher)]:
 tool('copy','-r',path,str(disk)+',CMDS/'+name);tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+name)
put('startup',b'chx /dd/cmds\redexec ed -\recho SAVEDONE\redexec ed -\recho QUITDONE\redexec ed - /dd/saved\recho EDDONE\r');tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
link=out/'console.pty';link.unlink(missing_ok=True);fram=out/'state.fram';fram.unlink(missing_ok=True);raw=bytearray();fd=None
log=(out/'emulator.log').open('wb');proc=subprocess.Popen([str(a.emulator.resolve()),'--timeout=2000000000','--console-pty='+str(link),'-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
def drain(seconds=.05):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  if select.select([fd],[],[],.01)[0]:
   try:raw.extend(os.read(fd,65536))
   except BlockingIOError:pass
  if proc.poll() is not None:raise AssertionError('Emulator exited')
def wait(token,start=0):
 end=time.monotonic()+12
 while token not in raw[start:] and time.monotonic()<end:drain()
 assert token in raw[start:],(token,raw[-1400:])
def send(data):
 for i in range(0,len(data),8):os.write(fd,data[i:i+8]);drain(.03)
 drain(.15)
def gate(start=0):
 wait(b'EDGATE ',start);drain(.1);m=re.search(rb'EDGATE (\d+)\r',raw[start:]);assert m
 send(b'g');return int(m[1])
try:
 end=time.monotonic()+5
 while not link.exists() and time.monotonic()<end:time.sleep(.01)
 fd=os.open(link,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);tty.setraw(fd)
 gate();send(b'a\ralpha\rbeta\r.\r1,$p\r');start=len(raw);send(b'999p\r');wait(b'?\r',start)
 send(b'1s/alpha/ALPHA/\rw /dd/saved\rE /dd/saved\r1,$p\rq\r');wait(b'SAVEDONE');start=len(raw)
 gate(start-30);send(b'a\rdiscarded\r.\r');start=len(raw);send(b'q\r');wait(b'?\r',start);send(b'Q\r');wait(b'QUITDONE');start=len(raw)
 intr=gate(start-30);assert intr
 # Wait for ed to read a command before signalling its foreground process.
 start=len(raw);send(b'1p\r');wait(b'ALPHA\r',start)
 for _ in range(2):
  start=len(raw);send(bytes([intr]));wait(b'?\r',start);start=len(raw);send(b'1p\r');wait(b'ALPHA\r',start)
 send(b'q\r');wait(b'EDDONE');assert raw.count(b'EDRESTORE PASS')==3 and b'EDRESTORE FAIL' not in raw,raw[-1400:]
finally:
 if proc.poll() is None:proc.terminate()
 proc.wait(timeout=10);log.close()
 if fd is not None:os.close(fd)
 (out/'serial.bin').write_bytes(raw)
f=out/'saved';f.unlink(missing_ok=True);tool('copy','-r',str(disk)+',saved',f);assert f.read_bytes()==b'ALPHA\rbeta\r'
r={'passed':True,'module_sha256':hashlib.sha256(a.module.read_bytes()).hexdigest(),'interrupts':2,'checks':['interactive append/print','invalid address recovery','save/reopen','dirty quit warning','forced quit','two SIGINT/longjmp recoveries','exact saved bytes','three terminal option restorations']}
(out/'result.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS:',a.module,r['checks'])
