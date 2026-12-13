"""Run real interactive shells inside detached Rex panes. POSIX + Python 3.10+.
Use the same package directory as probe.py. No commands are sent to a shell.
Optional --tide uses copies of this reporter's existing trusted Tide config."""
from probe import TestSession
import csv, json, os, re, shutil, sys, subprocess, tempfile, argparse, time
from pathlib import Path

def clean_capture(t,b):
    return t.run('capture','-b',b,'--trim').rstrip()

def shell(t,p,kind,n,fix):
    p.mkdir()
    env=['--env','XDG_CONFIG_HOME='+str(p),'--env','XDG_CACHE_HOME='+str(p),'--env','XDG_DATA_HOME='+str(p),'--env','ZDOTDIR='+str(p)]
    if kind=='fish':
        cmd=r'''function fish_prompt
    printf "%-*s\n❯ " (math "min($COLUMNS, LENGTH)") "~"
end
function repaint_on_resize --on-signal WINCH
    commandline -f repaint
end'''.replace('LENGTH',str(n))
        if fix:cmd+=r'''
function mark --on-event fish_prompt
    printf "\e]133;A;redraw=1\a"
end'''
        prog=[shutil.which('fish') or '/opt/homebrew/bin/fish','-N','-i','-P','-C',cmd]
    elif kind=='zsh':
        # Only the new temp directory contains .zshrc. Do not load global RC files.
        cmd=r"""unset HISTFILE
SAVEHIST=0
setopt promptsubst
p='~'
integer -r cap=LENGTH
function firstline { printf "%-*s" "$(( COLUMNS < cap ? COLUMNS : cap ))" "$p"; }
PS1=$'%{\e]133;A;click_events=1FLAG\a%}''$(firstline)'$'\n❯ %{\e]133;B\a%}'
""".replace('LENGTH',str(n)).replace('FLAG',';redraw=1' if fix else '')
        (p/'.zshrc').write_text(cmd)
        prog=['/bin/zsh','-d','-i']
    elif kind=='tide':
        shutil.copytree(Path.home()/'.config/fish',p/'fish')
        prog=[shutil.which('fish') or '/opt/homebrew/bin/fish','-ilP']
        if not fix:prog+=['-C','functions -e __rex_prompt_redraw']
    else:raise ValueError(kind)
    first=['new',t.label,'--window',p.name] if not t.session else ['window','new','-s',t.session,p.name,'--focus=false']
    data=t.info(*first,'--json','-c',str(Path.home()),'--shell=none',*env,'--',*prog)
    if t.session:win=data
    else:
        t.session=data['session_id']
        win=data['initial_windows'][0]
    b=win['block_ids'][0]
    t.ids.append(b)
    return b

def run(t,p,kind,n,cols,fix):
    b=shell(t,p,kind,n,fix)
    for _ in range(70):
        if clean_capture(t,b)=='~\n❯':break
        time.sleep(.06)
    else:raise RuntimeError('Initial prompt mismatch in '+p.name+repr(clean_capture(t,b)[:180]))
    time.sleep(.28)
    dim=t.info('block','call','-b',b,'size')
    if (dim['columns'],dim['rows'])!=(80,24):raise RuntimeError('Expected 80x24')
    before=t.run('capture','-b',b,'--format=vt')
    top=re.sub(r'\x1b\[[0-9;:]*[A-Za-z]','',before.split('\n')[0])
    if not (len(top)==n and top.rstrip()=='~'):raise RuntimeError('Expected '+str(n)+' cells, got '+repr(top))
    t.resize(b,cols,24)
    time.sleep(.30)
    screen=clean_capture(t,b)
    dim=t.info('block','call','-b',b,'size')
    if (dim['columns'],dim['rows'])!=(cols,24):raise RuntimeError('Test pane has unexpected size')
    if screen!=clean_capture(t,b):raise RuntimeError('Unstable screen '+p.name)
    return dict(shell=kind,written=n,target=cols,opt_in=int(fix),path_count=screen.count('~'),arrow_count=screen.count('❯'),text=screen.replace('\n','\\n'))

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--rex',default=shutil.which('rex') or '/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex')
    a.add_argument('--tide',action='store_true',help='requires reporter-specific trusted fish config')
    a.add_argument('--csv',type=Path,required=True)
    opts=a.parse_args()
    plan=[(k,n,d,f) for k in ('fish','zsh') for n,d in [(80,81),(80,80),(80,79),(79,79),(79,78),(78,78),(78,77),(76,75),(75,75),(75,74),(41,40),(40,40),(80,40),(80,39),(80,26)] for f in (False,True)]
    if opts.tide:plan += [('tide',80,d,f) for d in [81,79,75,40,39] for f in (False,True)]
    rows=[]
    with tempfile.TemporaryDirectory(prefix='rex-fresh-') as tmp:
        t=TestSession(opts.rex,Path(tmp).resolve())
        try:
            for i,item in enumerate(plan):
                result=run(t,t.root/('fresh-%02d'%i),*item)
                print(result,flush=True)
                rows.append(result)
                if len(t.ids)>=6:t.close()
        finally:t.close()
    with opts.csv.open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
if __name__=='__main__':main()
