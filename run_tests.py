"""Run Blender regression suites against isolated extractions of the Full ZIP."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import math
from statistics import median
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parent
QUICK = 'direct recovery save_export preview publication verification'.split()
FULL = QUICK + ('recovery_panel timing long_export wardrobe contact drums framing locations long_spins '
                'rigify shuffle spins stance story_camera visibility vocal_turns cue_timing analysis intro').split()


def run_case(name, archive, blender, timeout, threads=0, profile=None, metrics=None):
    script = ROOT / 'tests' / (name + '.py')
    with tempfile.TemporaryDirectory(prefix='rs-test-', dir=ROOT) as folder:
        base = Path(folder)
        temp = base / 'scratch'
        temp.mkdir()
        with zipfile.ZipFile(archive) as package:
            package.extractall(base)
        env = {k:v for k,v in os.environ.items() if not k.startswith('RS_')}
        env.update(TMPDIR=str(temp), TMP=str(temp), TEMP=str(temp),
                   PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1')
        env.pop('PYTHONOPTIMIZE', None)
        env.pop('PYTHONPATH', None)
        marker = 'RS_COMPLETED_' + name
        if name in ('eevee45','eevee'):
            script = ROOT / 'tests' / 'eevee.py'
            if profile:
                env['RS_BENCH_PROFILE']=profile
            env['RS_REQUIRE_45'] = str(int(name=='eevee45'))
        cmd = [blender, '-b', '--factory-startup', '--python-exit-code', '1',
               '--python-expr', "import sys; assert sys.flags.optimize == 0",
               '-P', str(script), '--python-expr', f"print('{marker}', flush=True)"]
        if threads:
            cmd[3:3] = ['-t',str(threads)]
        started = time.monotonic()
        try:
            result = subprocess.run(cmd, cwd=base, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=timeout)
        except subprocess.TimeoutExpired:
            print('FAIL', name, f'timed out after {timeout}s. Increase --timeout or reduce --jobs.', flush=True)
            return False
        except OSError as exc:
            print('FAIL', name, str(exc)[:300], flush=True)
            return False
        lines = result.stdout.decode(errors='replace').splitlines()
        for line in lines:
            if line.startswith('RS_RENDER '):
                print(line, flush=True)
        if result.returncode or marker not in lines:
            print('FAIL', name, 'exit', result.returncode, 'completion', marker in lines,
                  *lines[-15:], sep='\n', flush=True)
            return False
        if metrics is not None:
            try:
                records = [json.loads(line[10:]) for line in lines if line.startswith('RS_RENDER ')]
                frames = [row for row in records if 'frame' in row]
                if [row['frame'] for row in frames] != [65,86] or 'mean_change' not in records[-1]:
                    raise ValueError('Incomplete render metrics')
                for row in records:
                    if 'frame' not in row:
                        metrics.update(row)
                timings = [metrics['build_seconds'], *(row['seconds'] for row in frames)]
                if any(type(t) not in (int,float) or not math.isfinite(t) or t < 0 for t in timings):
                    raise ValueError('Invalid benchmark duration')
                metrics['frames'] = frames
                if metrics.get('profile') != profile or 'blender' not in metrics:
                    raise ValueError('Missing or mismatched benchmark profile')
            except (ValueError,TypeError,KeyError) as exc:
                print('FAIL', name, exc, flush=True)
                return False
        print('PASS', name, next((line for line in lines if line.startswith('Blender ')), ''), f'{time.monotonic()-started:.1f}s', flush=True)
        return True


def timing_summary(runs, profile):
    selected = [r for r in runs if r.get('profile') == profile]
    def describe(values):
        return dict(first=values[0], median=median(values),
                    subsequent_median=median(values[1:]) if len(values)>1 else None,
                    minimum=min(values), maximum=max(values))
    return dict(profile=profile, count=len(selected),
                build_seconds=describe([r['build_seconds'] for r in selected]),
                frame_seconds={str(f['frame']):describe([r['frames'][i]['seconds'] for r in selected])
                               for i,f in enumerate(selected[0]['frames'])})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--zip', type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--full', action='store_true')
    mode.add_argument('--eevee45', action='store_true', help='Require Blender 4.5 and render two frames')
    mode.add_argument('--eevee', action='store_true', help='Render on the selected Blender version')
    cli.add_argument('--repeat',type=int,default=1,help='EEVEE rounds, rotating the first profile each round')
    cli.add_argument('--report',type=Path,help='Create a new JSON report for a successful EEVEE run')
    cli.add_argument('--profile',choices=['AUTO','CUSTOM','LIGHT','ALL'],help='Benchmark EEVEE with 16 requested samples and 13 spectators')
    cli.add_argument('--jobs', type=int, default=1)
    cli.add_argument('--threads', type=int, default=os.environ.get('RS_TEST_THREADS','0'),
                     help='Blender threads per process, 0 for automatic (RS_TEST_THREADS)')
    cli.add_argument('--timeout', type=int, default=os.environ.get('RS_TEST_TIMEOUT','300'),
                     help='Seconds per suite (RS_TEST_TIMEOUT, default 300)')
    cli.add_argument('--blender', default=os.environ.get('BLENDER', 'blender'))
    args = cli.parse_args()
    if args.profile and not (args.eevee45 or args.eevee):
        cli.error("--profile requires --eevee45 or --eevee")
    if args.repeat < 1 or (args.repeat != 1 and not (args.eevee45 or args.eevee)):
        cli.error('--repeat requires a positive EEVEE round count')
    if args.report:
        if not (args.eevee45 or args.eevee):
            cli.error('--report requires --eevee45 or --eevee')
        if os.path.lexists(args.report) or not args.report.parent.is_dir():
            cli.error('Choose a new report filename in an existing directory')
    if args.jobs < 1 or args.timeout < 1:
        cli.error('jobs and timeout must be positive')
    if not 0 <= args.threads <= 1024:
        cli.error('threads must be between 0 and 1024')
    files = [args.zip.resolve()] if args.zip else list(ROOT.glob('RhythmScape-Full-*.zip'))
    if len(files)!=1 or not files[0].is_file():
        cli.error('Specify one trusted Full installer with --zip')
    cases = FULL if args.full else QUICK
    if args.eevee45 or args.eevee:
        cases = ['eevee45' if args.eevee45 else 'eevee']
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        archive = Path(tmp)/'candidate.zip'
        data = files[0].read_bytes()
        archive.write_bytes(data)
        print(files[0].name, hashlib.sha256(data).hexdigest(), flush=True)
        print(f'Jobs {args.jobs} | Blender threads {args.threads or "auto"} | Timeout {args.timeout}s per suite', flush=True)
        if args.eevee45 or args.eevee:
            profiles = ['CUSTOM','LIGHT','AUTO'] if args.profile=='ALL' else [args.profile]
            runs, results = [], []
            order = ((n, profiles[(n+i)%len(profiles)]) for n in range(args.repeat) for i in range(len(profiles)))
            for n,profile in order:
                print(f'Round {n+1}/{args.repeat} | {profile or "Smoke"}',flush=True)
                metrics = {}
                ok = run_case(cases[0], archive, args.blender, args.timeout, args.threads, profile, metrics)
                results.append(ok)
                if not ok:
                    break
                metrics['round'] = n+1
                runs.append(metrics)
            if all(results):
                summaries = [timing_summary(runs,p) for p in profiles]
                for summary in summaries:
                    print('RS_SUMMARY',json.dumps(summary),flush=True)
            if args.report and all(results):
                report = dict(schema=1, installer=files[0].name, sha256=hashlib.sha256(data).hexdigest(),
                              mode=cases[0], runs=runs, summaries=summaries, rounds=args.repeat)
                payload = json.dumps(report, indent=2, allow_nan=False)
                try:
                    with args.report.open('x',encoding='utf8') as stream:
                        stream.write(payload+'\n')
                except OSError as exc:
                    cli.error(str(exc))
            cases = range(len(profiles)*args.repeat)
        else:
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                results = list(pool.map(lambda n: run_case(n, archive, args.blender, args.timeout, args.threads), cases))
    print(sum(results), 'of', len(cases), 'suites passed')
    return int(not all(results))


if __name__ == '__main__':
    sys.exit(main())
