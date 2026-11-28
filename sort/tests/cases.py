"""Independent oracles: Python's stable byte sort and Decimal numeric keys."""
from decimal import Decimal
import random

def cases():
    result=[]
    def add(name,data,args=(),expected=None,status=0,files=None,saved=None,errors=()):
        result.append(dict(name=name,input=data,args=list(args),expected=expected,status=status,files=files or {},saved=saved or {},errors=list(errors)))
    def pack(rows):return b''.join(r+b'\r' for r in rows)
    rows=[b'beta',b'alpha',b'alpha',b'Zulu',b'']
    add('lexical',pack(rows),expected=pack(sorted(rows)))
    add('reverse',pack(rows),['-r'],pack(sorted(rows,reverse=True)))
    add('unique',pack(rows),['-u'],pack(sorted(set(rows))))
    add('fold-stable',pack([b'b',b'ALPHA',b'alpha',b'A',b'a']),['-f'],pack([b'A',b'a',b'ALPHA',b'alpha',b'b']))
    add('fold-unique',pack([b'b',b'ALPHA',b'alpha',b'A',b'a']),['-fu'],pack([b'A',b'ALPHA',b'b']))
    nums=[b'20',b'3',b'100',b'-2',b'0003.000',b'0',b'-0',b'.001',b'-.001',b'-99.9',b'1.000000000000000000000000001',b'1.000000000000000000000000002',b'9'*70,b'-'+b'9'*70]
    add('numeric',pack(nums),['-n'],pack(sorted(nums,key=lambda x:Decimal(x.decode()))))
    add('numeric-reverse',pack(nums),['-nr'],pack(sorted(nums,key=lambda x:Decimal(x.decode()),reverse=True)))
    add('numeric-zero-stability',b'word\r-0\r0.00\r00\r2\r',['-n'],b'word\r-0\r0.00\r00\r2\r')
    add('empty',b'',expected=b'')
    add('unterminated',b'beta\ralpha',expected=b'alpha\rbeta\r')
    add('binary-bytes',pack([b'\xff',b'\x00b',b'a\x00c',b'a',b'\x80']),expected=pack(sorted([b'\xff',b'\x00b',b'a\x00c',b'a',b'\x80'])))
    add('fold-high-bits',pack([b'\xff',b'a',b'A',b'\x80']),['-f'],pack([b'a',b'A',b'\x80',b'\xff']))
    add('blank-ignore',b'  z\ra\r b\r',['-b'],b'a\r b\r  z\r')
    records=[b'z:b:002',b'a:b:001',b'q:a:003',b'y:b:000']
    add('field-stability',pack(records),['-t:','-k2,2'],pack(sorted(records,key=lambda x:x.split(b':')[1])))
    add('multiple-keys',pack(records),['-t:', '-k2,2','-k3,3'],pack(sorted(records,key=lambda x:(x.split(b':')[1],x.split(b':')[2]))))
    add('character-key',b'zaac\raxbd\raaad\r',['-k1.2,1.3'],b'zaac\raaad\raxbd\r')
    add('blank-fields',b'z  two\ra one\rb  one\r',['-b','-k2,2'],b'a one\rb  one\rz  two\r')
    add('empty-fields',b'z::b\ra:x:a\rq::c\r',['-t:','-k2,2'],b'z::b\rq::c\ra:x:a\r')
    add('unique-key-keeps-first',b'3:first\r03:second\r2:low\r003.0:third\r',['-n','-u','-t:','-k1,1'],b'2:low\r3:first\r')
    add('multiple-inputs',b'B\rA', ['left','-','right'],b'A\rB\rC\rD\r',files={'left':b'D','right':b'C\r'})
    add('named-output',b'b\ra\r',['-o','saved'],b'',saved={'saved':b'a\rb\r'})
    add('in-place-output',b'', ['-o','source','source'],b'',files={'source':b'b\ra\r'},saved={'source':b'a\rb\r'})
    add('empty-output',b'', ['-o','saved'],b'',saved={'saved':b''})
    rng=random.Random(6809)
    rows=[('%03d:%05d:'%(rng.randrange(43),i)).encode()+b'x'*55 for i in range(2400)]
    ordered=sorted(rows,key=lambda x:int(x.split(b':')[0]))
    add('multi-stage-stable',pack(rows),['-v','-m4k','-T','tmp','-n','-t:','-k1,1'],pack(ordered),errors=[b'into run',b'fan-in'])
    first={}
    for row in rows:first.setdefault(int(row.split(b':')[0]),row)
    add('multi-stage-unique',pack(rows),['-v','-m4k','-T','tmp','-n','-u','-t:','-k1,1'],pack([first[k] for k in sorted(first)]),errors=[b'into run'])
    large=rows+[(b'099:%05d:'%i)+b'y'*55 for i in range(2400,4800)]
    add('full-fan-in',pack(large),['-v','-m12k','-T','tmp','-n','-t:','-k1,1'],pack(sorted(large,key=lambda x:int(x.split(b':')[0]))),errors=[b'fan-in 12',b'into run'])
    add('full-fan-in-place',b'', ['-v','-m12k','-T','tmp','-n','-t:','-k1,1','-o','source','source'],b'',files={'source':pack(large)},saved={'source':pack(sorted(large,key=lambda x:int(x.split(b':')[0])))},errors=[b'fan-in 12',b'into run'])
    add('in-place-external',b'', ['-m4k','-T','tmp','-n','-t:','-k1,1','-o','source','source'],b'',files={'source':pack(rows)},saved={'source':pack(ordered)})
    add('temporary-fallback',pack(rows[:180]),['-v','-m4k'],pack(sorted(rows[:180])),errors=[b'using .'])
    add('arena-boundary',b'x'*900+b'\r',['-m1k','-T','tmp'],b'x'*900+b'\r')
    add('unique-arena-boundary',b'x'*900+b'\r',['-um1k','-T','tmp'],b'x'*900+b'\r')
    add('single-run-boundary',b'x'*1000+b'\r',['-m1k','-T','tmp'],b'x'*1000+b'\r')
    add('unique-single-run',b'x'*1000+b'\r',['-um1k','-T','tmp'],b'x'*1000+b'\r')
    add('line-too-long',b'x'*1400+b'\r',['-m1k','-T','tmp'],b'',207,errors=[b'too long'])
    add('merge-too-small',pack(rows[:180]),['-m1k','-T','tmp'],b'',207,errors=[b'larger -m'])
    add('bad-option',b'', ['-Z'],b'',187,errors=[b'usage:'])
    add('missing-option-value',b'', ['-k'],b'',187,errors=[b'usage:'])
    add('bad-key',b'', ['-k0'],b'',187,errors=[b'usage:'])
    add('bad-end-field',b'', ['-k1,0'],b'',187,errors=[b'usage:'])
    add('bad-end-character',b'', ['-k1,1.0'],b'',187,errors=[b'usage:'])
    add('huge-key',b'', ['-k9999999999999999'],b'',187,errors=[b'usage:'])
    add('too-many-keys',b'', ['-k1']*9,b'',187,errors=[b'at most'])
    add('long-temporary-path',pack(rows[:180]),['-m4k','-T','x'*90],b'',187,errors=[b'usage:'])
    add('missing-input',b'', ['missing'],b'',216,errors=[b"can't open"])
    add('missing-output',pack(rows[:180]),['-m4k','-T','tmp','-o','missing/out'],b'',216,errors=[b"can't create"])
    add('missing-temporary-directory',pack(rows[:180]),['-m4k','-T','missing'],b'',216,errors=[b"can't create"])
    return result
