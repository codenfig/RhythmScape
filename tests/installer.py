"""Run with python tests/installer.py from a checkout."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from run_tests import FULL
assert 'recovery_panel' in FULL
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for name in ('build.py', 'run_tests.py', 'release_check.py', 'ASSETS.csv'):
        shutil.copy(root / name, work)
    addon = work / 'rhythmscape'
    shutil.copytree(root / 'rhythmscape', addon)
    old = work / 'RhythmScape-Full-0.1.0.zip'
    old.write_bytes(b'previous')
    for path, message in [(addon / 'views/1.webp', 'New or changed asset'),
                          (addon / 'stride.py', 'Missing module stride')]:
        original = path.read_bytes()
        if path.suffix == '.py':
            path.unlink()
        else:
            path.write_bytes(b'corrupt')
        result = subprocess.run([sys.executable, 'build.py'], cwd=work, capture_output=True, text=True)
        assert result.returncode and message in result.stderr, result.stderr
        assert old.read_bytes() == b'previous' and list(work.glob('*.zip')) == [old]
        path.write_bytes(original)
    if os.name == 'posix':
        # A clean exit without running a suite must also block replacement.
        stub = work/'test-blender'
        for code in (0, 17):
            stub.write_text(f'#!/bin/sh\nexit {code}\n')
            stub.chmod(0o700)
            result = subprocess.run([sys.executable, 'build.py', '--verify'], cwd=work,
                                    env=dict(os.environ, BLENDER=str(stub), RS_TEST_JOBS='2'),
                                    capture_output=True, text=True)
            assert result.returncode and f'0 of {len(FULL)} suites passed' in result.stdout, result
            assert old.read_bytes() == b'previous' and list(work.glob('*.zip')) == [old]
        print('PASS failed and incomplete test runs preserve prior installer')
    subprocess.run([sys.executable, 'build.py'], cwd=work, check=True)
    current, = work.glob('*.zip')
    assert not old.exists()
    with zipfile.ZipFile(current) as archive:
        assert not archive.testzip()
        for path in addon.glob('*.py'):
            assert archive.read('rhythmscape/' + path.name) == path.read_bytes()
    print('PASS installer rollback and replacement')
