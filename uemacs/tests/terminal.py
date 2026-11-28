#!/usr/bin/env python3
"""Drive the ANSI MicroEMACS UI over a native emulator PTY, answering cursor reports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import time
import tty
p=argparse.ArgumentParser(description=__doc__)
for n in ('boot','firmware','emulator','os9','module','launcher'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();out=a.module.resolve().parent/'interactive-ansi';out.mkdir(exist_ok=True);(out/'result.json').unlink(missing_ok=True)
disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args):return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=True)
for name,path in (('umacs',a.module),('ueexec',a.launcher)):
    tool('copy','-r',path,str(disk)+',CMDS/'+name);tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+name)
f=out/'fixture';f.write_bytes(b'alpha beta\r\nsecond line\n\r'+b't'*100+b'\rtab\tcolumn\rlast');tool('copy','-r',f,str(disk)+',edit.txt')
f=out/'startup';f.write_bytes(b'chx /dd/cmds\rchd /dd\rueexec umacs /dd/edit.txt\recho FIRSTDONE\rueexec umacs /dd/edit.txt\recho SECONDDONE\rueexec umacs\recho UEDONE\r');tool('copy','-r',f,str(disk)+',startup');tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
class Screen:
    def __init__(self):self.grid=[[' ']*80 for _ in range(24)];self.row=self.col=0;self.saved=(0,0);self.pending=bytearray()
    def feed(self,data):
        self.pending+=data
        while self.pending:
            c=self.pending[0]
            if c==27:
                if len(self.pending)<2:return
                n=self.pending[1]
                if n==91:
                    end=next((i for i in range(2,len(self.pending)) if 64<=self.pending[i]<=126),None)
                    if end is None:return
                    text=bytes(self.pending[2:end]).decode('ascii');op=self.pending[end];del self.pending[:end+1]
                    args=[int(v or '0') for v in text.split(';')] if all(v.isdigit() or not v for v in text.split(';')) else [0]
                    if op==72:
                        self.row=min(23,max(0,(args[0] or 1)-1));self.col=min(79,max(0,((args[1] if len(args)>1 else 1) or 1)-1))
                    elif op==75:
                        for x in range(self.col,80):self.grid[self.row][x]=' '
                    elif op==74:
                        for x in range(self.col,80):self.grid[self.row][x]=' '
                        for y in range(self.row+1,24):self.grid[y]=[' ']*80
                    continue
                del self.pending[:2]
                if n==55:self.saved=(self.row,self.col)
                elif n==56:self.row,self.col=self.saved
                continue
            del self.pending[0]
            if c==13:self.col=0
            elif c==10:self.row=min(23,self.row+1)
            elif c==8:self.col=max(0,self.col-1)
            elif c>=32:
                self.grid[self.row][self.col]=chr(c);self.col=min(79,self.col+1)
    def text(self):return '\n'.join(''.join(row).rstrip() for row in self.grid)
screen=Screen();raw=bytearray();replies=0;fd=None
link=out/'console.pty';link.unlink(missing_ok=True);fram=out/'state.fram';fram.unlink(missing_ok=True)
log=(out/'emulator.log').open('wb');proc=subprocess.Popen([str(a.emulator.resolve()),'--timeout=2000000000','--console-pty='+str(link),'-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
def drain(seconds):
    global replies
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if select.select([fd],[],[],min(.02,max(0,end-time.monotonic())))[0]:
            try:data=os.read(fd,65536)
            except BlockingIOError:continue
            if data:
                raw.extend(data);screen.feed(data)
                count=raw.count(b'\x1b[6n')
                while replies<count:os.write(fd,b'\x1b[24;80R');replies+=1
        if proc.poll() is not None:raise RuntimeError('Emulator exited: '+(out/'emulator.log').read_text(errors='replace')[-800:])
def wait_for(text,start=0,seconds=12):
    deadline=time.monotonic()+seconds
    while text not in raw[start:] and time.monotonic()<deadline:drain(.05)
    if text not in raw[start:]:raise AssertionError('Missing '+repr(text)+'; screen:\n'+screen.text()+'\nwire tail: '+repr(raw[-400:]))
def send(data):
    for i in range(0,len(data),8):os.write(fd,data[i:i+8]);drain(.07)
    drain(.3)
def snap(name):
    (out/(name+'.txt')).write_text(screen.text()+'\n')
def gate(start=0):wait_for(b'UEGATE',start);send(b'g')
try:
    deadline=time.monotonic()+5
    while not link.exists() and time.monotonic()<deadline:time.sleep(.01)
    fd=os.open(link,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);tty.setraw(fd)
    gate();wait_for(b'[Read 6 lines]');drain(.3);snap('opened')
    assert screen.grid[0][:10]==list('alpha beta'),screen.text()
    send(b'X\x08head\r');send(b'\x13');snap('search-prompt');send(b'beta\r');send(b'\x08'*4+b'GAMMA');send(b'\x01\x0b\x19');snap('edited')
    assert ''.join(screen.grid[0]).startswith('head') and ''.join(screen.grid[1]).startswith('alpha GAMMA'),screen.text()
    start=len(raw);send(b'\x18\x13');wait_for(b'[Wrote 7 lines]',start);snap('saved');send(b'\x18\x03');wait_for(b'UERESTORE PASS',start);wait_for(b'FIRSTDONE',start)
    start=len(raw)-20;gate(start);wait_for(b'[Read 7 lines]',start);snap('reopened');send(b'discarded');send(b'\x18\x03');snap('quit-prompt');wait_for(b'Quit [y/n]?',start);send(b'y\r');wait_for(b'SECONDDONE',start)
    start=len(raw)-20;gate(start);send(b'new\rfile');send(b'\x18\x17');snap('filename-prompt');send(b'/dd/new.txt\r');wait_for(b'[Wrote 2 lines]',start);send(b'\x18\x03');wait_for(b'UEDONE',start)
finally:
    if proc.poll() is None:proc.terminate()
    proc.wait(timeout=10);log.close()
    if fd is not None:os.close(fd)
    (out/'serial.bin').write_bytes(raw)
def extract(name):
    f=out/('actual-'+name);f.unlink(missing_ok=True);tool('copy','-r',str(disk)+','+name,f);return f.read_bytes()
expected=b'head\ralpha GAMMA\rsecond line\r\r'+b't'*100+b'\rtab\tcolumn\rlast\r'
assert extract('edit.txt')==expected
assert extract('new.txt')==b'new\rfile\r'
assert raw.count(b'UERESTORE PASS')==3 and b'UERESTORE FAIL' not in raw
r={'passed':True,'module_sha256':hashlib.sha256(a.module.read_bytes()).hexdigest(),'cursor_report_replies':replies,'terminal_restorations':3,'saved_file_hex':expected.hex(),'checks':['screen contents','screen dimensions','editing','search and replace text','kill/yank','save/reopen','discard','unnamed save','blank/long/tabbed lines','unterminated final line']}
(out/'result.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS:',a.module,r['checks'])
