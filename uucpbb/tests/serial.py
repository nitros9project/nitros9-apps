#!/usr/bin/env python3
"""Exercise UUCP g-protocol between two isolated NitrOS-9 guests over PTYs."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import selectors
import shutil
import subprocess
import time
import tty

p=argparse.ArgumentParser(description=__doc__)
for name in ('boot','firmware','emulator','os9','modules'):
    p.add_argument('--'+name,type=Path,required=True)
p.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[1]/'build/out/serial')
p.add_argument('--case',choices=('delivery','retry'),default='delivery')
p.add_argument('--seconds',type=int,default=60)
a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
repo=Path(__file__).resolve().parents[2]
live=out/'live.log'
def progress(message):
    with live.open('a') as stream:stream.write(message+'\n')
progress('=== Starting isolated UUCP session ===')
payload=bytes(range(256))*4+b'\0\r\nUUCP binary\xffend'
folder=out/a.case;folder.mkdir(exist_ok=True)
(folder/'results.json').unlink(missing_ok=True)
sel=selectors.DefaultSelector();peers=[];errors=[]
def wire_progress(peer,data):
    buffer=peer.setdefault('monitor',bytearray());buffer+=data
    while buffer:
        if buffer[0]!=16:
            del buffer[0];continue
        if len(buffer)<2:return
        kind=buffer[1]
        if kind in range(1,10):
            size=6 if kind==9 else 6+(1<<(kind+4))
            if len(buffer)<size:return
            control=buffer[4]
            if kind==9:
                if (control&56)==16:peer['rejects']=peer.get('rejects',0)+1
                names={8:'CLOSE',16:'REJECT',24:'SELECTIVE REJECT',32:'ACK',40:'INIT C',48:'INIT B',56:'INIT A'}
                message=names.get(control&56,'CONTROL')+' '+str(control&7)
            else:
                message='DATA seq='+str((control>>3)&7)+' ('+str(size-6)+' wire bytes)'
            progress(peer['folder'].name+': '+message)
            del buffer[:size]
        else:
            end=buffer.find(0)
            if end<0:return
            progress(peer['folder'].name+': '+buffer[1:end].decode('ascii',errors='replace'))
            del buffer[:end+1]

def tool(*args,check=True):
    return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=check)
def text(s):return s.replace('\n','\r').encode('ascii')
def module(name):
    path=a.modules/name/name
    if path.is_file():return path
    path=a.modules/name
    if path.is_file():return path
    raise FileNotFoundError("Missing module: "+name)
try:
    for name,remote,is_sender in [('alpha','beta',True),('beta','alpha',False)]:
        f=folder/name;f.mkdir(exist_ok=True);disk=f/'test.dsk';shutil.copyfile(a.boot,disk)
        def put(path,data):
            upload=f/'upload';upload.write_bytes(data);tool('copy','-r',upload,str(disk)+','+path)
        for d in ('VBTEST','VBTEST/CMDS','SYS/UUCP','TMP','LOG','UUCP','UUCP/SPOOL','UUCP/SPOOL/UUCP','UUCP/SPOOL/UUCP/'+remote,'UUCP/SPOOL/MAIL','UUCP/SPOOL/MAIL/tester','UUCP/SPOOL/NEWS','UUCP/SPOOL/UUCPPUBLIC','USER','USER/tester','USER/tester/UUCP'):
            if tool('dir',str(disk)+','+d,check=False).returncode:tool('makdir',str(disk)+','+d)
        for target in ('uucico','uucp','uuxqt','rmail','rnews','uuexec'):
            tool('copy','-r',module(target),str(disk)+',VBTEST/CMDS/'+target)
            tool('attr','-q','-e','-pe','-pr',str(disk)+',VBTEST/CMDS/'+target)
        for target in ('procs','rename'):
            target_file=f/target
            tool('copy','-r',str(a.boot.resolve())+',CMDS/'+target,target_file)
            tool('copy','-r',target_file,str(disk)+',VBTEST/CMDS/'+target)
            tool('attr','-q','-e','-pe','-pr',str(disk)+',VBTEST/CMDS/'+target)
        params=(repo/'uucpbb/sample_config/Parameters').read_text().replace('nodename = os9er','nodename = '+name).replace('errorsto = postmaster','errorsto = tester')
        put('SYS/UUCP/Parameters',text(params))
        put('SYS/profile',text('HOME=/dd/user/tester\nTERM=coco3\nMAIL=/dd/uucp/spool/mail\nLOGDIR=/dd/log\n'))
        put('SYS/password',text('tester,,0,128,/dd/vbtest/cmds,/dd/user/tester,shell\n'))
        put('SYS/UUCP/Systems',text(remote+' Any Direct 9600 none "" \\N\\c\n'))
        put('SYS/UUCP/Devices',text('Direct /term - 9600 direct\n'))
        put('SYS/UUCP/Dialers',text('direct "" "" "" "" ""\n'))
        put('VBTEST/payload.bin',payload if is_sender else payload[::-1])
        if is_sender:
            put('VBTEST/message',text('From tester Thu Nov 26 15:31:40 2026\nFrom: sender@alpha.UUCP\nTo: tester@beta.UUCP\nSubject: UUCP end-to-end fixture\n\nMail crossed the UUCP link.\n'))
        command='uuexec uucico -u -q -x5 -w1 -t1 '+remote if is_sender else 'uuexec uucico -u -q -x5 -w1 -r'
        queue='uuexec uucp /dd/vbtest/payload.bin '+remote+':received.bin\n'
        if is_sender:queue+='uuexec rmail /dd/vbtest/message '+remote+':tester\n'
        deliver='' if is_sender else 'uuxqt -x5 '+remote+'\n'
        put('startup',text('chx /dd/vbtest/cmds\nchd /dd/vbtest\n'+queue+'echo UREADY\n'+command+'\n'+deliver+'echo UUCPDONE\n'))
        tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
        fram=f/'state.fram';fram.unlink(missing_ok=True);link=f/'console.pty';link.unlink(missing_ok=True)
        log=(f/'emulator.log').open('wb')
        proc=subprocess.Popen([str(a.emulator.resolve()),'--timeout=2000000000','--console-pty='+str(link),'-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        peer=dict(folder=f,disk=disk,proc=proc,log=log,fd=None,raw=bytearray(),pending=bytearray(),ready=False,done=False,wire=False)
        peers.append(peer)
        deadline=time.monotonic()+5
        while not link.exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.01)
        if not link.exists():raise RuntimeError('Emulator did not create console PTY')
        fd=os.open(link,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);tty.setraw(fd);peer['fd']=fd
        sel.register(fd,selectors.EVENT_READ,len(peers)-1)
    released=False;slave_released=False;corrupted=False
    frame=bytearray();original_request=b''
    deadline=time.monotonic()+a.seconds
    while time.monotonic()<deadline and not all(x['done'] for x in peers) and not errors:
        for key,mask in sel.select(.01):
            peer=peers[key.data]
            try:data=os.read(peer['fd'],65536)
            except BlockingIOError:continue
            except OSError as error:errors.append(str(error));break
            if not data:continue
            if released and not slave_released and key.data==0 and b'\0' in data:
                os.write(peers[1]['fd'],b'g');slave_released=True
                progress('Master port ready; releasing slave introduction')
            peer['raw']+=data
            if not peer['ready']:
                at=peer['raw'].find(b'UGATE')
                if at<0:continue
                tail=peer['raw'][at+5:]
                if b'\r' not in tail and b'\n' not in tail:continue
                peer['pending']+=bytes(tail).lstrip(b'\r\n');peer['ready']=True
            else:peer['pending']+=data
            if b'UUCPDONE' in peer['raw']:peer['done']=True
        if all(x['ready'] for x in peers):
            if not released:
                progress('Both guests ready; releasing UUCP handshake')
                os.write(peers[0]['fd'],b'g')
                released=True
            for i,peer in enumerate(peers):
                if not peer['wire']:
                    at=peer['pending'].find(b'\x10')
                    if at<0:peer['pending'].clear();continue
                    del peer['pending'][:at];peer['wire']=True
                if peer['pending']:
                    if a.case=='retry' and i==0 and not corrupted:
                        frame+=peer['pending'];peer['pending'].clear()
                        # The first data frame is the file-send request. Damage its
                        # data checksum once; the real protocol must retransmit it.
                        at=frame.find(b'\x10\x02')
                        if at<0:
                            keep=1 if frame[-1:]==b'\x10' else 0
                            send=frame[:-1] if keep else frame[:]
                            if send:os.write(peers[1-i]['fd'],send)
                            del frame[:len(send)]
                            continue
                        if len(frame)<at+70:continue
                        original_request=bytes(frame[at:at+70])
                        frame[at+10]^=1
                        peer['pending']+=frame;frame.clear();corrupted=True
                        progress('Injected one data-byte error; waiting for protocol retransmission')
                    try:n=os.write(peers[1-i]['fd'],peer['pending'])
                    except BlockingIOError:continue
                    except OSError as error:errors.append(str(error));break
                    wire_progress(peer,peer['pending'][:n])
                    del peer['pending'][:n]
        if any(x['proc'].poll() is not None and not x['done'] for x in peers):errors.append('Emulator exited before completion')
finally:
    sel.close()
    for peer in peers:
        if peer['proc'].poll() is None:peer['proc'].terminate()
        peer['proc'].wait(timeout=10);peer['log'].close()
        if peer['fd'] is not None:os.close(peer['fd'])
        (peer['folder']/'serial.bin').write_bytes(peer['raw'])
for peer in peers:
    path=peer['folder']/'uulog';path.unlink(missing_ok=True)
    if tool('copy','-r',str(peer['disk'])+',LOG/uulog',path,check=False).returncode==0:
        progress('--- '+peer['folder'].name+' guest log ---\n'+path.read_bytes().decode('latin1').replace('\r','\n'))
received=folder/'received.bin';received.unlink(missing_ok=True)
found=tool('copy','-r',str(peers[1]['disk'])+',UUCP/SPOOL/UUCP/alpha/received.bin',received,check=False).returncode==0
actual=received.read_bytes() if found else b''
reverse=folder/'reverse.bin';reverse.unlink(missing_ok=True)
reverse_found=tool('copy','-r',str(peers[0]['disk'])+',UUCP/SPOOL/UUCP/beta/received.bin',reverse,check=False).returncode==0
reverse_ok=reverse_found and reverse.read_bytes()==payload[::-1]
spool_clean=[]
for peer,remote in zip(peers,('beta','alpha')):
    listing=tool('dir',str(peer['disk'])+',UUCP/SPOOL/UUCP/'+remote)
    (peer['folder']/'spool.txt').write_bytes(listing.stdout)
    names=re.findall(r'\b[CDX]\.[A-Za-z0-9_.]+',listing.stdout.decode('latin1'))
    spool_clean.append(not any(n.startswith(('C.','D.','X.')) for n in names))
index=folder/'mail-index';index.unlink(missing_ok=True)
mail_ok=False
if tool('copy','-r',str(peers[1]['disk'])+',UUCP/SPOOL/MAIL/tester/mail..list',index,check=False).returncode==0:
    entries=index.read_bytes().replace(b'\r',b'\n').splitlines()
    if len(entries)==1 and b'|' in entries[0]:
        filename=entries[0].split(b'|')[0][1:].decode('ascii')
        letter=folder/'delivered-mail';letter.unlink(missing_ok=True)
        if tool('copy','-r',str(peers[1]['disk'])+',UUCP/SPOOL/MAIL/tester/'+filename,letter,check=False).returncode==0:
            message=letter.read_bytes().replace(b'\r',b'\n')
            mail_ok=b'Subject: UUCP end-to-end fixture\n' in message and message.endswith(b'\n\nMail crossed the UUCP link.\n')
job_lf=b'U tester alpha\nF ' in peers[0]['raw'] and b'\nC rmail tester \n' in peers[0]['raw']
good=job_lf and all(x['done'] for x in peers) and not errors and found and actual==payload and all(spool_clean) and mail_ok and reverse_ok
retry_observed=corrupted and peers[1].get('rejects',0)>0 and peers[0]['raw'].count(original_request)>=2
if a.case=='retry':good=good and retry_observed
result={'boot_sha256':hashlib.sha256(a.boot.read_bytes()).hexdigest(),'modules':{name:hashlib.sha256(module(name).read_bytes()).hexdigest() for name in ('uucico','uucp','uuxqt','rmail','uuexec')},'case':a.case,'corruption_injected':corrupted,'retransmission_observed':retry_observed,'passed':good,'errors':errors,'received_bytes':len(actual),'expected_bytes':len(payload),'completed':[x['done'] for x in peers],'spool_clean':spool_clean,'mail_delivered':mail_ok,'reverse_binary_exact':reverse_ok,'execution_file_lf':job_lf}
(folder/'results.json').write_text(json.dumps(result,indent=2)+'\n')
progress(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
raise SystemExit(0 if good else 1)
