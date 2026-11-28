#!/usr/bin/env python3
"""Run isolated UUCPbb startup, mailbox and news-capacity checks on NitrOS-9."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

p=argparse.ArgumentParser(description=__doc__)
for name in ('boot','firmware','emulator','os9','modules'):
    p.add_argument('--'+name,type=Path,required=True)
p.add_argument('--seconds',type=int,default=15)
p.add_argument('--case')
a=p.parse_args()
root=a.modules.resolve();out=root/'uucp-workflows';out.mkdir(exist_ok=True)
(out/'results.json').unlink(missing_ok=True)
repo=Path(__file__).resolve().parents[3]
config=repo/'uucpbb/sample_config'

def norm(data):return data.replace(b'\r\n',b'\n').replace(b'\r',b'\n')
def text(value):return value.replace('\n','\r').encode('ascii')
def module(name):
    common=root/name/name
    if common.is_file():return common
    if (root/name).is_file():return root/name
    raise FileNotFoundError('Missing module: '+name)

basefiles={
 'SYS/profile':text('HOME=/dd/user\nTERM=coco3\nMAIL=/dd/uucp/spool/mail\nLOGDIR=/dd/log\n'),
 'SYS/password':text('tester,,0,128,/dd/cmds,/dd/user/tester,shell\n'),
 'SYS/UUCP/Systems':b'',
 'SYS/UUCP/active':b'',
}
for name in ('Parameters','Devices','Dialers'):
    basefiles['SYS/UUCP/'+name]=text((config/name).read_text())
mail=text('From: sender@example.test\nTo: tester\nSubject: Native mailbox fixture\nDate: Thu, 26 Nov 2026 15:31:40 -0600\nMessage-ID: <native-fixture@example.test>\n\nPreserve this message.\n')
mailpath='UUCP/SPOOL/MAIL/tester/m261128010203'
groups=['test.g%02d'%i for i in range(50)]
newsrc=text(''.join(name+'! 1-0\n' for name in groups))
cases=[
 ('uucico-help','uucico -? >output',{},[b'usage: uucico'],{}),
 ('mailx-help','mailx -? >output',{},[b'mailx v2.1',b'read mail'],{}),
 ('readnews-help','readnews -? >output',{},[b'Usage: readnews'],{}),
 ('mail-empty','mailx >output',{},[b'no mail waiting'],{}),
 ('mail-count','mailx -c >output',{mailpath:mail},[b'1 message'],{mailpath:mail}),
 ('mail-read','mailx </term',{mailpath:mail},[b'Preserve this message.'],{mailpath:mail}),
 ('news-empty','readnews </term >output',{},[],{'USER/tester/UUCP/newsrc':b''}),
 ('news-small','readnews </term >output',{'SYS/UUCP/active':text('test.g00 1 0\ntest.g01 1 0\n'),'USER/tester/UUCP/newsrc':text('test.g00! 1-0\ntest.g01! 1-0\n')},[],{'USER/tester/UUCP/newsrc':text('test.g00! 1-0\ntest.g01! 1-0\n')}),
 ('news-capacity','readnews </term >output',{
     'SYS/UUCP/active':text(''.join('test.g%02d 1 0\n'%i for i in range(51))),
     'USER/tester/UUCP/newsrc':newsrc},[],{'USER/tester/UUCP/newsrc':newsrc}),
 ('uucico-reject-peers','uucico -u absent1 absent2 absent3 absent4 absent5 >output',{},[],{}),
]
results=[]
for name,command,files,needles,expected in cases:
    if a.case and name!=a.case:continue
    folder=out/name;folder.mkdir(exist_ok=True);disk=folder/'test.dsk';shutil.copyfile(a.boot,disk)
    def tool(*args,check=True):
        return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=check)
    def put(path,data):
        upload=folder/'upload';upload.write_bytes(data);tool('copy','-r',upload,str(disk)+','+path)
    dirs=['VBTEST','VBTEST/CMDS','SYS/UUCP','TMP','LOG','UUCP','UUCP/SPOOL',
          'UUCP/SPOOL/MAIL','UUCP/SPOOL/NEWS','UUCP/SPOOL/UUCP','UUCP/SPOOL/UUCPPUBLIC',
          'USER','USER/tester','USER/tester/UUCP','UUCP/SPOOL/MAIL/tester']
    for d in dirs:
        if tool('dir',str(disk)+','+d,check=False).returncode:tool('makdir',str(disk)+','+d)
    rename=folder/'rename';tool('copy','-r',str(a.boot.resolve())+',CMDS/rename',rename)
    tool('copy','-r',rename,str(disk)+',VBTEST/CMDS/rename')
    tool('attr','-q','-e','-pe','-pr',str(disk)+',VBTEST/CMDS/rename')
    for target in ('uucico','mailx','readnews'):
        tool('copy','-r',module(target),str(disk)+',VBTEST/CMDS/'+target)
        tool('attr','-q','-e','-pe','-pr',str(disk)+',VBTEST/CMDS/'+target)
    for path,data in {**basefiles,**files}.items():put(path,data)
    commands=['chx /dd/vbtest/cmds','chd /dd/vbtest','echo UUCPSTART',command,'echo UUCPDONE']
    put('startup',text('\n'.join(commands)+'\n'))
    tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
    fram=folder/'state.fram';fram.unlink(missing_ok=True);log=folder/'console.log'
    with log.open('wb') as stream:
        proc=subprocess.Popen([str(a.emulator.resolve()),*(['--input='+('\rq\r' if name=='mail-read' else 'q'),'--input-first=10000000','--input-step=2000000'] if name.startswith('news-') or name=='mail-read' else []),'--timeout=1000000000','-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        try:
            deadline=time.monotonic()+a.seconds
            while proc.poll() is None and time.monotonic()<deadline:
                if b'UUCPDONE\n' in norm(log.read_bytes()):break
                time.sleep(.05)
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=10)
    console=norm(log.read_bytes());f=folder/'output';f.unlink(missing_ok=True)
    found=tool('copy','-r',str(disk)+',VBTEST/output',f,check=False).returncode==0
    actual=f.read_bytes() if found else b''
    combined=console+norm(actual)
    good=b'UUCPDONE\n' in console and (found or name=='mail-read') and b'Error #' not in console
    good=good and all(needle in combined for needle in needles)
    for i,(path,data) in enumerate(expected.items()):
        f=folder/('expected-'+str(i));f.unlink(missing_ok=True)
        got=tool('copy','-r',str(disk)+','+path,f,check=False).returncode==0
        good=good and got and norm(f.read_bytes())==norm(data)
    result={'case':name,'passed':bool(good),'command':command,'console':console.decode('latin1'),'stdout_hex':actual.hex()}
    results.append(result);print(name,'PASS' if good else 'FAIL',flush=True)
(out/'results.json').write_text(json.dumps({'boot_sha256':hashlib.sha256(a.boot.read_bytes()).hexdigest(),'modules':{n:hashlib.sha256(module(n).read_bytes()).hexdigest() for n in ('uucico','mailx','readnews')},'cases':results},indent=2)+'\n')
raise SystemExit(0 if all(c['passed'] for c in results) else 1)
