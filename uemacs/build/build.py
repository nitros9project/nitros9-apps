#!/usr/bin/env python3
"""Build both MicroEMACS terminal variants as validated OS-9 modules."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parent
sys.path.insert(0,str(REPO/'build-support'))
from os9_module import module_info

def run(cmd,cwd,log,env):
    with log.open('a') as stream:
        stream.write('$ '+shlex.join(map(str,cmd))+'\n');stream.flush()
        subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True)

def build(a):
    if a.compiler=='vbcc':
        if a.opt!='Os':raise ValueError('VBCC currently requires --opt Os')
        return subprocess.call([sys.executable,str(REPO/'build-support/vbcc.py'),'--package','uemacs'])
    env=os.environ.copy();out=ROOT/'build/out'/a.compiler/a.opt;out.mkdir(parents=True,exist_ok=True)
    for name in ('umacs','umacsc'):
        (out/name).unlink(missing_ok=True);(out/(name+'.json')).unlink(missing_ok=True)
    for name,backend in (('umacs','ANSI'),('umacsc','COCO')):
        work=out/(name+'-src');shutil.rmtree(work,ignore_errors=True);work.mkdir()
        for p in ROOT.glob('*'):
            if p.suffix in ('.c','.h'):shutil.copyfile(p,work/p.name)
        logs=work/'logs';logs.mkdir()
        defs=['-DOS9','-D'+backend]
        extra=[]
        if a.compiler=='c3':
            cc=env.get('C3','c3');suffix='.r'
            base=[cc,'-r','-dOS9','-d'+backend];link=[cc];extra=['-f='+name]
        elif a.compiler=='cmoc':
            cc=env.get('CMOC','cmoc');suffix='.o'
            lib=Path(env.get('CMOC_OS9_DIR',REPO.parent/'nitros9-c-libs')).resolve()
            if not (lib/'lib/libc.a').is_file():raise ValueError('Set CMOC_OS9_DIR to a built C library')
            base=[cc,'--os9','--add-os9-stack-space=4096','-I'+str(lib/'include'),'-DUEMACS_CMOC','-DCMOC_KR_COMPAT',*defs,'-Wno-const','-Waccept-word-sized-return-type-mismatch']
            link=[cc,'--os9','--add-os9-stack-space=4096','-o',name];extra=['-L'+str(lib/'lib'),'-lc']
        else:
            cc=env.get('LLVM_CC','clang');suffix='.o'
            sysroot=Path(env.get('LLVM_SYSROOT',REPO.parent/'picolibc/builddir-mc6809-os9-Os/stage/usr/local')).resolve()
            compat=Path(env.get('LLVM_OS9_COMPAT_ROOT',REPO.parent/'nitros9-c-libs/llvm')).resolve()
            lib=Path(env.get('LLVM_OS9_COMPAT_LIB',out/'compat/libcmoc_os9_compat.a')).resolve()
            if not (sysroot/'include/stdio.h').is_file():raise ValueError('Set LLVM_SYSROOT to OS-9 picolibc')
            if 'LLVM_OS9_COMPAT_LIB' not in env:
                resolved=shutil.which(cc)
                if not resolved:raise ValueError('LLVM_CC not found')
                run(['make','-j'+str(a.jobs),'-C',compat,'LLVM_BIN='+str(Path(resolved).resolve().parent),'OS9_SYSROOT='+str(sysroot),'OPT='+a.opt,'OUT='+str(out/'compat')],work,logs/'compat.log',env)
            if not lib.is_file():raise ValueError('Missing compatibility library '+str(lib))
            base=[cc,'--target=mc6809-unknown-os9','--sysroot='+str(sysroot),'-'+a.opt,'-std=gnu89','-DUEMACS_LLVM',*defs,'-I'+str(compat/'include'),'-ffunction-sections','-fdata-sections','-Wno-implicit-int','-Wno-implicit-function-declaration','-Wno-deprecated-non-prototype','-Wno-return-type']
            link=base+['-o',name];extra=[lib,'-Wl,--gc-sections','-Wl,--defsym=__stack_size=4096','-Wl,-Map='+str(out/(name+'.map'))]
        excluded={'ueansi.c','uecoco.c','uetcap.c','uevt52.c'}
        sources=sorted(p.name for p in work.glob('*.c') if p.name not in excluded)+['ueansi.c' if backend=='ANSI' else 'uecoco.c']
        def compile_one(source):
            obj=Path(source).with_suffix(suffix);log=logs/(source+'.log')
            cmd=base+[source] if a.compiler=='c3' else base+['-c' if a.compiler=='llvm' else '--compile','-o',obj,source]
            try:run(cmd,work,log,env);return obj
            except subprocess.CalledProcessError:return None
        with ThreadPoolExecutor(max_workers=a.jobs) as pool:objects=list(pool.map(compile_one,sources))
        failed=[s for s,o in zip(sources,objects) if o is None]
        if failed:raise ValueError('Compile failed: '+', '.join(failed)+'; see '+str(logs))
        try:
            run([*link,*objects,*extra],work,logs/'link.log',env)
            binary=work/name;info=module_info(binary);data=binary.read_bytes();offset=int.from_bytes(data[4:6],'big');encoded=name[:-1].encode()+bytes([ord(name[-1])|128])
            if data[offset:offset+len(encoded)]!=encoded:raise ValueError('Wrong module name: '+name)
            blocks=(info['module_bytes']+8191)//8192+(info['data_bytes']+8191)//8192
            if blocks>7:raise ValueError(name+' exceeds seven application blocks')
            binary.replace(out/name);info.update(compiler=a.compiler,optimization=a.opt,process_blocks=blocks,runtime_tested=False)
            (out/(name+'.json')).write_text(json.dumps(info,indent=2)+'\n')
            print(a.compiler,name,info['module_bytes'],'module bytes,',info['data_bytes'],'data bytes',flush=True)
        except (OSError,ValueError,subprocess.CalledProcessError):
            (out/name).unlink(missing_ok=True);(out/(name+'.json')).unlink(missing_ok=True);raise
    return 0
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--compiler',choices=('c3','cmoc','llvm','vbcc'),default='c3');p.add_argument('--opt',choices=('Os','Oz','O0','O1','O2','O3'),default='Os');p.add_argument('--jobs',type=int,default=8)
if __name__=='__main__':
    a=p.parse_args()
    try:
        if a.jobs<1:raise ValueError('jobs must be positive')
        raise SystemExit(build(a))
    except (ValueError,OSError,subprocess.CalledProcessError) as error:print('Build failed:',error,file=sys.stderr);raise SystemExit(1)
