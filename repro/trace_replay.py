"""Re-run the relevant prefix and post-WINCH prompt bytes captured from a
private fish 4.9.3 session in Rex. Startup negotiation, title OSC and mode
toggles are out of scope. No command history or words from a user's terminal."""
import sys, subprocess
from pathlib import Path
# Start at the EL immediately before the OSC 133;A. Keep actual spaces and ST.
old = b'\x1b[K\x1b]133;A;click_events=1\x1b\\~'+79*b' '+b'\r\n\xe2\x9d\xaf \x1b]133;B\x1b\\\x1b[K\r\x1b[2C'
new = b'\r\r\x1b[A\x1b[K\x1b]133;A;click_events=1\x1b\\~'+78*b' '+b'\r\n\xe2\x9d\xaf \x1b]133;B\x1b\\\x1b[J\r\x1b[2C'
def compare(exe):
    for mode,seq in [('fish',old),('opt-in only on first A',old.replace(b'click_events=1',b'click_events=1;redraw=1')),('separate A before first prompt',b'\x1b]133;A;redraw=1\x07'+old),('opt-in then explicit off',b'\x1b]133;A;redraw=1\x07'+old.replace(b'click_events=1',b'click_events=1;redraw=0'))]:
        print(mode)
        raw=subprocess.check_output([str(exe),'80','24','79','24',seq,new],text=True)
        print(raw.rstrip())
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())
