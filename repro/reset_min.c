// Compare libghostty-vt defaults at construction and after a reset.
// No terminal I/O. The escape sequences below are input to in-memory VTs only.
// Usage: cc -I"$SDK/Headers" reset_min.c "$SDK/libghostty-vt.a" -o reset_min
// --assert-parity exits 1 if the implicit mode changes after a reset.
#include <ghostty/vt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void ok(GhosttyResult r) { if (r != GHOSTTY_SUCCESS) exit(2); }
static void feed(GhosttyTerminal t, const char *s) {
    ghostty_terminal_vt_write(t, (const uint8_t *)s, strlen(s));
}
static int run(int variant, const char *option) {
    GhosttyTerminal t;
    ok(ghostty_terminal_new(NULL, &t, 80, 24));
    if (variant==1) ghostty_terminal_reset(t);
    if (variant==2) feed(t,"\x1b" "c");      // RIS
    if (variant==3) feed(t,"\x1b[2J\x1b[H");  // ED + CUP
    if (variant==4) feed(t,"\x1b[!p");       // DECSTR
    char s[256];
    snprintf(s, sizeof s, "OUT\r\n\x1b]133;A%s\a%-80s\r\n> \x1b]133;B\a",option,"OLD");
    feed(t,s);
    ok(ghostty_terminal_resize(t,79,24,8,16));
    uint16_t y;
    ok(ghostty_terminal_get(t,GHOSTTY_TERMINAL_DATA_CURSOR_Y,&y));
    // This is the oracle, before any writer can repaint.
    ghostty_terminal_free(t);
    return (int)y+1;
}
int main(int argc,char **argv) {
    const char *stage[]={"new","api_reset","RIS","ED_CUP","DECSTR"};
    int fail=0, first=0, control_error=0;
    puts("stage,implicit_row,redraw_0_row,redraw_1_row");
    for (int i=0;i<5;i++) {
        int def=run(i,""),off=run(i,";redraw=0"),on=run(i,";redraw=1");
        printf("%s,%d,%d,%d\n",stage[i],def,off,on);
        if (!i) first=def;
        if (def!=first) fail=1;
        if (off!=4||on!=3) control_error=1;
    }
    if (control_error) return 2;
    return argc==2 && !strcmp(argv[1],"--assert-parity") ? fail : 0;
}
