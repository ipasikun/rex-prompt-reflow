// libghostty-vt C API. No Rex, PTY, shell, SIGWINCH or GUI.
// Print the cursor (1-based) and screen after each of three discrete steps.
#include <ghostty/vt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void ok(GhosttyResult result) {
    if (result != GHOSTTY_SUCCESS) {
        fprintf(stderr, "libghostty error %d\n", result);
        exit(2);
    }
}
static void write_vt(GhosttyTerminal t, const char *s) {
    ghostty_terminal_vt_write(t, (const uint8_t *)s, strlen(s));
}
static void show(GhosttyTerminal t, const char *stage) {
    GhosttyFormatter f;
    uint16_t x, y;
    uint8_t buf[4096];
    size_t len;
    ok(ghostty_terminal_get(t, GHOSTTY_TERMINAL_DATA_CURSOR_X, &x));
    ok(ghostty_terminal_get(t, GHOSTTY_TERMINAL_DATA_CURSOR_Y, &y));
    ok(ghostty_formatter_terminal_new(NULL, &f, t));
    ok(ghostty_formatter_format_buf(f, buf, sizeof(buf), &len));
    ghostty_formatter_free(f);
    while (len && (buf[len-1]=='\n' || buf[len-1]=='\r' || buf[len-1]==' ')) --len;
    printf("%s\t%u\t%u\t", stage, (unsigned)y+1, (unsigned)x+1);
    for (size_t i=0;i<len;i++) {
        if (buf[i]=='\n') fputs("\\n", stdout);
        else if (buf[i]!='\r') putchar(buf[i]);
    }
    putchar('\n');
}
int main(int argc, char **argv) {
    // cols rows new_cols new_rows initial_bytes repaint_bytes
    if (argc!=7) { fprintf(stderr,"usage: replay cols rows new_cols new_rows initial repaint\n");return 2; }
    GhosttyTerminal t;
    ok(ghostty_terminal_new(NULL,&t,atoi(argv[1]),atoi(argv[2])));
    write_vt(t,argv[5]);
    show(t,"initial");
    ok(ghostty_terminal_resize(t,atoi(argv[3]),atoi(argv[4]),8,16));
    show(t,"resized");
    write_vt(t,argv[6]);
    show(t,"repainted");
    ghostty_terminal_free(t);
    return 0;
}
