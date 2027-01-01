"""Build on the target machine. Only ship the executable and its runtime adapters."""
import os
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from test_dist import check

tag = sys.argv[1]
if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+",tag):
    sys.exit("Expected vMAJOR.MINOR.PATCH")
if tag != "v"+Path("VERSION").read_text().strip():
    sys.exit("Tag does not match VERSION")
target = {("Darwin","arm64"):"macos-arm64",("Linux","x86_64"):"linux-x86_64"}[
    platform.system(),platform.machine()]
compiler = os.environ.get("BLOOD","blood")
env = dict(os.environ,BLOOD_CPU="generic")
archive = Path("dist")/f"pulse-{tag[1:]}-{target}.tar.gz"
archive.parent.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/"pulse"
    subprocess.run([compiler,"test","--engine","native"],env=env,check=True)
    subprocess.run([compiler,"build","pulse.main","-o",exe],env=env,check=True)
    if sys.platform=="darwin":
        subprocess.run(["codesign","--force","--sign","-",exe],check=True)
    with tarfile.open(archive,"w:gz") as tar:
        for file in (exe,Path("mac-launch"),Path("temperatures.py"),Path("recorder"),Path("VERSION")):
            tar.add(file,arcname=file.name,recursive=False)
    check(archive)
    subprocess.run([sys.executable,"mac_test.py"],env=dict(env,PULSE_TEST_BINARY=str(exe)),check=True)
