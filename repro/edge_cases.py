"""Scope checks for the single-row threshold. Inputs are synthetic ASCII."""
from probe import TestSession,library,exported,streams
from pathlib import Path
import argparse,tempfile,csv,shutil

def tests():
    for opt in ('',';redraw=1'):
        tag='opt' if opt else 'default'
        shape=(80,75,75,';click_events=1'+opt,' ',24,24)
        orig,paint=streams(shape)
        marker=b'\x1b]133;B\x07'
        # The first line alone fits. Input after B is programmatically written.
        for cells in [72,73,74,78]:
            before=orig+b'x'*cells
            yield tag+' input '+str(cells),shape,before,paint+b'x'*cells
        for h in [5,12,24]:
            dim=(80,80,79,shape[3],' ',h,h)
            old,new=streams(dim)
            prefix=b''.join(('log%02d\r\n'%i).encode() for i in range(1,h-2))
            yield tag+' at bottom '+str(h),dim,prefix+old,new
        # Realistic non-space right edge that does not fill all of the old width.
        for label,pad in [('last space',b' '*73),('right text',b' '*69+b'node'),('SGR reset only',b' '*72+b'\x1b[0m'),('unwritten tail',b'\x1b[76G')]:
            yield tag+' '+label,shape,orig.replace(b' '*72+b'\r\n',pad+b'\r\n'),paint
        # One-line prompt filled by a long editable input, no hard newline.
        text=b'OUT\r\n\033]133;A'+shape[3].encode()+b'\a> '+marker+b'x'*75
        yield tag+' single line long input',shape,text,b'\r\033[J'+text[5:]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--replay',type=Path,required=True)
    p.add_argument('--rex',default=shutil.which('rex') or '/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex')
    p.add_argument('--csv',type=Path,required=True)
    p.add_argument('--library-only',action='store_true')
    args=p.parse_args()
    result=[]
    with tempfile.TemporaryDirectory(prefix='rex-input-') as tmp:
        t=TestSession(args.rex,Path(tmp).resolve())
        try:
            for i,(label,case,before,paint) in enumerate(tests()):
                lib=library(args.replay.resolve(),case,(before,paint))
                s=lib if args.library_only else t.test('edge-%02d'%i,case,(before,paint))
                row=dict(case=label,start=case[0],target=case[2],rows=case[5])
                row.update({k:v for k,v in exported(case,s).items() if k.startswith(('initial_','resized_','repainted_'))})
                if not args.library_only:row['matches_lib']=int(s==lib)
                result.append(row)
                print(label,'match',lib==s,[(y,x,v.count("OLD"),v.count("NEW"),v.count(">"),v.count("OUT")) for y,x,v in s],flush=True)
                if len(t.ids)>=6:t.close()
        finally:t.close()
    with args.csv.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(result[0]))
        writer.writeheader()
        writer.writerows(result)
if __name__=='__main__':main()
