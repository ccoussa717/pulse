"""Run with binaries built in this folder. Never use the live database."""
import os, sqlite3, subprocess, tempfile, time, json
import struct
from temperatures import decode
assert decode(b'flt ',struct.pack('<f',64.25))==64
assert decode(b'sp78',b'\x36\x00')==54
assert decode(b'flt ',struct.pack('<f',float('nan'))) is None
assert decode(b'flt ',bytes(4)) is None
from pathlib import Path

with tempfile.TemporaryDirectory() as d:
    env = dict(os.environ, PULSE_DIR=d)
    assert Path("recorder").is_file(), "recorder missing: no sampling yet"
    child = subprocess.Popen(["./recorder"], env=env)
    try:
        time.sleep(4.5)
        db = sqlite3.connect(f"{d}/pulse.db")
        rows = db.execute("select id,stamp from frames order by id").fetchall()
        assert len(rows) >= 2 and rows[-1][1] > rows[0][1], rows
        def run(*args):
            return json.loads(subprocess.check_output(["./recorder", *args], env=env))
        frame = run("snapshot")
        assert len(frame.get('core_pct',[]))==frame['cores']>0
        assert all(0<=v<=100 for v in frame['core_pct'])
        assert isinstance(frame['zones'],list)
        assert 0 <= frame["cpu"] <= 100 and frame["ram_mib"] > 0
        assert frame["processes"] and "argv" not in str(frame)
        assert run("history")[0]["id"] == rows[0][0]
        import runpy
        api=runpy.run_path("recorder")
        assert "scope_mib" in api["scope"](child.pid)
        previous=dict(frame,agents=[dict(pid=3,start=2,name='test',scope='A',kills=0,hits=0)])
        now=dict(frame,agents=[dict(previous['agents'][0],hits=1)])
        assert 'Memory limit' in api['incident'](now,previous)
        now['agents'][0]['start']=3
        assert api['incident'](now,previous)==''
        assert api['incident'](dict(previous,disk=96),dict(previous,disk=96))==''
        assert api['incident'](dict(previous,disk=96),dict(previous,disk=90))!=''
        assert api['last_frame'](db)['stamp']==rows[-1][1]
        assert "read_kib" in frame and "write_kib" in frame
        assert run("compare",str(rows[0][0]),str(rows[1][0]))["stamp"]>0
        with db:
            db.executemany("insert into frames(stamp,cpu,mem,gpu,event,data) values(0,0,0,0,'','{}')",
                           [()]*3600)
        time.sleep(2.5)
        assert db.execute("select count(*) from frames").fetchone()[0]==3600
        print("live sampling, JSON, history OK")
    finally:
        child.terminate()
        child.wait()
