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
    for key,value,reason in [('RS_TEST_THREADS','-1','threads must'),('RS_TEST_THREADS','1025','threads must'),
                             ('RS_TEST_TIMEOUT','0','timeout must'),('RS_TEST_TIMEOUT','bad','invalid int')]:
        result=subprocess.run([sys.executable,'build.py','--verify'],cwd=work,
                              env={**os.environ,key:value},capture_output=True,text=True)
        assert result.returncode and reason in result.stderr,result.stderr
        assert old.read_bytes()==b'previous' and list(work.glob('*.zip'))==[old]
    print('PASS invalid test limits preserve prior installer')
    if os.name == 'posix':
        # A clean exit without running a suite must also block replacement.
        stub = work/'test-blender'
        for code in (0, 17):
            stub.write_text(f'#!/bin/sh\nexit {code}\n')
            stub.chmod(0o700)
            result = subprocess.run([sys.executable, 'build.py', '--verify'], cwd=work,
                                    env=dict(os.environ, BLENDER=str(stub), RS_TEST_JOBS='2', RS_TEST_THREADS='3', RS_TEST_TIMEOUT='900'),
                                    capture_output=True, text=True)
            assert 'Jobs 2 | Blender threads 3 | Timeout 900s' in result.stdout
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
