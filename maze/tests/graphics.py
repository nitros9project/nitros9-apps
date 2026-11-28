#!/usr/bin/env python3
"""Run a private CoCo 3 MAME disk; check drawing, animation and SPACE exit."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

p=argparse.ArgumentParser(description=__doc__)
for key in ('boot','roms','mame','os9','module'):
    p.add_argument('--'+key,type=Path,required=True)
p.add_argument('--watch',action='store_true')
p.add_argument('--label',default='maze')
a=p.parse_args()
module=a.module.resolve();out=module.parent/'graphics';out.mkdir(exist_ok=True)
(out/'result.json').unlink(missing_ok=True)
(out/'ok').unlink(missing_ok=True)
disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args):
    return subprocess.run([str(a.os9.resolve()),*map(str,args)],check=True,capture_output=True)
for dest in ['CMDS/maze','ok']:
    subprocess.run([str(a.os9.resolve()),'del',str(disk)+','+dest],capture_output=True)
tool('copy','-r',module,str(disk)+',CMDS/maze')
tool('attr','-q','-e','-pe',str(disk)+',CMDS/maze')
lines=['manager.machine.ioport.ports[":screen_config"].fields["Monitor Type"].user_value=1',
       'local nk=manager.machine.natkeyboard','nk.in_use=true','emu.wait(2)',
       'nk:post("DOS\\r")','emu.wait(55)',
       'manager.machine.ioport.ports[":screen_config"].fields["Monitor Type"].user_value=1']
def type_command(command):
    text=command+'\r'
    for i in range(0,len(text),4):
        lines.extend(['nk:post('+json.dumps(text[i:i+4])+')','emu.wait(2)'])
def snapshot(name):
    lines.extend(['manager.machine.ioport.ports[":screen_config"].fields["Monitor Type"].user_value=1','emu.wait(0.1)'])
    lines.append('for _,screen in pairs(manager.machine.screens) do screen:snapshot('+json.dumps(str(out/(name+'.png')))+');break end')
type_command('maze')
if a.watch:
    lines.extend(['manager.machine.video.throttled=true','manager.machine:popmessage('+json.dumps(a.label+' maze - '+str(module.stat().st_size)+' bytes')+')'])
lines.append('emu.wait(40)');snapshot('first')
lines.append('emu.wait(10)');snapshot('second')
lines.extend(['local space=nil', 'for _,port in pairs(manager.machine.ioport.ports) do',
              ' for name,field in pairs(port.fields) do if name == "SPACE" or name == "Space" then space=field end end',
              'end','assert(space, "SPACE keyboard field missing")','manager.machine.video.throttled=false','space:set_value(1)',
              'emu.wait(180)','space:clear_value()','emu.wait(5)'])
if a.watch: lines.append('manager.machine.video.throttled=false')
lines.extend(['nk.in_use=true','nk:post("\\r")','emu.wait(2)'])
type_command('echo>ok')
lines.append('emu.wait(8)');snapshot('exited')
lines.append('manager.machine:exit()')
script=out/'test.lua';script.write_text('\n'.join(lines)+'\n')
with (out/'mame.log').open('w') as log:
    subprocess.run([str(a.mame.resolve()),'coco3','-noreadconfig','-rompath',str(a.roms.resolve()),
      '-skip_gameinfo','-ext','fdc','-ext:fdc:wd17xx:0','525qd','-flop1',str(disk),
      '-nothrottle','-video',('opengl' if a.watch else 'none'),'-window','-nomaximize','-sound','none','-cfg_directory',str(out/'cfg'),
      '-nvram_directory',str(out/'nvram'),'-autoboot_script',str(script),'-seconds_to_run','500'],
      stdout=log,stderr=subprocess.STDOUT,timeout=120,check=True)
from PIL import Image
frames=[]
snapshots=[]
for name in ('first','second'):
    image=Image.open(out/(name+'.png')).convert('RGB')
    counts=image.getcolors(image.width*image.height)
    nonblack=sum(n for n,(r,g,b) in counts if max(r,g,b)>40)
    # A drawn maze has thousands of bright/dark-gray pixels, unlike a blank screen.
    black=sum(n for n,(r,g,b) in counts if max(r,g,b)<10)
    gray=sum(n for n,(r,g,b) in counts if max(r,g,b)-min(r,g,b)<8)
    assert nonblack>5000 and black>image.width*image.height*.3,(name,nonblack,black)
    assert gray>image.width*image.height*.95, 'Expected grayscale maze, not a text/error screen'
    frames.append(image.tobytes())
    snapshots.append(dict(name=name,sha256=hashlib.sha256((out/(name+'.png')).read_bytes()).hexdigest(),nonblack_pixels=nonblack,black_pixels=black,grayscale_pixels=gray))
assert frames[0]!=frames[1], 'No animation between snapshots'
marker=tool('copy',str(disk)+',ok',out/'ok')
assert (out/'ok').is_file(), 'SPACE did not return to shell'
result=dict(passed=True,module_sha256=hashlib.sha256(module.read_bytes()).hexdigest(),
            checks=['two nonblank grayscale graphics snapshots','animation changes','SPACE returns to shell and runs marker command'],snapshots=snapshots)
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('maze graphics/animation/SPACE exit PASS')
