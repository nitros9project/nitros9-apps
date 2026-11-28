#!/usr/bin/env python3
"""Drive real more prompts through man and check formatter terminal restoration."""
import argparse,hashlib,json,os,select,shutil,subprocess,time,tty
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for n in ('boot','firmware','emulator','os9','modules','launcher'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();out=a.modules.resolve()/'terminal';out.mkdir(exist_ok=True);(out/'result.json').unlink(missing_ok=True)
disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args,check=True):return subprocess.run([str(a.os9.resolve()),*map(str,args)],check=check,capture_output=True)
def put(path,data):
 f=out/'upload';f.write_bytes(data);tool('copy','-r',f,str(disk)+','+path)
for d in ('text','text/help','text/docs'):
 if tool('dir',str(disk)+','+d,check=False).returncode:tool('makdir',str(disk)+','+d)
for name,path in [('man',a.modules/'man'),('mroff',a.modules/'mroff'),('mrexec',a.launcher)]:
 tool('copy','-r',path,str(disk)+',CMDS/'+name);tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+name)
page=b''.join(('LINE%03d\r'%n).encode() for n in range(1,71));put('text/help/mrpage',page)
put('text/docs/mrformat.mdoc',b'.m1 0\r.m2 0\r.m3 0\r.m4 0\r.pl 100\r.nf\r'+page)
put('raw.txt',b'.m1 0\r.m2 0\r.m3 0\r.m4 0\r.pl 4\r.nf\r.bs 0\r.bs 0\rRAW\r.bs 1\rRESTORED\r')
put('startup',b'chx /dd/cmds\rmrexec man mrpage\recho QUITDONE\rmrexec man mrpage\recho FULLDONE\rmrexec man mrformat\recho FORMATDONE\rmrexec mroff /dd/raw.txt\recho MRDONE\r');tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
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
 end=time.monotonic()+15
 while token not in raw[start:] and time.monotonic()<end:drain()
 assert token in raw[start:],(token,raw[-1000:])
def send(data):os.write(fd,data);drain(.1)
def gate(start=0):wait(b'MRGATE',start);send(b'g')
def finish(marker):
 start=len(raw);pos=start;gate(start-30);count=0;end=time.monotonic()+20
 while marker not in raw[pos:] and time.monotonic()<end:
  drain();n=raw[pos:].count(b'--More--')
  while count<n:send(b' ');count+=1
 assert marker in raw[pos:] and b'LINE070' in raw[pos:],raw[-1200:]
 return count
try:
 end=time.monotonic()+5
 while not link.exists() and time.monotonic()<end:time.sleep(.01)
 fd=os.open(link,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);tty.setraw(fd)
 gate();wait(b'--More--');start=len(raw);send(b'\r');wait(b'--More--',start);start=len(raw);send(b' ');wait(b'--More--',start);send(b'q');wait(b'QUITDONE');assert b'LINE070' not in raw
 full=finish(b'FULLDONE');formatted=finish(b'FORMATDONE');start=len(raw);gate(start-30);wait(b'MRDONE',start)
 assert b'RAW\r\n' in raw[start:] and raw.count(b'MRRESTORE PASS')==4 and b'MRRESTORE FAIL' not in raw,raw[-1200:]
finally:
 if proc.poll() is None:proc.terminate()
 proc.wait(timeout=10);log.close()
 if fd is not None:os.close(fd)
 (out/'serial.bin').write_bytes(raw)
r={'passed':True,'modules':{n:hashlib.sha256((a.modules/n).read_bytes()).hexdigest() for n in ('man','mroff')},'checks':['pager Enter','pager Space','pager quit','complete plain page','formatted page through shell pipeline','raw CR/LF output and repeated mode toggles','four stdout option restorations'],'plain_prompts':full,'formatted_prompts':formatted}
(out/'result.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS:',a.modules,r['checks'])
