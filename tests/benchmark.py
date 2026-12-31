"""Exercise benchmark orchestration using simulated Blender stdout, without rendering."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import run_tests as runner


def simulate(cmd, **kwargs):
    profile = kwargs['env']['RS_BENCH_PROFILE']
    seen.append(profile)
    records = [dict(blender='test', profile=profile),dict(frame=65),dict(frame=86),dict(mean_change=.2)]
    if profile==bad:
        del records[2]
    log = ''.join('RS_RENDER '+json.dumps(row)+'\n' for row in records)
    return subprocess.CompletedProcess(cmd,0,stdout=(log+'RS_COMPLETED_eevee\n').encode())


with tempfile.TemporaryDirectory() as folder:
    source = Path(folder)/'fixture.zip'
    with zipfile.ZipFile(source,'w'):
        pass
    report = Path(folder)/'report.json'
    args = ['runner','--eevee','--profile','ALL','--zip',str(source),'--report',str(report)]
    with patch.object(sys,'argv',args), patch.object(subprocess,'run',simulate):
        seen,bad = [],'LIGHT'
        assert runner.main()==1 and seen==['CUSTOM','LIGHT'] and not report.exists()
        seen,bad = [],None
        assert runner.main()==0 and seen==['CUSTOM','LIGHT','AUTO']
        saved = report.read_bytes()
        data = json.loads(saved)
        assert [row['profile'] for row in data['runs']]==seen
        assert data['sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
        try:
            runner.main()
        except SystemExit as exc:
            assert exc.code==2
        else:
            raise AssertionError('Accepted an existing report')
        assert report.read_bytes()==saved and len(seen)==3
print('PASS simulated report ordering, incomplete metrics, hash and no overwrite')
