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
    t = len(seen)
    light = profile=='LIGHT'
    samples = 4 if light else 16
    settings = dict(engine='BLENDER_EEVEE_NEXT',width=180,height=320,samples=samples)
    records = [dict(blender='test',system='Linux',architecture='x86_64',graphics='GPU information unavailable',
                    version=[1,1,147],threads=3,requested_samples=16,requested_spectators=13,
                    effective='LIGHT' if light else 'CUSTOM',samples=samples,spectators=4 if light else 13,
                    objects=230 if light else 266,profile=profile,build_seconds=t),
               dict(settings,frame=65,seconds=t),dict(settings,frame=86,seconds=2*t),dict(mean_change=.2)]
    if bad=='mixed' and t==4:
        records[0]['threads']=2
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

    report.unlink()
    seen = []
    with patch.object(sys,'argv',args+['--repeat','3']), patch.object(subprocess,'run',simulate):
        assert runner.main()==0
    assert seen==['CUSTOM','LIGHT','AUTO','LIGHT','AUTO','CUSTOM','AUTO','CUSTOM','LIGHT']
    data=json.loads(report.read_bytes())
    assert [row['round'] for row in data['runs']]==[1]*3+[2]*3+[3]*3
    custom=data['summaries'][0]
    assert custom['frame_seconds']['65']==dict(first=1,median=6,subsequent_median=7,minimum=1,maximum=8)
    assert custom['frame_seconds']['86']['median']==12
    assert custom['build_seconds']['first']==1
    print('PASS rotated order and separate frame medians')

    assert 'unverified' in data['notes'][-1]
    report.unlink()
    seen,bad=[],'mixed'
    with patch.object(sys,'argv',args+['--repeat','2']), patch.object(subprocess,'run',simulate):
        assert runner.main()==1 and len(seen)==4 and not report.exists()
    from copy import deepcopy
    for field,value in [('graphics','other'),('objects',999),('spectators',1),('effective','LIGHT'),
                        ('width',360),('height',640),('samples',8),('engine','CYCLES')]:
        item=deepcopy(data['runs'][0])
        (item['frames'][1] if field in item['frames'][1] else item)[field]=value
        try:runner.check_comparison(data['runs'],item)
        except ValueError:pass
        else:raise AssertionError(field)
    print('PASS mixed workload rejection and missing GPU warning')
