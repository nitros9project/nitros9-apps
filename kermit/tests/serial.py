#!/usr/bin/env python3
"""Exchange files between two isolated NitrOS-9 Kermits over host PTYs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time
import tty

p=argparse.ArgumentParser(description=__doc__)
for name in ('boot','firmware','emulator','os9','module','peer','helpers'):
    p.add_argument('--'+name,type=Path,required=True)
p.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[1]/'build/out/serial')
p.add_argument('--seconds',type=int,default=60)
a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
(out/'results.json').unlink(missing_ok=True)
binary=bytes(range(256))*4+b'\0'*160+b'\xff'*120+b'\0\r\nKermit binary\xffend'
text=b'alpha\rbeta\r\rcolumn\tvalue\rfinal line'
cases=[('send-binary',True,binary,'iF',False),('receive-binary',False,binary,('iF2','i8F2'),False),
       ('send-text',True,text,'F',False),('receive-text',False,text,'F',False),
       ('timeout',True,binary,'iF',True)]

def tool(*args,check=True):
    return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=check)
def helper(name):return a.helpers/name/name
results=[]
for case,send_tested,payload,flags,drop in cases:
    folder=out/case;folder.mkdir(exist_ok=True);sel=selectors.DefaultSelector();peers=[];errors=[]
    source=folder/'payload.bin';source.write_bytes(payload)
    try:
        for name,is_sender in [('send',True),('receive',False)]:
            f=folder/name;f.mkdir(exist_ok=True);disk=f/'test.dsk';shutil.copyfile(a.boot,disk)
            module=a.module if is_sender==send_tested else a.peer
            for target,path in [('kermit',module),('kserial',helper('kserial')),('kstate',helper('kstate'))]:
                tool('copy','-r',path,str(disk)+',CMDS/'+target)
                tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+target)
            if is_sender:tool('copy','-r',source,str(disk)+',payload.bin')
            options=flags[0 if is_sender else 1] if isinstance(flags,tuple) else flags
            command='kserial -'+('s' if is_sender else 'r')+options+(' /dd/payload.bin' if is_sender else '')
            startup=f/'startup'
            startup.write_bytes(('chx /dd/cmds\rchd /dd\rkstate /dd/before\recho KREADY\r'+command+'\rkstate /dd/after\recho KERMITDONE\r').encode())
            tool('copy','-r',startup,str(disk)+',startup')
            tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
            fram=f/'state.fram';fram.unlink(missing_ok=True);link=f/'serial.tty';link.unlink(missing_ok=True)
            log=(f/'emulator.log').open('wb')
            proc=subprocess.Popen([str(a.emulator.resolve()),'--timeout=2000000000','--console-pty='+str(link),'-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
            peer=dict(folder=f,disk=disk,proc=proc,log=log,fd=None,raw=bytearray(),pending=bytearray(),ready=False,done=False,wire=False)
            peers.append(peer)
            deadline=time.monotonic()+5
            while not link.exists() and proc.poll() is None and time.monotonic()<deadline:time.sleep(.01)
            if not link.exists():raise RuntimeError('Emulator did not create console PTY')
            fd=os.open(link,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);tty.setraw(fd);peer['fd']=fd
            sel.register(fd,selectors.EVENT_READ,len(peers)-1)
        deadline=time.monotonic()+a.seconds
        while time.monotonic()<deadline and not all(x['done'] for x in peers) and not errors:
            for key,mask in sel.select(.01):
                peer=peers[key.data]
                try:data=os.read(peer['fd'],65536)
                except BlockingIOError:continue
                except OSError as error:errors.append(str(error));break
                if not data:continue
                peer['raw']+=data
                if not peer['ready']:
                    at=peer['raw'].find(b'KREADY')
                    if at<0:continue
                    tail=peer['raw'][at+6:]
                    if b'\r' not in tail and b'\n' not in tail:continue
                    peer['pending']+=bytes(tail).lstrip(b'\r\n');peer['ready']=True
                else:peer['pending']+=data
                if b'KERMITDONE' in peer['raw']:peer['done']=True
            if all(x['ready'] for x in peers):
                for i,peer in enumerate(peers):
                    if not peer['wire']:
                        at=peer['pending'].find(b'\x01')
                        if at<0:peer['pending'].clear();continue
                        del peer['pending'][:at];peer['wire']=True
                    if drop:peer['pending'].clear()
                    elif peer['pending']:
                        try:n=os.write(peers[1-i]['fd'],peer['pending'])
                        except BlockingIOError:continue
                        except OSError as error:errors.append(str(error));break
                        del peer['pending'][:n]
            if any(x['proc'].poll() is not None and not x['done'] for x in peers):
                errors.append('Emulator exited before completion')
    finally:
        sel.close()
        for peer in peers:
            if peer['proc'].poll() is None:peer['proc'].terminate()
            peer['proc'].wait(timeout=10);peer['log'].close()
            if peer['fd'] is not None:os.close(peer['fd'])
            (peer['folder']/'serial.bin').write_bytes(peer['raw'])
    good=len(peers)==2 and all(x['done'] for x in peers) and not errors
    states=[]
    for peer in peers:
        snapshots=[]
        for name in ('before','after'):
            path=peer['folder']/name;path.unlink(missing_ok=True)
            found=tool('copy','-r',str(peer['disk'])+','+name,path,check=False).returncode==0
            snapshots.append(path.read_bytes() if found else b'')
        same=len(snapshots[0])==32 and snapshots[0]==snapshots[1]
        states.append(same);good=good and same
    received=folder/'received.bin';received.unlink(missing_ok=True)
    found=tool('copy','-r',str(peers[1]['disk'])+',payload.bin',received,check=False).returncode==0
    actual=received.read_bytes() if found else b''
    sender=peers[0]['raw'];packet_types=[chr(sender[i+3]) for i,b in enumerate(sender[:-3]) if b==1]
    good=good and (not found and packet_types.count('S')>=2 if drop else found and actual==payload and 'D' in packet_types)
    result=dict(case=case,passed=bool(good),sender_is_tested=send_tested,received_bytes=len(actual),expected_bytes=0 if drop else len(payload),terminal_options_restored=states,packet_types=''.join(packet_types),errors=errors)
    results.append(result);print(case,'PASS' if good else 'FAIL',flush=True)
(out/'results.json').write_text(json.dumps({'module_sha256':hashlib.sha256(a.module.read_bytes()).hexdigest(),'peer_sha256':hashlib.sha256(a.peer.read_bytes()).hexdigest(),'boot_sha256':hashlib.sha256(a.boot.read_bytes()).hexdigest(),'cases':results},indent=2)+'\n')
raise SystemExit(0 if all(c['passed'] for c in results) else 1)
