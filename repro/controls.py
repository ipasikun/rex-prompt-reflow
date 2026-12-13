"""Independent checks. Run from the same folder as probe.py with --replay ./replay.
Synthetic probes and recorded fish suffixes run inside fresh, detached test panes."""
from probe import TestSession,library,exported,streams
from pathlib import Path
import argparse,sys,tempfile,csv,shutil,json
from trace_replay import old,new

def tests():
    a=b'\x1b]133;A;click_events=1\x07'
    on=a[:-1]+b';redraw=1\x07'
    off=a[:-1]+b';redraw=0\x07'
    b=b'\x1b]133;B\x07'
    c=b'\x1b]133;C\x07'
    d=b'\x1b]133;D;0\x07'
    shape=(80,80,79,';click_events=1',' ',24,24)
    first,paint=streams(shape)
    # All switch-on / switch-off experiments make the same size change.
    completed=lambda marker: marker+b'prior> '+b+b'ok\r\n'+c+b'saved output\r\n'+d
    yield 'previous omitted',completed(a)+first,paint
    yield 'previous enabled',completed(on)+first,paint
    yield 'previous enabled then off',completed(on)+first.replace(a,off),paint
    yield 'previous disabled then on',completed(off)+first.replace(a,on),paint
    yield 'previous enabled then clear',completed(on)+b'\x1b[2J\x1b[H'+first,paint
    yield 'previous enabled then reset',completed(on)+b'\x1bc'+first,paint
    yield 'late enable during repaint',first,paint.replace(a,on)
    yield 'on during output',first.replace(a,on)+c+b'RUNNING',paint
    yield 'no redraw on resize',first.replace(a,on),b''
    yield 'no redraw no option',first,b''
    yield 'only 3 visible cells then erase line',first.replace(b' '*77,b'\x1b[K'),paint
    yield 'skip to last column cursor only',first.replace(b' '*77,b'\x1b[80G'),paint
    yield 'skip then write at 80',first.replace(b' '*77,b'\x1b[80GX'),paint
    yield 'skip then write at 79',first.replace(b' '*77,b'\x1b[79GX'),paint
    yield 'erase last printed cell',first.replace(b' '*77,b' '*77+b'\x1b[80G\x1b[K'),paint
    yield 'SGR only after OLD',first.replace(b' '*77,b'\x1b[34m\x1b[0m'),paint
    yield 'ANSI color and space padding',first.replace(b' '*77,b'\x1b[34m'+b' '*77+b'\x1b[0m'),paint
    yield 'repaint climbs two rows',first,paint.replace(b'\x1b[A',b'\x1b[2A')
    yield 'climb two when no wrap',first.replace(b' '*77,b' '*76),paint.replace(b'\x1b[A',b'\x1b[2A')
    yield 'fish suffix unchanged',old,new
    yield 'fish suffix one opt-in',old.replace(b'click_events=1',b'click_events=1;redraw=1'),new
    yield 'fish suffix extra A',b'\x1b]133;A;redraw=1\x07'+old,new
    yield 'fish suffix late opt-in',old,new.replace(b'click_events=1',b'click_events=1;redraw=1')
    yield 'fish suffix early opt-in then off',b'\x1b]133;A;redraw=1\x07'+old.replace(b'click_events=1',b'click_events=1;redraw=0'),new

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--replay',required=True,type=Path)
    a.add_argument('--library-only',action='store_true')
    a.add_argument('--rex',default=shutil.which('rex') or '/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex')
    a.add_argument('--csv',required=True,type=Path)
    opts=a.parse_args()
    shape=(80,80,79,'','',24,24)
    result=[]
    with tempfile.TemporaryDirectory(prefix='rex-controls-') as tmp:
        t=TestSession(opts.rex,Path(tmp).resolve())
        try:
            for i,(title,first,paint) in enumerate(tests()):
                pair=(first,paint)
                lib=library(opts.replay.resolve(),shape,pair)
                states=lib if opts.library_only else t.test('check-%02d'%i,shape,pair)
                d={'case':title,**{k:v for k,v in exported(shape,states).items() if k.startswith(('initial_','resized_','repainted_'))}}
                if not opts.library_only:d['matches_lib']=int(states==lib)
                result.append(d)
                print(title,d['resized_row'],d['resized_text'],'->',d['repainted_text'], 'DIFFERENT' if states!=lib else '',flush=True)
                if len(t.ids)==5:t.close()
        finally:t.close()
    with opts.csv.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]))
        w.writeheader()
        w.writerows(result)
if __name__=='__main__':main()
