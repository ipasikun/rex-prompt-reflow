#!/usr/bin/env python3
"""Rex OSC 133 test. Python 3.10+, POSIX. Default operation creates and
closes one *new* local test session. No capture of existing sessions.
Optional --replay ./replay compares every step with libghostty-vt 1.0.2."""
import argparse, csv, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

# Synthetic ASCII output. The application deliberately performs no printing on
# SIGWINCH. Only after capturing the resized state do we request a repaint.
def streams(case):
    width, length, target, mode, fill, height, newheight = case
    def draw(label, n, f=b" ", attr=mode):
        if attr=="none":
            a=b=b""
        else:
            a=b"\x1b]133;A"+attr.encode()+b"\x07"
            b=b"\x1b]133;B\x07"
        return a+label.ljust(n,f)+b"\r\n> "+b
    initial=b"OUT\r\n"+draw(b"OLD",length,fill.encode())
    paint=b"\r\x1b[A\x1b[J"+draw(b"NEW",target)
    return initial,paint

# Child reads single keys in raw mode. Query the cursor with DSR 6, a read-only
# terminal request. Stage acknowledgements go to disk, never to the PTY.
def child(work):
    import tty
    tty.setraw(0)
    def put(content):
        with (work/'ack').open('a') as f: print(content,file=f)
    put('ready')
    while True:
        key=os.read(0,1)
        if not key: return
        if key==b'i':os.write(1,(work/'initial').read_bytes())
        elif key==b'r':os.write(1,(work/'paint').read_bytes())
        elif key!=b'c':continue
        os.write(1,b'\x1b[6n')
        buf=b''
        while not buf.endswith(b'R') and len(buf)<32:buf+=os.read(0,1)
        m=re.fullmatch(rb'\x1b\[(\d+);(\d+)R',buf)
        if not m: raise ValueError('Unexpected CPR')
        sz=os.get_terminal_size(1)
        put(json.dumps([int(m[1]),int(m[2]),sz.columns,sz.lines]))

def cases():
    for length, dest in [(80,81),(80,80),(80,79),(79,79),(79,78),(78,79),(78,78),(78,77),(75,75),(76,75),(80,75),(80,40),(80,39),(40,40),(41,40),(12,12),(13,12)]:
        yield 80,length,dest,';click_events=1',' ',24,24
    for mode in ['none','',';redraw=0',';redraw=last',';redraw=1',';click_events=1;redraw=1']:
        yield 80,80,79,mode,' ',24,24
    for w in [40,75,120,160]:
        for n in [w-1,w]:
            for mode in [';click_events=1',';click_events=1;redraw=1']:
                yield w,n,w-1,mode,' ',24,24
    for n,dest in [(79,79),(80,79),(79,78),(80,39)]:
        yield 80,n,dest,';click_events=1','.',24,24
    for dw,dh in [(0,1),(0,-1),(-1,1),(-1,-1)]:
        yield 80,80,80+dw,';click_events=1',' ',24,24+dh
    for length,dest in [(80,79),(80,40),(80,39),(79,78),(76,75)]:
        yield 80,length,dest,';click_events=1;redraw=1',' ',24,24
    yield 80,80,79,';click_events=1;redraw=0',' ',24,24

def library(exe,case,pair):
    w,n,d,mode,fill,h,h2=case
    raw=subprocess.check_output([str(exe),str(w),str(h),str(d),str(h2),*pair],timeout=10)
    ans=[]
    for ln in raw.decode().splitlines():
        stage,y,x,screen=ln.split('\t',3)
        ans.append([int(y),int(x),screen.replace('\\n','\n')])
    return ans

def exported(case,triplet):
    w,n,d,mode,fill,h,h2=case
    record=dict(start=w,written=n,target=d,rows=h,new_rows=h2,mode=mode.lstrip(';') or 'A/B',fill='space' if fill==' ' else 'dot')
    for phase,(y,x,s) in zip(['initial','resized','repainted'],triplet):
        record[phase+'_row']=y
        record[phase+'_col']=x
        record[phase+'_text']=s.replace('\n','\\n')
    record['old_retained']=int('OLD' in triplet[-1][2])
    return record

class TestSession:
    def __init__(self,rex,root):
        self.cli=rex
        self.root=root
        self.session=None
        self.ids=[]
        self.label='resize-probe-'+os.urandom(3).hex()
    def run(self,*args):
        return subprocess.check_output([self.cli,'--autostart=false',*args],text=True,timeout=15)
    def info(self,*args):return json.loads(self.run(*args))
    def start(self,name,pair):
        p=self.root/name
        p.mkdir()
        (p/'initial').write_bytes(pair[0])
        (p/'paint').write_bytes(pair[1])
        arg=['new',self.label,'--window',name] if not self.session else ['window','new','-s',self.session,name,'--focus=false']
        v=self.info(*arg,'-c',str(self.root),'--json','--shell=none','--',sys.executable,'-I','-B',str(Path(__file__).resolve()),'--child',str(p))
        if self.session: win=v
        else:
            self.session=v['session_id']
            win=v['initial_windows'][0]
        b=win['block_ids'][0]
        self.ids.append(b)
        self.wait(p,1)
        return b,p
    @staticmethod
    def wait(p,count):
        end=time.monotonic()+12
        while time.monotonic()<end:
            if (p/'ack').exists():
                lines=(p/'ack').read_text().splitlines()
                if len(lines)>=count:return lines[count-1]
            time.sleep(.015)
        raise TimeoutError('No child or cursor acknowledgement')
    def resize(self,b,w,h):
        self.run('block','call','-b',b,'resize',json.dumps(dict(columns=w,rows=h)))
    def stage(self,b,p,key,idx,w,h):
        self.run('send-key','-b',b,key)
        y,x,cols,rows=json.loads(self.wait(p,idx+2))
        if (cols,rows)!=(w,h):raise RuntimeError('Wrong size. Keep test panes detached.')
        return [y,x,self.run('capture','-b',b,'--trim').rstrip()]
    def test(self,name,case,pair):
        w,n,d,mode,fill,h,h2=case
        b,p=self.start(name,pair)
        self.resize(b,w,h)
        before=self.stage(b,p,'i',0,w,h)
        self.resize(b,d,h2)
        frozen=self.stage(b,p,'c',1,d,h2)
        after=self.stage(b,p,'r',2,d,h2)
        return [before,frozen,after]
    def close(self):
        if not self.session:return
        d=self.info('session','inspect',self.session,'--json')
        owned={b['block_id'] for w in d['windows'] for l in w['layers'] for b in l['blocks']}
        if d['label']!=self.label or owned!=set(self.ids):
            raise RuntimeError('Layout changed; leaving test session intact')
        self.run('kill',self.session)
        self.ids.clear()
        self.session=None

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--child',type=Path,help=argparse.SUPPRESS)
    a.add_argument('--rex',default=shutil.which('rex') or '/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex')
    a.add_argument('--replay',type=Path,help='compiled replay.c')
    a.add_argument('--library-only',action='store_true')
    a.add_argument('--full',action='store_true',help='test the full matrix rather than 3 key cases')
    a.add_argument('--csv',type=Path,help='new CSV output path')
    args=a.parse_args()
    if args.child:return child(args.child)
    if args.library_only and not args.replay:a.error('need --replay')
    plan=list(cases())
    if not args.full:plan=[plan[3],plan[2],(80,80,79,';click_events=1;redraw=1',' ',24,24)]
    results=[]
    mismatches=0
    with tempfile.TemporaryDirectory(prefix='rex-lab-') as tmp:
        session=TestSession(args.rex,Path(tmp).resolve())
        try:
            for i,case in enumerate(plan):
                pair=streams(case)
                lib=library(args.replay.resolve(),case,pair) if args.replay else None
                states=lib if args.library_only else session.test('case-%02d'%i,case,pair)
                r=exported(case,states)
                if lib and not args.library_only:
                    r['matches_lib']=int(states==lib)
                    if not r['matches_lib']:
                        print('Difference',case,states,lib,flush=True)
                        mismatches+=1
                results.append(r)
                print(i+1,case[:4],r['resized_row'],r['repainted_text'][:100],flush=True)
                if len(session.ids)>=6:session.close()
        finally:session.close()
    if args.csv:
        with args.csv.open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(results[0]))
            w.writeheader()
            w.writerows(results)
    print(len(results),'cases;',sum(r['old_retained'] for r in results),'retained OLD')
    if args.replay and not args.library_only:print(mismatches,'comparison differences')
    if mismatches:sys.exit(1)
if __name__=='__main__': main()
