"""Exercise the Darwin adapter with deterministic counters and on a real process."""
import os, runpy, time, subprocess, tempfile, shutil
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import psutil

api = runpy.run_path("recorder")
assert "darwin_processes" in api, "Pulse lacks a macOS process sampler"
def sample(pid, ppid, name, started, cpu, rss):
    return NS(info=dict(pid=pid, ppid=ppid, name=name, create_time=started,
        cpu_times=NS(user=cpu, system=0), memory_info=NS(rss=rss<<20), status='running'))

root=sample(7,1,'Claude',10,2,140)
worker=sample(9,7,'build\x1b[2J',11,5,12)
blocked=sample(23,1,'denied',12,0,0)
blocked.info['memory_info']=None
with patch.object(psutil,'process_iter',return_value=[root,worker,blocked]):
    before,agents,procs=api["darwin_processes"]({},2)
    assert len(procs)==2 and agents[0]['rss']==152 and 'scope' not in agents[0]
    assert agents[0]['cpu'] is None and '\x1b' not in str(agents)
    root.info['cpu_times'].user=3
    worker.info['create_time']=99
    _,agents,_=api["darwin_processes"](before,2)
    assert agents[0]['cpu']==50 and agents[0]['children'][1]['cpu'] is None
_,_,processes=api["darwin_processes"]({},1)
assert processes and processes[0]['rss']>0
print("Darwin adapter: process grouping, permissions, PID reuse, live API OK")

if __name__ == '__main__':
    # Run the Mac adapter end-to-end on this host using the common psutil API.
    with tempfile.TemporaryDirectory() as d:
        env=dict(os.environ,PULSE_DIR=d,PULSE_SAMPLER="darwin")
        entry=Path("mac-launch")
        assert entry.exists(), "Mac launcher missing"
        proc=subprocess.Popen(["./mac-launch","record"],env=env)
        try:
            time.sleep(3.5)
            from json import loads
            frame=loads(subprocess.check_output(["./mac-launch","snapshot"],env=env))
            assert frame["mac"]==1 and frame["swap_mib"]>=0
            assert len(frame.get('core_pct',[]))==frame['cores']>0
            assert frame["gpu"]==-1 and frame["oom"] is None
            assert frame["processes"] and frame["cores"]>0
        finally:
            proc.terminate()
            proc.wait()
    print("Mac launcher and JSON snapshot OK")
    if os.getenv("PULSE_TEST_BINARY"):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ["recorder","mac-launch","temperatures.py","VERSION"]:
                shutil.copy(name,root/name)
            shutil.copy(os.environ["PULSE_TEST_BINARY"],root/"pulse")
            (root/"command").symlink_to(root/"mac-launch")
            def tm(*args):
                return subprocess.check_output(["tmux","-S",str(root/"socket"),"-f","/dev/null",*args],text=True)
            tm("new-session","-d","-x","96","-y","28","-c",d,
               "PULSE_SAMPLER=darwin PULSE_DIR='./App Support' ./command; echo EXITED; read x")
            try:
                time.sleep(5)
                screen=tm("capture-pane","-p")
                print("\n".join(screen.splitlines()[:7]))
                assert "Unified memory" in screen and "SWAP" in screen and "LIVE" in screen
                assert "VRAM" not in screen
                tm("send-keys","5")
                time.sleep(.6)
                panel=tm("capture-pane","-p")
                assert "CPU 0" in panel and "THERMAL" in panel
                tm("send-keys","Space","Left")
                time.sleep(.6)
                assert "REWIND" in tm("capture-pane","-p")
                tm("send-keys","q")
                time.sleep(.8)
                assert "EXITED" in tm("capture-pane","-p")
            finally:
                tm("kill-server")
