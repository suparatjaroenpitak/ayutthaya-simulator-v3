"""Every Setup/Materials/*.hlsl of the Unreal project goes through a real HLSL compiler front end (glslangValidator), wrapped the way Unreal wraps a Custom node. Run: python3 tests/unreal_hlsl.py"""
import pathlib, re, shutil, subprocess, sys, tempfile

root = pathlib.Path(__file__).resolve().parent.parent / 'output/unreal/Setup'
if not shutil.which('glslangValidator'):
    print('SKIP hlsl: glslangValidator is not installed'); sys.exit(0)
layers = [l.split() for l in (root / 'layers.txt').read_text().splitlines() if l.strip()]
T = {'1': 'float', '2': 'float2', '3': 'float3', '4': 'float4', '#': 'Texture2D<float4>'}
noise, bad, n = (root / 'Materials/noise.hlsl').read_text(), 0, 0
for f in sorted((root / 'Materials').glob('*.hlsl')):
    if f.stem == 'noise': continue
    t = f.read_text(); a, b = t.splitlines()[:2]
    assert a.startswith('// in ') and b.startswith('// out '), f
    ins, outs = a.split()[2:], b.split()[2:]
    t = t.replace('#noise', noise).replace('{METAL}', '{' + ', '.join(str(float(l[2])) for l in layers) + '}').replace('{TILE}', '{' + ', '.join(str(float(l[1])) for l in layers) + '}')
    # glslang knows no structs inside functions; the compiler of Unreal (dxc) does
    for s in re.findall(r'struct FNoise\n\{.*?\n\};\n', t, re.S): t = t.replace(s, '')
    t = t.replace('FNoise N;\n', '').replace('N.n(', 'N_n(').replace('N.h(', 'N_h(')
    fn = re.search(r'float h\(.*\n\s*float n\(.*', noise).group(0).replace('float h(', 'float N_h(').replace('float n(', 'float N_n(')
    fn = re.sub(r'(?<![\w.])h\(', 'N_h(', fn)
    args = [f'{T[i[-1]]} {i[:-1]}' for i in ins] + [f'out {T[o[-1]]} {o[:-1]}' for o in outs[1:]]
    tex = [i for i in ins if i[-1] == '#']
    call = ', '.join([i[:-1] + '_' if i[-1] == '#' else f'({T[i[-1]]})V.x' for i in ins] + [f'o{k}' for k in range(len(outs) - 1)])
    src = fn + '\n' + ''.join(f'{T["#"]} {i[:-1]}_ : register(t0);\n' for i in tex) + f'{T[outs[0]]} Code({", ".join(args)})\n{{\n{t}}}\nfloat4 main(float4 V : TEXCOORD0) : SV_Target0\n{{\n' + ''.join(f'{T[o[-1]]} o{k};\n' for k, o in enumerate(outs[1:])) + f'float4 r = float4(Code({call}), 1.);\n' + ''.join(f'r += o{k}.{"xxxx"};\n' for k in range(len(outs) - 1)) + 'return r;\n}\n'
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / 'x.frag'; p.write_text(src)
        r = subprocess.run(['glslangValidator', '-D', '-V', '-S', 'frag', '-e', 'main', '-o', d + '/x.spv', str(p)], capture_output=True, text=True)
    n += 1
    if r.returncode: bad += 1; print('FAIL', f.name, r.stdout[:900])
print(f'{"FAIL" if bad else "PASS"} hlsl: {n - bad} of {n} files compile')
sys.exit(bool(bad))
