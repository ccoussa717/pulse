import json, os, subprocess, sys, tarfile, tempfile, time
from pathlib import Path

def check(archive):
    assert archive.is_file(), "Missing native archive"
    with tempfile.TemporaryDirectory() as d:
        with tarfile.open(archive) as tar:
            assert all(entry.isfile() for entry in tar.getmembers())
            assert set(tar.getnames())=={"pulse","mac-launch","temperatures.py","recorder","VERSION"}
            tar.extractall(d,filter="data")
        path=Path(d)
        cmd=path/"mac-launch"
        env=dict(os.environ,PULSE_DIR=str(path/"test state"))
        env.pop("PULSE_SAMPLER",None)
        version = (path/"VERSION").read_text().strip()
        assert archive.name.startswith(f"pulse-{version}-")
        assert subprocess.check_output([cmd,"--version"],env=env,text=True).strip()==f"Pulse v{version}"
        proc=subprocess.Popen([cmd,"record"],env=env)
        try:
            time.sleep(5)
            snapshot=json.loads(subprocess.check_output([cmd,"snapshot"],env=env))
            assert snapshot["mac"]==int(sys.platform=="darwin")
            assert len(snapshot["core_pct"])==snapshot["cores"]>0
            assert snapshot["total"]>0
            print("Native archive smoke test passed:",archive.name)
        finally:
            proc.terminate()
            proc.wait()

if __name__=="__main__":
    check(Path(sys.argv[1]))
