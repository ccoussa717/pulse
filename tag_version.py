"""Create a local annotated tag for the committed VERSION. Never push or retag."""
import re
import subprocess

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

def numbers(version):
    return tuple(map(int, version.split(".")))

pattern = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"
version = git("show", "HEAD:VERSION")
if not re.fullmatch(pattern, version):
    raise SystemExit("Expected a committed MAJOR.MINOR.PATCH version")
tag = "v" + version
existing = git("tag", "--list", "v*").splitlines()
if tag in existing:
    if git("rev-parse", tag+"^{commit}") != git("rev-parse", "HEAD"):
        raise SystemExit(f"{tag} already identifies a different commit")
    if git("cat-file", "-t", tag) != "tag":
        raise SystemExit(f"{tag} is not annotated")
else:
    if any(numbers(t[1:]) >= numbers(version) for t in existing if re.fullmatch("v"+pattern, t)):
        raise SystemExit("VERSION must be greater than the highest stable tag")
    git("tag", "-a", tag, "-m", f"Pulse {tag}", "HEAD")
print(tag)
