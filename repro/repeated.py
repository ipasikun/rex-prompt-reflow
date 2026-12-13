"""Repeat the original ten sizes with no-reset and reset controls.
Use isolated test panes only. No shell input or config changes."""
from probe import TestSession
import tempfile,time,shutil,csv,argparse,json,subprocess
from pathlib import Path
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--csv',type=Path,required=True)
    ap.add_argument('--rex',default=shutil.which('rex') or '/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex')
    a=ap.parse_args()
    modes={'fresh':r'','RIS':r'printf "\ec"','clear':r'printf "\e[2J\e[H"','DECSTR':r'printf "\e[!p"','early':r'printf "\e]133;A;redraw=1\a"','RIS_off':r'printf "\ec\e]133;A;redraw=0\a"'}
    details=[]
    with tempfile.TemporaryDirectory(prefix='rex-rows-') as temp:
        t=TestSession(a.rex,Path(temp).resolve())
        try:
            for name,prefix in modes.items():
                p=t.root/name
                p.mkdir()
                first=['new',t.label,'--window',name] if not t.session else ['window','new','-s',t.session,name,'--focus=false']
                env=[]
                for key in ('XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME'):env+=['--env',key+'='+str(p)]
                cmd=prefix+r'''
function fish_prompt
    printf "%-*s\n❯ " $COLUMNS "~"
end
function repaint_on_resize --on-signal WINCH
    commandline -f repaint
end'''
                v=t.info(*first,'--json','--shell=none','-c',str(p),*env,'--',shutil.which('fish') or '/opt/homebrew/bin/fish','-N','-i','-P','-C',cmd)
                if t.session:win=v
                else:
                    t.session=v['session_id']
                    win=v['initial_windows'][0]
                b=win['block_ids'][0]
                t.ids.append(b)
                def cap():return t.run('capture','-b',b,'--trim').rstrip()
                for j in range(40):
                    if cap()=='~\n❯':break
                    time.sleep(.10)
                else:raise RuntimeError(name+' startup')
                t.resize(b,80,30)
                time.sleep(.3)
                for i,col in enumerate([80,88,79,78,76,74,73,71,88,77,70]):
                    if i:t.resize(b,col,30)
                    time.sleep(.18)
                    snap=cap()
                    dim=t.info('block','call','-b',b,'size')
                    if (dim['columns'],dim['rows'])!=(col,30):raise RuntimeError('unexpected client resize')
                    details.append(dict(mode=name,step=i,cols=col,paths=snap.count('~'),arrows=snap.count('❯'),text=snap.replace('\n','\\n')))
                print(name,[r['paths'] for r in details[-11:]],flush=True)
        finally:t.close()
    with a.csv.open('x',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(details[0]))
        wr.writeheader()
        wr.writerows(details)
if __name__=='__main__':main()
