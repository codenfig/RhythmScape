"""Build the Full installer and retire earlier versions in this directory."""
import os
import sys
import ast
from pathlib import Path
import re
import tempfile
import zipfile

root = Path(__file__).resolve().parent
addon = root / "rhythmscape"
tree = ast.parse((addon / "__init__.py").read_text(encoding="utf-8"))
info = next(ast.literal_eval(node.value) for node in tree.body
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "bl_info")
version = tuple(info["version"])
name = "RhythmScape-Full-" + ".".join(map(str, version)) + ".zip"
files = [addon / "README.md", *sorted(addon.glob("*.py"))]
for notice in ("LICENSE","NOTICE.md"):
    if (addon/notice).is_file(): files.append(addon/notice)
from release_check import issues
errors = list(issues(commercial="--commercial" in sys.argv))
if errors:
    raise SystemExit("Keeping previous installers. Resolve these checks first\n" + "\n".join(errors))
for folder, pattern, minimum in (("views", "*.webp", 15), ("thumbs", "*.jpg", 20)):
    assets = sorted((addon / folder).glob(pattern))
    if len(assets) < minimum:
        raise SystemExit(f"Incomplete {folder}. Keeping previous installers.")
    files.extend(assets)
for path in files:
    if path.suffix == ".py":
        source = path.read_bytes()
        compile(source, str(path), "exec")
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.ImportFrom) and node.level == 1:
                names = [node.module] if node.module else [alias.name for alias in node.names]
                for module in names:
                    if addon / (module + ".py") not in files:
                        raise SystemExit(f"Missing module {module} required by {path.name}. Keeping previous installers.")
with tempfile.TemporaryDirectory(dir=root) as temp:
    archive = Path(temp) / name
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as out:
        for path in files:
            out.write(path, path.relative_to(root))
    with zipfile.ZipFile(archive) as check:
        if (check.testzip() or len(check.namelist()) != len(files)
                or any(check.read(p.relative_to(root).as_posix()) != p.read_bytes() for p in files)
                or list(issues(commercial="--commercial" in sys.argv))):
            raise SystemExit("Invalid ZIP. Keeping previous installers.")
    if "--verify" in sys.argv:
        import subprocess
        subprocess.run([sys.executable, str(root / "run_tests.py"), "--zip", str(archive),
                        "--full", "--jobs", os.environ.get("RS_TEST_JOBS", "1")], check=True)
    archive.replace(root / name)

for path in root.glob("RhythmScape-*.zip"):
    match = re.fullmatch(r"RhythmScape-(?:(?:Core|Full)-)?(\d+)\.(\d+)\.(\d+)\.zip", path.name)
    if match and tuple(map(int, match.groups())) < version and path.is_file():
        path.unlink()
        print("Removed", path.name)
print("Built", name)
