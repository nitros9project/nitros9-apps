#!/usr/bin/env python3
"""Exercise the CoCo MicroEMACS build in a visible MAME window on a scratch disk."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
p=argparse.ArgumentParser(description=__doc__)
for n in ('boot','roms','mame','os9','module','state_helper'):p.add_argument('--'+n.replace('_','-'),type=Path,required=True)
p.add_argument('--watch',action='store_true')
a=p.parse_args();out=a.module.resolve().parent/'interactive-coco';out.mkdir(exist_ok=True)
(out/'result.json').unlink(missing_ok=True)
disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args):return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=True)
for name,path in (('umacsc',a.module),('kstate',a.state_helper)):
    tool('copy','-r',path,str(disk)+',CMDS/'+name);tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+name)
fixture=b'alpha beta\r\nsecond line\n\r'+b't'*100+b'\rtab\tcolumn\rlast'
f=out/'fixture';f.write_bytes(fixture);tool('copy','-r',f,str(disk)+',edit.txt')
lines=['local nk=manager.machine.natkeyboard','nk.in_use=true','emu.wait(2)','nk:post("DOS\\r")','emu.wait(55)']
def type_text(text):
    lines.append('nk.in_use=true')
    for i in range(0,len(text),8):lines.extend(['nk:post('+json.dumps(text[i:i+8])+')','emu.wait(2)'])
    lines.append('emu.wait(3)')
def command(text):type_text(text+'\r');lines.append('emu.wait(8)')
def ctrl(letter,row):
    expr='manager.machine.ioport.ports[":row'+str(row)+'"].fields['+json.dumps(letter)+']'
    lines.extend(['nk.in_use=false','manager.machine.ioport.ports[":row6"].fields["CTRL"]:set_value(1)',expr+':set_value(1)','emu.wait(6/60)',expr+':set_value(0)','manager.machine.ioport.ports[":row6"].fields["CTRL"]:set_value(0)','emu.wait(2)'])
def snap(name):lines.append('for _,screen in pairs(manager.machine.screens) do screen:snapshot('+json.dumps(str(out/(name+'.png')))+');break end')
command('/dd/cmds/kstate /dd/before')
command('/dd/cmds/umacsc /dd/edit.txt');snap('opened')
type_text('X');ctrl('h  H',1);type_text('head\r')
ctrl('s  S',2);snap('search-prompt');type_text('beta\r')
for _ in range(4):ctrl('h  H',1)
type_text('GAMMA');ctrl('a  A',0);ctrl('k  K',1);ctrl('y  Y',3);snap('edited')
ctrl('x  X',3);ctrl('s  S',2);lines.append('emu.wait(12)');snap('saved')
ctrl('x  X',3);ctrl('c  C',0);lines.append('emu.wait(8)');snap('saved-shell')
command('/dd/cmds/umacsc /dd/edit.txt');snap('reopened')
type_text('discarded');ctrl('x  X',3);ctrl('c  C',0);snap('quit-prompt');type_text('y\r');lines.append('emu.wait(8)')
command('/dd/cmds/umacsc');lines.append('emu.wait(12)');snap('new-opened');type_text('new\rfile');ctrl('x  X',3);ctrl('w  W',2);snap('filename-prompt');type_text('/dd/new.txt\r');lines.append('emu.wait(12)');snap('new-saved');ctrl('x  X',3);ctrl('c  C',0);lines.append('emu.wait(8)')
command('/dd/cmds/kstate /dd/after');snap('restored-shell');lines.append('manager.machine:exit()')
script=out/'test.lua';script.write_text('\n'.join(lines)+'\n')
with (out/'mame.log').open('w') as log:
    subprocess.run([str(a.mame.resolve()),'coco3','-noreadconfig','-rompath',str(a.roms.resolve()),'-skip_gameinfo','-ext','fdc','-ext:fdc:wd17xx:0','525qd','-flop1',str(disk),*(['-throttle','-speed','3'] if a.watch else ['-nothrottle']),'-video','soft','-window','-sound','none','-cfg_directory',str(out/'cfg'),'-nvram_directory',str(out/'nvram'),'-autoboot_script',str(script),'-seconds_to_run','600'],stdout=log,stderr=subprocess.STDOUT,timeout=300,check=True)
def extract(name):
    dest=out/('actual-'+name);dest.unlink(missing_ok=True);tool('copy','-r',str(disk)+','+name,dest);return dest.read_bytes()
expected=b'head\ralpha GAMMA\rsecond line\r\r'+b't'*100+b'\rtab\tcolumn\rlast\r'
actual=extract('edit.txt');new=extract('new.txt');before=extract('before');after=extract('after')
assert actual==expected,(actual,expected)
assert new==b'new\rfile\r',new
assert len(before)==32 and before[:26]==after[:26],(before,after)
report={'module_sha256':hashlib.sha256(a.module.read_bytes()).hexdigest(),'passed':True,'terminal_options_restored':True,'saved_file_hex':actual.hex(),'checks':['insert','delete','search and replace text','kill/yank','blank and long lines','tabs','unterminated final line','save/reopen','discard','save unnamed buffer']}
(out/'result.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS:',a.module,report['checks'])
