"""Query the cursor before a width change. Only synthetic input is sent.
The PTY relay consumes its own cursor queries without passing replies to ZLE/fish."""
from probe import TestSession
from pathlib import Path
import os, sys, pty, tty, select, termios, signal, time, re, csv, argparse, shutil, tempfile
def child(p,kind,n):
    tty.setraw(0)
    dims=termios.tcgetwinsize(0)
    pid,fd=pty.fork()
    if not pid:
        termios.tcsetwinsize(0,dims)
        env=dict(os.environ,XDG_CONFIG_HOME=str(p),XDG_DATA_HOME=str(p),XDG_CACHE_HOME=str(p),ZDOTDIR=str(p))
        if kind=='fish':
            cmd=r'''function fish_prompt
    printf "%-8s\n❯ " "~"
end
function repaint_on_resize --on-signal WINCH
    commandline -f repaint
end'''
            fish=shutil.which('fish') or '/opt/homebrew/bin/fish'
            os.execve(fish,['fish','-N','-i','-P','-C',cmd],env)
        else:
            (p/'.zshrc').write_text(r"""unset HISTFILE
SAVEHIST=0
PS1=$'%{\e]133;A;click_events=1\a%}~       \n❯ %{\e]133;B\a%}'
""")
            os.execve('/bin/zsh',['zsh','-d','-i'],env)
    def read_data():
        data=os.read(fd,65536)
        if not data:raise RuntimeError('PTY EOF')
        return data
    def cursor():
        os.write(1,b'\x1b[6n')
        s=b''
        while not s.endswith(b'R') and len(s)<30:s+=os.read(0,1)
        m=re.fullmatch(rb'\x1b\[(\d+);(\d+)R',s)
        if not m:raise RuntimeError('CPR not received')
        return ','.join(str(int(m[i])) for i in (1,2))
    def send_screen(data):
        while data:data=data[os.write(1,data):]
    def pump(until):
        while time.monotonic()<until:
            ready,_,_=select.select([0,fd],[],[],.035)
            for f in ready:
                if f==0:os.write(fd,os.read(0,2048))
                else:send_screen(read_data())
    def note(s):
        with (p/'ack').open('a') as f:print(s,file=f)
    try:
        pump(time.monotonic()+1)
        os.write(fd,b'x'*n)
        pump(time.monotonic()+.45)
        note('before,'+cursor())
        while termios.tcgetwinsize(0)==dims:time.sleep(.01)
        # The child PTY is still at the old size. Now measure the outer PTY.
        note('frozen,'+cursor())
        termios.tcsetwinsize(fd,termios.tcgetwinsize(0))
        pump(time.monotonic()+.45)
        note('after,'+cursor())
        while True:time.sleep(1)
    finally:os.close(fd)
def main():
    if len(sys.argv)>1 and sys.argv[1]=='--child':return child(Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--rex',default=shutil.which('rex') or '/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex')
    a.add_argument('--csv',type=Path,required=True)
    args=a.parse_args()
    rows=[]
    with tempfile.TemporaryDirectory(prefix='rex-cursor-') as tmp:
        t=TestSession(args.rex,Path(tmp).resolve())
        try:
            for sh in ('fish','zsh'):
                for n in (72,73,77,78):
                    p=t.root/(sh+str(n));p.mkdir()
                    arg=['new',t.label,'--window',p.name] if not t.session else ['window','new','-s',t.session,p.name,'--focus=false']
                    d=t.info(*arg,'-c',str(p),'--json','--shell=none','--',sys.executable,'-B',str(Path(__file__).resolve()),'--child',str(p),sh,str(n))
                    if t.session:win=d
                    else:t.session=d['session_id'];win=d['initial_windows'][0]
                    b=win['block_ids'][0];t.ids.append(b)
                    t.wait(p,1)
                    assert t.info('block','call','-b',b,'size')['columns']==80
                    before=t.run('capture','-b',b,'--trim').rstrip()
                    assert before=='~\n❯ '+'x'*n,repr(before)
                    t.resize(b,75,24)
                    t.wait(p,3)
                    after=t.run('capture','-b',b,'--trim').rstrip()
                    assert t.info('block','call','-b',b,'size')['columns']==75
                    line=[sh,n]+[int(v) for s in (p/'ack').read_text().splitlines() for v in s.split(',')[1:]]+[after.count('~'),after.count('x')]
                    print(line,flush=True);rows.append(line)
                t.close()
        finally:t.close()
    with args.csv.open('x',newline='') as dest:
        w=csv.writer(dest);w.writerow(['shell','input_x','before_y','before_x','frozen_y','frozen_x','after_y','after_x','paths','displayed_x']);w.writerows(rows)
if __name__=='__main__':main()
