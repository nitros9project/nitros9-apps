"""Build a private CMOC OS-9 startup with a usable argument-vector size."""
import hashlib,json,re,shutil,subprocess
from pathlib import Path

def prepare(cc, out, env):
    binary=Path(shutil.which(cc) or cc).resolve();prefix=binary.parent.parent
    source=Path(env.get('CMOC_SOURCE',prefix/'cmoc')).resolve()/'src/stdlib'
    library=Path(env.get('CMOC_LIB_DIR',prefix/'share/cmoc/lib')).resolve()/'libcmoc-crt-os9.a'
    for p in (source/'crt.asm',source/'std.inc',source/'os9fixup.pl',library):
        if not p.is_file():raise ValueError('CMOC needs its matching source/runtime: set CMOC_SOURCE and, if needed, CMOC_LIB_DIR; missing '+str(p))
    out.mkdir(parents=True,exist_ok=True)
    inc=(source/'std.inc').read_text();inc,n=re.subn(r'(?im)^(maxargc\s+EQU\s+)\d+',r'\g<1>32',inc)
    if n!=1:raise ValueError('Unrecognized CMOC maxargc definition')
    (out/'std.inc').write_text(inc)
    fixed=subprocess.run(['perl',str(source/'os9fixup.pl')],input=(source/'crt.asm').read_bytes(),capture_output=True,check=True)
    (out/'crt.asm').write_bytes(fixed.stdout)
    log=out/'build.log'
    with log.open('w') as stream:
        subprocess.run([env.get('LWASM','lwasm'),'-fobj','-DOS9','--pragma=dollarnotlocal','-I'+str(out),'--output='+str(out/'crt.os9_o'),str(out/'crt.asm')],env=env,stdout=stream,stderr=subprocess.STDOUT,check=True)
        target=out/library.name;shutil.copyfile(library,target)
        subprocess.run([env.get('LWAR','lwar'),'-r','-n',str(target),str(out/'crt.os9_o')],env=env,stdout=stream,stderr=subprocess.STDOUT,check=True)
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (out/'manifest.json').write_text(json.dumps({'max_arguments':32,'source_crt_sha256':digest(source/'crt.asm'),'source_include_sha256':digest(source/'std.inc'),'installed_archive_sha256':digest(library),'private_archive_sha256':digest(target)},indent=2)+'\n')
    return out
