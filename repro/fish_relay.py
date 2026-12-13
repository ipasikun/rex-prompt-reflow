"""Controlled A/B: forward a private test fish's output, changing just the
OSC 133 A option before it reaches a new Rex pane. Never reads a working
shell. No user keystrokes are required. Temporary files contain counts only.
Needs macOS / POSIX, Python >=3.11, fish 4.9.3 and a local Rex server."""
import os, sys, signal, pty, re, select, termios, tty, time, tempfile
from pathlib import Path
import argparse, json, csv, shutil
from probe import TestSession
MARK=b'\x1b]133;A;click_events=1\x1b\\'
SCRIPT=r"""function fish_prompt
    printf "%-*s\n❯ " $COLUMNS "~"
end
function repaint_on_resize --on-signal WINCH
    commandline -f repaint
end"""

def child(path,mode,fish):
    tty.setraw(0)
    dims=termios.tcgetwinsize(0)
    pid,fd=pty.fork()
    if pid==0:
        termios.tcsetwinsize(0,dims)
        env=dict(os.environ, XDG_CONFIG_HOME=str(path),XDG_DATA_HOME=str(path),XDG_CACHE_HOME=str(path))
        os.execve(fish,['fish','-N','-i','-P','-C',SCRIPT],env)
    def resize(sig,frame):
        termios.tcsetwinsize(fd,termios.tcgetwinsize(0))
    signal.signal(signal.SIGWINCH,resize)
    replacement=MARK if mode=='pass' else MARK[:-2]+b';redraw='+mode.encode()+MARK[-2:]
    pending=b''
    try:
        while True:
            rd,_,_=select.select([0,fd],[],[],.05)
            for x in rd:
                data=os.read(x,65536)
                if not data:return
                if x==0:
                    os.write(fd,data)
                    continue
                pending+=data
                # Preserve a partial marker across read boundaries.
                keep=max((n for n in range(1,len(MARK)) if pending.endswith(MARK[:n])),default=0)
                send=pending[:len(pending)-keep]
                pending=pending[len(pending)-keep:]
                count=send.count(MARK)
                if count:
                    with (path/'events').open('a') as f:
                        for _ in range(count):print(termios.tcgetwinsize(fd)[1],file=f)
                if send:
                    block=send.replace(MARK,replacement)
                    while block:block=block[os.write(1,block):]
    finally:os.close(fd)

def test(t,mode,idx,fish):
    p=t.root/('relay-%d'%idx)
    p.mkdir()
    arg=['new',t.label,'--window',p.name] if not t.session else ['window','new','-s',t.session,p.name,'--focus=false']
    d=t.info(*arg,'-c',str(p),'--json','--shell=none','--',sys.executable,'-B',str(Path(__file__).resolve()),'--child',str(p),mode,fish)
    if t.session:win=d
    else:
        t.session=d['session_id']
        win=d['initial_windows'][0]
    b=win['block_ids'][0]
    t.ids.append(b)
    events=p/'events'
    rows=[]
    for i,width in enumerate([80,88,79,78,76,74,73,71,88,77,70]):
        if i:t.resize(b,width,24)
        for _ in range(200):
            if events.exists() and events.read_text().splitlines()[-1:]==[str(width)]:break
            time.sleep(.025)
        else:raise TimeoutError('fish marker missing at width '+str(width))
        time.sleep(.18)
        dim=t.info('block','call','-b',b,'size')
        if (dim['columns'],dim['rows'])!=(width,24):raise RuntimeError('size mismatch')
        value=t.run('capture','-b',b,'--trim').rstrip()
        if not re.fullmatch('[~\\n]+❯',value):raise RuntimeError('unexpected screen')
        rows.append(dict(run=idx,mode=mode,step=i,cols=width,paths=value.count('~'),arrows=value.count('❯'),markers_so_far=len(events.read_text().splitlines())))
    print(mode,[r['paths'] for r in rows],len(events.read_text().splitlines()),flush=True)
    return rows

def main():
    if len(sys.argv)>1 and sys.argv[1]=='--child':
        return child(Path(sys.argv[2]),sys.argv[3],sys.argv[4])
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rex',default=shutil.which('rex') or '/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex')
    ap.add_argument('--csv',required=True,type=Path)
    a=ap.parse_args()
    rows=[]
    with tempfile.TemporaryDirectory(prefix='rex-relay-') as root:
        t=TestSession(a.rex,Path(root).resolve())
        try:
            for idx,mode in enumerate(['pass','1','0','1','pass']):
                rows.extend(test(t,mode,idx,shutil.which('fish') or '/opt/homebrew/bin/fish'))
        finally:t.close()
    with a.csv.open('x',newline='') as dest:
        writer=csv.DictWriter(dest,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
if __name__=='__main__':main()
