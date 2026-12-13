"""Repeat the old-width edge case with fresh fish and zsh panes. Sends synthetic x's to the
new test prompts, never submits them. Uses shell_cases.py and probe.py."""
from shell_cases import shell,clean_capture,TestSession
from pathlib import Path
import argparse,shutil,time,tempfile,csv
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rex',default=shutil.which('rex') or '/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex')
    p.add_argument('--csv',required=True,type=Path)
    args=p.parse_args()
    result=[]
    with tempfile.TemporaryDirectory(prefix='rex-edit-') as tmp:
        t=TestSession(args.rex,Path(tmp).resolve())
        try:
            for kind in ['fish','zsh']:
                for repeat in range(3):
                    fix=False
                    for d,n in [(79,77),(79,78),(78,78),(75,78)]:
                        b=shell(t,t.root/('edit-%d'%len(result)),kind,8,fix)
                        for j in range(60):
                            if clean_capture(t,b)=='~\n❯':break
                            time.sleep(.10)
                        else:raise RuntimeError('initial prompt')
                        dim=t.info('block','call','-b',b,'size')
                        assert (dim['columns'],dim['rows'])==(80,24)
                        t.run('send','-b',b,'x'*n)
                        time.sleep(.25)
                        before=clean_capture(t,b)
                        assert before=='~\n❯ '+'x'*n,repr(before)
                        t.resize(b,d,24)
                        time.sleep(.30)
                        newdim=t.info('block','call','-b',b,'size')
                        assert (newdim['columns'],newdim['rows'])==(d,24)
                        after=clean_capture(t,b)
                        assert clean_capture(t,b)==after
                        r=dict(repeat=repeat+1,shell=kind,opt_in=int(fix),written=8,target=d,input_x=n,paths=after.count('~'),arrows=after.count('❯'),displayed_x=after.count('x'),text=after.replace('\n','\\n'))
                        result.append(r)
                        print(r,flush=True)
                        if len(t.ids)==4:t.close()
        finally:t.close()
    with args.csv.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]))
        w.writeheader()
        w.writerows(result)
if __name__=='__main__':main()
