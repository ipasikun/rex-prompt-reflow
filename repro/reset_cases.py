"""Use an isolated VT replay to test initialization versus a full reset.
Do not send these control sequences to working terminals."""
from probe import TestSession,library,exported,streams
from pathlib import Path
import argparse,tempfile,csv,shutil
from trace_replay import old,new

def tests():
    shape=(80,80,79,';click_events=1',' ',24,24)
    first,paint=streams(shape)
    reset=b'\x1bc'
    soft=b'\x1b[!p'
    clear=b'\x1b[2J\x1b[H'
    on=b'\x1b]133;A;redraw=1\x07'
    off=b'\x1b]133;A;redraw=0\x07'
    for title,seq in [('fresh',b''),('cleared',clear),('soft reset',soft),('full reset',reset),('off then full reset',off+reset),('full reset then off',reset+off),('off then soft reset',off+soft),('on then soft reset',on+soft),('on then off',on+off),('off then on',off+on),('alt buffer round trip',b'\x1b[?1049h\x1b[?1049l'),('full reset then clear',reset+clear)]:
        yield title,seq+first,paint
    yield 'fish default',old,new
    yield 'fish after full reset',reset+old,new
    yield 'fish after clear',clear+old,new
    yield 'fish after full reset with off',reset+old.replace(b'click_events=1',b'click_events=1;redraw=0'),new
    yield 'unmarked after full reset',reset+streams((80,80,79,'none',' ',24,24))[0],streams((80,80,79,'none',' ',24,24))[1]
    yield 'full reset no repaint',reset+first,b''
    yield 'fresh no repaint',first,b''
    yield 'full reset redraw=last',reset+first.replace(b'click_events=1',b'click_events=1;redraw=last'),paint
    yield 'full reset redraw=0',reset+first.replace(b'click_events=1',b'click_events=1;redraw=0'),paint
    yield 'full reset explicit A/B',reset+first.replace(b';click_events=1',b''),paint
    yield 'full reset output C',reset+first+b'\x1b]133;C\x07RUNNING',b''
    yield 'full reset then no option flat',reset+first.replace(b' '*77,b''),b''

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
