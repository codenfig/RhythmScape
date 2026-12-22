"""Build the Full installer and retire earlier versions in this directory."""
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
if "--commercial" in sys.argv:
    from release_check import issues
    errors=list(issues())
    if errors: raise SystemExit(f"Commercial build blocked by {len(errors)} documentation checks. Run python release_check.py")
for folder, pattern, minimum in (("views", "*.webp", 15), ("thumbs", "*.jpg", 20)):
    assets = sorted((addon / folder).glob(pattern))
    if len(assets) < minimum:
        raise SystemExit(f"Incomplete {folder}. Keeping previous installers.")
    files.extend(assets)
for path in files:
    if path.suffix == ".py":
        compile(path.read_bytes(), str(path), "exec")
with tempfile.TemporaryDirectory(dir=root) as temp:
    archive = Path(temp) / name
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as out:
        for path in files:
            out.write(path, path.relative_to(root))
    with zipfile.ZipFile(archive) as check:
        if check.testzip() or len(check.namelist()) != len(files):
            raise SystemExit("Invalid ZIP. Keeping previous installers.")
    archive.replace(root / name)

for path in root.glob("RhythmScape-*.zip"):
    match = re.fullmatch(r"RhythmScape-(?:(?:Core|Full)-)?(\d+)\.(\d+)\.(\d+)\.zip", path.name)
    if match and tuple(map(int, match.groups())) < version and path.is_file():
        path.unlink()
        print("Removed", path.name)
print("Built", name)
