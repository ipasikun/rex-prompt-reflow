// In-memory VT-only example. No shell, PTY, SIGWINCH, clock or renderer.
// Compile against the libghostty-vt C API. See README.md.
#include <ghostty/vt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void ok(GhosttyResult r) { if (r!=GHOSTTY_SUCCESS) exit(2); }
static void feed(GhosttyTerminal t,const char *s) {
    ghostty_terminal_vt_write(t,(const uint8_t *)s,strlen(s));
}
static void draw(GhosttyTerminal t,const char *flag,const char *label,int width) {
    char s[160];
    snprintf(s,sizeof(s),"\x1b]133;A%s\a%-*s\r\n> \x1b]133;B\a",flag,width,label);
    feed(t,s);
}
int main(void) {
    puts("start  first  target  redraw    cursor row after resize    screen after repaint");
    for (int i=0;i<3;i++) {
        GhosttyTerminal t;
        ok(ghostty_terminal_new(NULL,&t,80,24));
        const int first=i==0 ? 79 : 80;
        const char *flag=i==2 ? ";redraw=1" : "";
        feed(t,"OUT\r\n");
        draw(t,flag,"OLD",first);
        ok(ghostty_terminal_resize(t,79,24,8,16));
        uint16_t y;
        ok(ghostty_terminal_get(t,GHOSTTY_TERMINAL_DATA_CURSOR_Y,&y));
        // Repaint as if the prompt still occupied two physical rows.
        feed(t,"\r\x1b[A\x1b[J");
        draw(t,flag,"NEW",79);
        GhosttyFormatter fmt;
        uint8_t screen[4096];
        size_t n;
        ok(ghostty_formatter_terminal_new(NULL,&fmt,t));
        ok(ghostty_formatter_format_buf(fmt,screen,sizeof(screen),&n));
        printf("80     %d     79      %-8s  %d                          ",
               first,i==2?"1":"omitted",1+(int)y);
        while (n && strchr(" \n\r",screen[n-1])) --n;
        for(size_t j=0;j<n;j++) {
            if(screen[j]=='\n') fputs(" / ",stdout);
            else if(screen[j]!='\r') putchar(screen[j]);
        }
        putchar('\n');
        ghostty_formatter_free(fmt);
        ghostty_terminal_free(t);
    }
}
