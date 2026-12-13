// cc -std=c11 -O2 -I"$SDK/Headers" sweep.c "$SDK/libghostty-vt.a" -o sweep
// ./sweep > sweep.csv   # summary by starting width, content and mode
// ./sweep --all > cases.csv   # every case
#include <ghostty/vt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void check(GhosttyResult r) {
    if (r != GHOSTTY_SUCCESS) { fprintf(stderr,"libghostty-vt: %d\n",r); exit(2); }
}
static void write_vt(GhosttyTerminal t,const char *b) {
    ghostty_terminal_vt_write(t,(const uint8_t*)b,strlen(b));
}
static int row(GhosttyTerminal t) {
    uint16_t y;
    check(ghostty_terminal_get(t,GHOSTTY_TERMINAL_DATA_CURSOR_Y,&y));
    return y+1;
}
static int render(GhosttyTerminal t,char *s,size_t limit) {
    GhosttyFormatter f;
    size_t n;
    check(ghostty_formatter_terminal_new(NULL,&f,t));
    check(ghostty_formatter_format_buf(f,(uint8_t*)s,limit-1,&n));
    ghostty_formatter_free(f);
    s[n]=0;
    return (int)n;
}
int main(int argc,char **argv){
    const int cols[]={40,80,120,160};
    const char *flags[]={";click_events=1",";click_events=1;redraw=1"};
    const int verbose=argc==2 && strcmp(argv[1],"--all")==0;
    puts(verbose?"start,fill,redraw,written,target,cursor_row_before_repaint,old_remains,clean,model_match":"start,fill,redraw,cases,fit,overflow,old_remains,clean,model_mismatches");
    for (int i=0;i<4;i++) for(int j=0;j<2;j++) for(int k=0;k<2;k++) {
        int w=cols[i], n=0, fit=0, overflow=0, retained=0, clean=0, mismatch=0;
        char fill=j?'.':' ';
        const char *kind=j?"dot":"space";
        for(int l=3;l<=w;l++) for(int dest=8;dest<=w+4;dest++) {
            char line[200]="OLD",buf[8192],seq[512];
            memset(line+3,fill,l-3); line[l]=0;
            GhosttyTerminal t;
            check(ghostty_terminal_new(NULL,&t,w,32));
            snprintf(seq,sizeof seq,"OUT\r\n\033]133;A%s\007%s\r\n> \033]133;B\007",flags[k],line);
            write_vt(t,seq);
            if(row(t)!=3)return 3;
            check(ghostty_terminal_resize(t,dest,32,8,16));
            int y=row(t);
            // Same repaint strategy for every width. It assumes two prompt rows.
            snprintf(seq,sizeof seq,"\r\033[A\033[J\033]133;A%s\007%-*s\r\n> \033]133;B\007",flags[k],dest,"NEW");
            write_vt(t,seq);
            int len=render(t,buf,sizeof buf);
            while(len && strchr(" \n\r",buf[len-1]))buf[--len]=0;
            int old=strstr(buf,"OLD")!=NULL;
            int good=!strcmp(buf,"OUT\nNEW\n>");
            int extra=k?0:(l-1)/dest;
            int ok=(y==3+extra && old==(extra>0) && good==(extra==0));
            if(!ok && mismatch<3)fprintf(stderr,"mismatch W=%d L=%d D=%d %s flag=%d y=%d old=%d good=%d [%s]\n",w,l,dest,kind,k,y,old,good,buf);
            n++; fit+=l<=dest; overflow+=l>dest; retained+=old; clean+=good; mismatch+=!ok;
            if(verbose)printf("%d,%s,%d,%d,%d,%d,%d,%d,%d\n",w,kind,k,l,dest,y,old,good,ok);
            ghostty_terminal_free(t);
        }
        if(!verbose)printf("%d,%s,%d,%d,%d,%d,%d,%d,%d\n",w,kind,k,n,fit,overflow,retained,clean,mismatch);
        fflush(stdout);
    }
    return 0;
}
