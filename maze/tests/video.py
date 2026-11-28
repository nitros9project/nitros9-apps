#!/usr/bin/env python3
"""Record four same-layout MAME runs and compose a synchronized quadrant MP4."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image,ImageDraw,ImageFont
import benchmark

ROOT=Path(__file__).resolve().parents[1]
COMPILERS=['c3','cmoc','llvm','vbcc']


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['boot','roms','mame','os9']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--ffmpeg',type=Path)
    p.add_argument('--font',type=Path,default=Path('/System/Library/Fonts/Menlo.ttc'))
    p.add_argument('--out',type=Path,default=ROOT/'build/out/video')
    p.add_argument('--keep-raw',action='store_true')
    a=p.parse_args()
    for key in ['boot','roms','mame','os9','font','out']:setattr(a,key,getattr(a,key).resolve())
    if a.ffmpeg:a.ffmpeg=a.ffmpeg.resolve()
    else:
        path=shutil.which('ffmpeg')
        if not path:
            import imageio_ffmpeg
            path=imageio_ffmpeg.get_ffmpeg_exe()
        a.ffmpeg=Path(path)
    a.out.mkdir(parents=True,exist_ok=True)
    performance=json.loads((ROOT/'build/performance.json').read_text())
    samples={};movies=[]
    for c in COMPILERS:
        module=ROOT/'build/out/benchmark/same-layout'/c/'maze'
        expected=performance['runs']['same-layout'][c]
        assert hashlib.sha256(module.read_bytes()).hexdigest()==expected['module']['module_sha256']
        folder=a.out/c;folder.mkdir(exist_ok=True)
        movie=folder/'maze.avi';movie.unlink(missing_ok=True)
        sample=benchmark.measure(a,module,folder,movie=movie)
        assert sample['solved_pixel_sha256']==expected['samples'][0]['solved_pixel_sha256']
        assert abs(sample['total_seconds']-expected['median_seconds']['total_seconds'])<.017
        samples[c]=sample;movies.append(movie)
        print(c,'recorded',movie.stat().st_size,'bytes',flush=True)
    duration=math.ceil(max(s['total_seconds'] for s in samples.values()))+3
    canvas=Image.new('RGBA',(1440,1200),(0,0,0,0));draw=ImageDraw.Draw(canvas)
    font=lambda size:ImageFont.truetype(str(a.font),size)
    bg='#101820';fg='#edf3f7';dim='#aabac8'
    draw.rectangle((0,0,1439,79),fill=bg)
    draw.text((24,12),'MAZE / FOUR COMPILERS',font=font(28),fill=fg)
    draw.text((24,51),'Same layout / 1x emulated time / completed panels hold their final frame',font=font(16),fill=dim)
    draw.text((1190,12),'EMULATED ELAPSED',font=font(16),fill=dim)
    for i,c in enumerate(COMPILERS):
        x=(i%2)*720;y=80+(i//2)*560
        draw.rectangle((x,y,x+719,y+39),fill=bg)
        draw.rectangle((x,y+520,x+719,y+559),fill=bg)
        draw.text((x+20,y+6),c.upper(),font=font(24),fill=fg)
        size=performance['production_modules'][c]['module_bytes']
        text=f'App module {size:,} bytes'
        draw.text((x+704-draw.textlength(text,font=font(16)),y+11),text,font=font(16),fill=dim)
        s=samples[c]
        text=f"Generate {s['generate_seconds']:.2f}s / Solve {s['solve_seconds']:.2f}s / Total {s['total_seconds']:.2f}s"
        draw.text((x+20,y+532),text,font=font(15),fill=dim)
    draw.line((719,80,719,1199),fill='#516272',width=2)
    draw.line((0,639,1439,639),fill='#516272',width=2)
    labels=a.out/'labels.png';canvas.save(labels)
    inputs=[]
    for movie in movies:inputs+=['-i',str(movie)]
    inputs+=['-i',str(labels)]
    filters=[]
    for i in range(4):
        filters.append(f'[{i}:v]setpts=PTS-STARTPTS,fps=30,scale=640:480:flags=neighbor,tpad=stop_mode=clone:stop_duration={duration},trim=duration={duration},pad=720:560:40:40:color=0x101820[v{i}]')
    filters.append('[v0][v1]hstack=inputs=2[top]')
    filters.append('[v2][v3]hstack=inputs=2[bottom]')
    filters.append('[top][bottom]vstack=inputs=2,pad=1440:1200:0:80:color=0x101820[grid]')
    filters.append('[grid][4:v]overlay=0:0[labels]')
    # The font path is an option value in the filter graph, not shell code.
    fontfile=str(a.font).replace('\\','\\\\').replace(':','\\:').replace("'","\\'")
    filters.append("[labels]drawtext=fontfile='"+fontfile+"':text='%{pts\\:hms}':fontsize=22:fontcolor=white:x=1200:y=42[clock]")
    previous='clock'
    for i,c in enumerate(COMPILERS):
        x=(i%2)*720+290;y=80+(i//2)*560+12
        name='done'+str(i)
        filters.append(f"[{previous}]drawtext=fontfile='{fontfile}':text='SOLVED':fontsize=16:fontcolor=0x78dfb2:x={x}:y={y}:enable='gte(t,{samples[c]['total_seconds']})'[{name}]")
        previous=name
    output=a.out/'maze-four-compilers.mp4'
    cmd=[str(a.ffmpeg),'-hide_banner','-y',*inputs,'-filter_complex',';'.join(filters),'-map',f'[{previous}]','-an','-t',str(duration),'-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with (a.out/'encode.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    # Decode frames throughout the result so a corrupt/truncated movie fails QA.
    qa=a.out/'qa';qa.mkdir(exist_ok=True)
    subprocess.run([str(a.ffmpeg),'-hide_banner','-y','-i',str(output),'-vf','fps=1/10','-frames:v','4',str(qa/'frame-%02d.png')],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
    record=dict(output=output.name,width=1440,height=1200,frames_per_second=30,duration_seconds=duration,
      playback='1x emulated time; starts aligned at generation marker within one frame; completed panels freeze',
      content='Private instrumented same-layout builds; labels show normal application module sizes',
      output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),samples=samples)
    (a.out/'video.json').write_text(json.dumps(record,indent=2)+'\n')
    if not a.keep_raw:
        for movie in movies:movie.unlink()
    print(output,flush=True)


if __name__=='__main__':main()
