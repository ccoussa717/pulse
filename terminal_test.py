"""Exercise the compiled program on a private tmux server."""
import os,subprocess,time,re
sock='pulse-test-'+str(os.getpid())
def tm(*args):
    return subprocess.check_output(['tmux','-L',sock,'-f','/dev/null',*args],text=True)
def screen(*keys):
    if keys: tm('send-keys',*keys)
    time.sleep(.45)
    return tm('capture-pane','-p')
try:
    tm('new-session','-d','-x','112','-y','34','./run; echo EXITED; read x')
    live=screen()
    print(live)
    assert 'PULSE' in live and 'LIVE' in live
    assert 'BUSIEST' in live and 'OLLAMA' in live
    assert '5 Cores' in live
    cores=screen('5')
    assert 'CPU 0' in cores and 'THERMAL' in cores
    assert 'REWIND' in screen('Left')
    screen('l','1')
    paused=screen('Space','Left')
    assert 'REWIND' in paused
    sample=re.search(r'#\d+',paused)[0]
    time.sleep(2.5)
    assert sample in screen()
    assert 'COMPARE' in screen('c')
    assert 'LIVE' in screen('l')
    assert 'CGROUP' in screen('Enter')
    screen('l')
    assert 'PROCESSES' in screen('2')
    assert 'DETAIL' in screen('Enter')
    assert 'OLLAMA' in screen('3')
    assert 'HISTORY' in screen('4')
    assert 'SAMPLES' in screen()
    tm('resize-window','-x','80','-y','24')
    assert 'PULSE' in screen('1')
    assert 'KEYS' in screen('?')
    tm('send-keys','q')
    time.sleep(.4)
    assert 'EXITED' in screen()
    print('PTY navigation, pause while recording, resize and quit OK')
finally:
    subprocess.run(['tmux','-L',sock,'kill-server'],capture_output=True)
