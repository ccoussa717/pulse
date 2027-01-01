"""Exercise release tags without touching the developer's checkout."""
from pathlib import Path
import subprocess
import sys
import tempfile

script = Path(__file__).with_name("tag_version.py").resolve()
with tempfile.TemporaryDirectory() as folder:
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=folder, text=True).strip()

    def bump(version):
        Path(folder, "VERSION").write_text(version + "\n")
        git("add", "VERSION")
        git("commit", "-qm", "Version " + version)

    def tag(success=True):
        result = subprocess.run([sys.executable, script], cwd=folder, capture_output=True, text=True)
        assert (result.returncode == 0) == success, result

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@localhost")
    bump("0.2.1")
    assert script.exists(), "No automatic version tagging yet"
    tag()
    first = git("rev-parse", "HEAD")
    assert git("cat-file", "-t", "v0.2.1") == "tag"
    tag()
    bump("0.10.0")
    tag()
    assert git("rev-parse", "v0.10.0^{commit}") == git("rev-parse", "HEAD")
    for invalid in ("0.2.1", "0.9.0", "01.2.3", "bad"):
        bump(invalid)
        tag(False)
    assert git("rev-parse", "v0.2.1^{commit}") == first
    assert len(git("tag").splitlines()) == 2
    print("Annotated tags, retries, immutable versions and rollback checks passed")
