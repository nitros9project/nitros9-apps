#!/usr/bin/env python3
"""Time private instrumented Maze builds using MAME's emulated clock.

Original builds are untouched. Test-only writes to unmapped cartridge address
$FF7F mark phase boundaries. Never run these binaries on physical hardware.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import statistics
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]; REPO=ROOT.parent
sys.path.insert(0,str(REPO/'build-support'))
from os9_module import module_info


def run(cmd,cwd,log,env=None):
    with log.open('a') as f:
        f.write('$ '+shlex.join(list(map(str,cmd)))+'\n');f.flush()
        subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)


def build(compiler,variant,out):
    out.mkdir(parents=True,exist_ok=True)
    for n in ['maze.c','platform.c','port.h']:shutil.copyfile(ROOT/n,out/n)
    p=out/'maze.c';s=p.read_text()
    if variant=='same-layout':
        s=s.replace('int maze_random(unsigned int num) { return (abs(rand() % num)); }',
          'static unsigned bench_rng;\nint maze_random(unsigned int num) { bench_rng = bench_rng * 109 + 1021; return (bench_rng >> 1) % num; }')
        s=s.replace('          srand((unsigned)rndseed);','          srand((unsigned)rndseed);\n          bench_rng = 1;')
    s=s.replace('          initialize_maze();','          maze_mark(1);\n          initialize_maze();')
    s=s.replace('          solve_maze();','          maze_mark(2);\n          solve_maze();\n          maze_mark(3);')
    # Keep the completed picture visible while the monitor captures it.
    s=s.replace('          maze_sleep(&timeout);','          maze_sleep(&timeout);\n          break;')
    p.write_text(s)
    p=out/'port.h';p.write_text(p.read_text()+'\nint maze_mark();\n')
    p=out/'platform.c';p.write_text(p.read_text()+'''\n/* Private emulator benchmark marker, never part of installed app. */
int maze_mark(stage)
int stage;
{
    flushwin();
    *((char *)0xff7f) = stage;
    return 0;
}
''')
    log=out/'build.log';log.write_text('')
    if compiler=='vbcc':
        spec=importlib.util.spec_from_file_location('vbcc_build',REPO/'build-support/vbcc.py')
        v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
        tc=v.Toolchain(REPO/'build-support/vbcc/out')
        objects=[]
        for n in ['maze','platform']:
            p=out/(n+'.c');p.write_text('#include "'+str(REPO/'build-support/vbcc/include/port.h')+'"\n'+p.read_text())
            objects.append(tc.compile(p,out/(n+'.o'),defs=['-DMAZE_VBCC']))
        tc.link([*objects,tc.runtime/'apps.a'],'maze',out)
    else:
        logs=ROOT/'build/out'/compiler/'Os/maze-src/logs'
        for source in ['maze.c','platform.c']:
            cmd=shlex.split((logs/(source+'.log')).read_text().splitlines()[0][2:])
            run(cmd,out,log)
        cmd=shlex.split((logs/'link.log').read_text().splitlines()[0][2:])
        cmd=[('-Wl,-Map='+str(out/'maze.map')) if a.startswith('-Wl,-Map=') else a for a in cmd]
        run(cmd,out,log)
    return module_info(out/'maze')


def measure(a,module,folder,movie=None):
    folder.mkdir(parents=True,exist_ok=True)
    disk=folder/'test.dsk';shutil.copyfile(a.boot,disk)
    def tool(*args):
        subprocess.run([str(a.os9),*map(str,args)],check=True,capture_output=True)
    tool('copy','-r',module,str(disk)+',CMDS/maze');tool('attr','-q','-e','-pe',str(disk)+',CMDS/maze')
    result=folder/'times.json';result.unlink(missing_ok=True)
    lua='''local nk=manager.machine.natkeyboard
nk.in_use=true
local t={}
local active=false
local tap=manager.machine.devices[":maincpu"].spaces["program"]:install_write_tap(0xff7f,0xff7f,"maze-timing",function(o,data,mask)
 if active and data>=1 and data<=3 then t[data]=emu.time(); if data==1 and movie then manager.machine.video:begin_recording(movie,"avi") end end
end)
emu.wait(2)
nk:post("DOS\\r")
emu.wait(55)
manager.machine.ioport.ports[":screen_config"].fields["Monitor Type"].user_value=1
active=true
nk:post("maze\\r")
for i=1,4000 do if t[3] then break end emu.wait(0.1) end
assert(t[1] and t[2] and t[3],"timing markers missing")
emu.wait(0.2)
'''
    lua='local movie='+ (json.dumps(str(movie)) if movie else 'nil')+'\n'+lua
    lua+='for _,screen in pairs(manager.machine.screens) do screen:snapshot('+json.dumps(str(folder/'solved.png'))+');break end\n'
    if movie: lua+='manager.machine.video:end_recording()\n'
    lua+='local f=assert(io.open('+json.dumps(str(result))+',"w"))\n'
    lua+='f:write(string.format(\'{"generate_seconds":%.9f,"solve_seconds":%.9f,"total_seconds":%.9f}\\n\',t[2]-t[1],t[3]-t[2],t[3]-t[1]))\nf:close()\nmanager.machine:exit()\n'
    script=folder/'run.lua';script.write_text(lua)
    with (folder/'mame.log').open('w') as log:
        subprocess.run([str(a.mame),'coco3','-noreadconfig','-rompath',str(a.roms),'-skip_gameinfo',
          '-ext','fdc','-ext:fdc:wd17xx:0','525qd','-flop1',str(disk),'-nothrottle','-video','none','-sound','none',
          '-cfg_directory',str(folder/'cfg'),'-nvram_directory',str(folder/'nvram'),
          '-autoboot_script',str(script),'-seconds_to_run','500'],stdout=log,stderr=subprocess.STDOUT,timeout=120,check=True)
    value=json.loads(result.read_text())
    assert all(n>0 for n in value.values())
    from PIL import Image
    image=Image.open(folder/'solved.png').convert('RGB')
    value['solved_pixel_sha256']=hashlib.sha256(image.tobytes()).hexdigest()
    return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['boot','roms','mame','os9']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--repeats',type=int,default=3)
    a=p.parse_args()
    if a.repeats<1:p.error('repeats must be positive')
    for key in ['boot','roms','mame','os9']:setattr(a,key,getattr(a,key).resolve())
    out=ROOT/'build/out/benchmark';report={}
    for variant in ['native-layout','same-layout']:
        report[variant]={}
        for compiler in ['c3','cmoc','llvm','vbcc']:
            folder=out/variant/compiler
            meta=build(compiler,variant,folder)
            samples=[]
            for i in range(a.repeats):
                sample=measure(a,folder/'maze',folder/('run'+str(i+1)));samples.append(sample)
                print(variant,compiler,i+1,sample,flush=True)
            report[variant][compiler]=dict(module=meta,samples=samples,
              median_seconds={k:statistics.median(s[k] for s in samples) for k in ['generate_seconds','solve_seconds','total_seconds']})
            (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    hashes={s['solved_pixel_sha256'] for p in report['same-layout'].values() for s in p['samples']}
    assert len(hashes)==1,'Normalized layouts/pixels differ; timing comparison needs investigation'
    print('Same-layout completed-frame pixels identical across all four compilers',flush=True)


if __name__=='__main__':main()
