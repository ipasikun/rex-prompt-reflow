"""Check the packaged CSVs without running Rex or launching a terminal."""
from pathlib import Path
import csv,hashlib
base=Path(__file__).resolve().parents[1] / 'data'
def rows(s):
    with (base/s).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))
def check(ok,what):
    if not ok:raise ValueError(what)
def main():
    for f,n in [('vt-rex',53),('controls',24),('resets',24),('edge',24)]:
        r=rows(f+'.csv')
        check(len(r)==n and all(x['matches_lib']=='1' for x in r),f)
        if f=='edge':continue
        for v in ('1.0.1','1.1.0'):
            lib=rows('releases/'+('standalone' if f=='vt-rex' else f)+'-'+v+'.csv')
            check([{k:v for k,v in x.items() if k!='matches_lib'} for x in r]==lib,f+v)
    check(rows('standalone.csv')==rows('releases/standalone-1.1.0.csv'),'reference')
    for r in rows('vt-rex.csv'):
        n,d=int(r['written']),int(r['target'])
        shift=0 if 'redraw=1' in r['mode'] else (n-1)//d
        check(int(r['resized_row'])==int(r['initial_row'])+shift and int(r['old_retained'])==int(shift>0),r)
    for r in rows('shells.csv'):
        n,d=int(r['written']),int(r['target'])
        shift=0 if int(r['opt_in']) else (n-1)//d
        check(r['text']==('~'+'\\n'*shift if shift else '')+'~\\n❯',r)
    check(len(rows('shells.csv'))==70,'real prompts')
    for name,num in [('input.csv',24),('input_sweep.csv',60),('input_repeat.csv',24)]:
        rs=rows(name)
        check(len(rs)==num,name)
        for r in rs:
            n,d=int(r['input_x']),int(r.get('target',75))
            doubled=r['opt_in']=='0' and n+2>=d and not (n==78 and r['shell']=='zsh')
            check(int(r['paths'])==1+int(doubled) and int(r['displayed_x'])==n and r['arrows']=='1',r)
    for file,count in [('repeated.csv',66),('relay.csv',55)]:
        rs=rows(file)
        check(len(rs)==count,file)
        for r in rs:
            default=[1,1,2,3,4,5,6,7,7,8,9][int(r['step'])]
            check(int(r['paths'])==(1 if r['mode'] in ('early','1','RIS') else default) and int(r['arrows'])==1,r)
            if file=='relay.csv':check(int(r['markers_so_far'])==int(r['step'])+1,r)
    for v in ('1.0.1','1.0.2','1.1.0'):
        check(rows('releases/reset-'+v+'.csv')==rows('reset_min.csv'),v)
    for r in rows('experiment/reset-vt-1.1.0-patched.csv'):
        check(list(r.values())[1:]==['4','4','3'],r)
    for v,path in [('1.0.0','releases/sweep-1.0.0.csv'),('1.0.1','releases/sweep-1.0.1.csv'),('1.0.2','sweep.csv'),('1.1.0','sweep-1.1.0.csv')]:
        for mode in ('0','1'):
            block=[r for r in rows(path) if r['redraw']==mode]
            check(len(block)==8 and sum(int(r['cases']) for r in block)==92048,v+mode)
            for r in block:
                w=int(r['start'])
                over=sum(n>d for n in range(3,w+1) for d in range(8,w+5))
                check(int(r['cases'])==(w-2)*(w-3) and int(r['overflow'])==over,r)
                check(int(r['old_remains'])==(over if mode=='0' or v=='1.0.0' else 0),r)
    with (base/'releases/cases-1.1.0.csv').open(encoding='utf-8',newline='') as data:
        count=0
        for r in csv.DictReader(data):
            shift=0 if int(r['redraw']) else (int(r['written'])-1)//int(r['target'])
            check(int(r['cursor_row_before_repaint'])==3+shift and bool(int(r['old_remains']))==(shift>0) and r['model_match']=='1',r)
            count+=1
        check(count==184096,'row count')
    for name in ('states','input-states'):
        for r in rows('screens/'+name+'.csv'):
            f=base/'screens'/r['frame']
            if r['frame'] and f.is_file():check(hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256'],r['frame'])
    print('OK: 125 paired, 70 idle shell, 108 input, 11 repeated runs, 4 library matrices; 184096 detailed 1.1.0 rows')
if __name__=='__main__':main()
