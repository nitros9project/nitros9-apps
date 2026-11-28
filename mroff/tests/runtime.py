#!/usr/bin/env python3
"""Format supplied manuals and exercise man lookup on an isolated OS-9 disk."""
import argparse,hashlib,json,shutil,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for n in ('boot','firmware','emulator','os9','modules'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();root=Path(__file__).resolve().parents[1];out=a.modules.resolve()/'runtime';out.mkdir(exist_ok=True)
(out/'results.json').unlink(missing_ok=True);disk=out/'test.dsk';shutil.copyfile(a.boot,disk)
def tool(*args,check=True):return subprocess.run([str(a.os9.resolve()),*map(str,args)],capture_output=True,check=check)
def mkdir(path):
    if tool('dir',str(disk)+','+path,check=False).returncode:tool('makdir',str(disk)+','+path)
def put(path,data):
    f=out/'upload';f.write_bytes(data);tool('copy','-r',f,str(disk)+','+path)
def extract(path):
    f=out/'download';f.unlink(missing_ok=True);tool('copy','-r',str(disk)+','+path,f);return f.read_bytes()
for d in ('defs','text','text/help','text/docs','text/man','text/clib','text/clib/man','MRTEST'):mkdir(d)
for n in ('mroff','man'):
    tool('copy','-r',a.modules/n,str(disk)+',CMDS/'+n);tool('attr','-q','-e','-pe',str(disk)+',CMDS/'+n)
for f in (root/'clib').glob('*'):
    if f.is_file() and (f.suffix=='.txt' or f.name in ('header','man.index','man.help')):
        data=f.read_bytes().replace(b'\n',b'\r')
        if f.name.startswith('man.'):
            data=b''.join(line+(b'\r',b'\n',b'\r\n')[i%3] for i,line in enumerate(f.read_bytes().splitlines()))
        put('text/clib/'+('man/' if f.name.startswith('man.') else '')+f.name,data)
commands=['chx /dd/cmds','chd /dd/text/clib'];checks=[]
for f in sorted((root/'clib').glob('*.txt')):
    path='text/clib/man/'+f.stem+'.man';commands+=['echo MRCASE '+f.stem,'mroff '+f.name+' >'+str('/dd/'+path)]
    checks.append((f.stem,path,None))
base=b'.m1 0\n.m2 0\n.m3 0\n.m4 0\n.pl 12\n.nf\n'
fixtures={
 'lf':(base+b'alpha\nbeta\n',[b'alpha\rbeta\r']),
 'cr':((base+b'alpha\nbeta\n').replace(b'\n',b'\r'),[b'alpha\rbeta\r']),
 'crlf':((base+b'alpha\nbeta\n').replace(b'\n',b'\r\n'),[b'alpha\rbeta\r']),
 'fill-tail':(base.replace(b'.nf', b'.fi')+b'FILLED FINAL PARAGRAPH',[b'FILLED FINAL PARAGRAPH']),
 'tail':(base+b'FINAL WITHOUT NEWLINE',[b'FINAL WITHOUT NEWLINE\r']),
 'macros':(base+b'.de aa\nfirst $0\n..\n.de bb\nsecond $0\n..\n.aa red\n.bb blue\n.aa green\n.de aa\nchanged $0\n..\n.aa gold\n',[b'first red',b'second blue',b'first green',b'changed gold']),
 'register':(base+b'.nr A 7\nnumber=\\nA\n',[b'number=7']),
 'include':(base+b'.so /dd/mrtest/included\nAFTER\n',[b'INCLUDED\rAFTER']),
 'escaped-command':(base+b'\\.\n',[b'.\r']),
 'bold':(base+b'.bo\nBold\n.ul\nLine\n',[b'B\x08B',b'_\x08L']),
}
put('MRTEST/included',b'INCLUDED\r')
for name,(data,expected) in fixtures.items():
    put('MRTEST/'+name,data);path='MRTEST/'+name+'.out';commands+=['mroff /dd/mrtest/'+name+' >/dd/'+path];checks.append((name,path,expected))
# Actual shell/list/mroff/more commands are used rather than mocked lookup results.
for path,data in {'defs/mrdef':b'DEFINITION\r','text/help/mrdef':b'WRONG PRIORITY\r','text/help/mrhelp':b'HELP PAGE\r','text/docs/mrdoc.docs':b'DOC PAGE\r','text/docs/mrformat.mdoc':base+b'FORMATTED DOC\n','text/man/mrplain.man':b'MAN PAGE\r','text/man/mrsource.mman':base+b'FORMATTED MAN\n'}.items():put(path,data)
lookup={
 'definition':('-f mrdef',[b'DEFINITION']),
 'help':('-fh mrhelp',[b'HELP PAGE']),
 'docs':('-f mrdoc',[b'DOC PAGE']),
 'format-doc':('-f mrformat',[b'FORMATTED DOC']),
 'plain':('-fm mrplain',[b'MAN PAGE']),
 'format-man':('-fm mrsource',[b'FORMATTED MAN']),
 'library':('-fc abort',[b'ABORT']),
 'alias':('-fc atoi',[b'atof, atoi, atol']),
 'prefix':('-fc ato',[b"couldn't find"]),
 'keyword':('-k malloc',[b'malloc']),
 'multiple':('-f mrhelp mrplain',[b'HELP PAGE',b'MAN PAGE']),
 'missing':('-f doesnotexist',[b"couldn't find"]),
 'pager':('mrplain',[b'MAN PAGE']),
 'format-pager':('mrformat',[b'FORMATTED DOC']),
 'attached-keyword':('-fkmalloc',[b'malloc']),
}
for name,(args,expected) in lookup.items():
    path='MRTEST/man-'+name;commands+=['man '+args+' >/dd/'+path];checks.append(('man-'+name,path,expected))
commands+=['echo MRDONE'];put('startup',('\r'.join(commands)+'\r').encode());tool('attr','-q','-npe','-npw','-pr','-ne','-w','-r',str(disk)+',startup')
fram=out/'state.fram';fram.unlink(missing_ok=True);log=out/'console.log'
with log.open('wb') as stream:
    proc=subprocess.Popen([str(a.emulator.resolve()),'--timeout=8000000000','--rtc-time=2026-11-28T12:00:00','-f',str(fram),'-d',str(disk),str(a.firmware.resolve())],stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+120
        while proc.poll() is None and time.monotonic()<deadline:
            if b'MRDONE' in log.read_bytes():break
            time.sleep(.05)
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait(timeout=10)
assert b'MRDONE' in log.read_bytes(),log.read_text(errors='replace')[-1200:]
assert b'mroff:' not in log.read_bytes(),log.read_text(errors='replace')[-1200:]
results=[];outputs={}
for name,path,expected in checks:
    data=extract(path);outputs[name]=data
    assert data and (expected is None or all(s in data for s in expected)),(name,data[:400],expected)
    assert b'push back buffer overflow' not in data and b'illegal' not in data[:50],(name,data[:200])
    results.append({'case':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    (out/(name+'.out')).write_bytes(data)
assert outputs['lf']==outputs['cr']==outputs['crlf'],'line endings change formatting'
r={'passed':True,'modules':{n:hashlib.sha256((a.modules/n).read_bytes()).hexdigest() for n in ('mroff','man')},'manual_pages':106,'cases':results,'pager':'native more with redirected output','boot_sha256':hashlib.sha256(a.boot.read_bytes()).hexdigest()}
(out/'results.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS',len(results),'cases:',a.modules)
