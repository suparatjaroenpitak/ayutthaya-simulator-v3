"""clang reads every C++ file of the Unreal project against small stand-ins of the engine's classes (tests/unreal/stubs/UE.h). Finds slips in our code; it is not a build with the real engine. Run: python3 tests/unreal_cpp.py"""
import pathlib, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

root = pathlib.Path(__file__).resolve().parent
src = root.parent / 'output/unreal/Source'
if not shutil.which('clang++'): print('SKIP cpp: clang++ is not installed'); sys.exit(0)
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d); own = {p.name for p in src.rglob('*.h')}
    files = sorted(src.rglob('*.cpp'))
    for f in files + list(src.rglob('*.h')):
        for i in re.findall(r'#include "([^"]+)"', f.read_text()):
            if pathlib.PurePath(i).name in own: continue
            p = d / i; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('#include "UE.h"\n')
    inc = [x for m in src.iterdir() if m.is_dir() for s in ('Public', 'Private') for x in ('-I', str(m / s))]
    run = lambda f: (f, subprocess.run(['clang++', '-std=c++20', '-fsyntax-only', '-Wall', '-Wextra', '-Wshadow', '-Wno-undefined-inline', '-Wno-undefined-internal', '-Wno-undefined-var-template', '-Wno-unused-parameter', '-Wno-overloaded-virtual', '-ferror-limit=25', '-I', str(root / 'unreal/stubs'), '-I', str(d)] + inc + [str(f)], capture_output=True, text=True))
    with ThreadPoolExecutor(3) as ex: done = list(ex.map(run, files))
bad = [f for f, r in done if r.returncode]
for f, r in done:
    lines = [l for l in r.stderr.splitlines() if ('error:' in l or 'warning:' in l) and 'UE.h' not in l.split(':')[0]] if r.stderr else []
    if r.returncode or lines: print('\n'.join(lines or r.stderr.splitlines()[:12]))
print(f'{"FAIL" if bad else "PASS"} cpp: {len(files) - len(bad)} of {len(files)} files read')
sys.exit(bool(bad))
