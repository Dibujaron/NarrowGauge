"""The Myton block: the 11 x 11 tiles round Myton (x, y in -5..5), smoothed and greened by hand on 2026-12-06
(smooth.py, green.py) and since then their own source (tools/build_terrain.py never rebuilds them). They are the one
terrain input that can't be fetched again, so they are kept in the repository, losslessly packed:
lore/terrain-survey/myton-block.tar.xz (~15 MB), each tile_X_Y.riff with its heights stored as 2D differences (they
compress far better), restored bit for bit by `unpack`.

usage: python tools/myton_block.py pack   [--from DIR]   (default: the pre-carve set; writes the archive)
       python tools/myton_block.py unpack --to DIR       (writes the block's tile_*.riff into DIR)
       python tools/myton_block.py check  [--from DIR]   (the archive against DIR's tiles, bit for bit)
"""
import argparse, glob, io, lzma, os, struct, sys, tarfile
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from smooth import chunks
import terrain_paths as tp

ARCH = os.path.join(tp.ROOT, 'lore', 'terrain-survey', 'myton-block.tar.xz')
BLOCK = 5
def in_block(fn):
    _, sx, sy = os.path.basename(fn)[:-5].split('_'); return abs(int(sx)) <= BLOCK and abs(int(sy)) <= BLOCK

def _heights(b):
    i, _ = chunks(b)[b'RHGT']; w, h = struct.unpack('<II', b[i + 12:i + 20]); return i + 20, w, h
def encode(raw):
    b = bytearray(raw); s, w, h = _heights(b)
    v = np.frombuffer(bytes(b[s:s + w * h * 2]), '<u2').reshape(h, w).astype(np.int64)
    d = np.diff(np.diff(v, axis=1, prepend=0), axis=0, prepend=0) % 65536
    b[s:s + w * h * 2] = d.astype('<u2').tobytes(); return bytes(b)
def decode(enc):
    b = bytearray(enc); s, w, h = _heights(b)
    d = np.frombuffer(bytes(b[s:s + w * h * 2]), '<u2').reshape(h, w).astype(np.int64)
    v = np.cumsum(np.cumsum(d, axis=0), axis=1) % 65536
    b[s:s + w * h * 2] = v.astype('<u2').tobytes(); return bytes(b)

def read_archive():
    with tarfile.open(ARCH, 'r:xz') as t:
        return {m.name: decode(t.extractfile(m).read()) for m in t.getmembers() if m.isfile()}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['pack', 'unpack', 'check'])
    ap.add_argument('--from', dest='src', default=tp.PRECARVE)
    ap.add_argument('--to')
    a = ap.parse_args()
    if a.cmd == 'pack':
        files = sorted(f for f in glob.glob(os.path.join(a.src, 'tile_*.riff')) if in_block(f))
        if len(files) != (2 * BLOCK + 1) ** 2: sys.exit(f'{len(files)} block tiles in {a.src}, expected {(2 * BLOCK + 1) ** 2}')
        with tarfile.open(ARCH, 'w:xz', preset=9 | lzma.PRESET_EXTREME) as t:
            for f in files:
                enc = encode(open(f, 'rb').read()); assert decode(enc) == open(f, 'rb').read()
                ti = tarfile.TarInfo(os.path.basename(f)); ti.size = len(enc); ti.mtime = 0
                t.addfile(ti, io.BytesIO(enc))
        print(f'{ARCH}: {len(files)} tiles, {os.path.getsize(ARCH) / 1e6:.1f} MB')
    elif a.cmd == 'unpack':
        if not a.to: sys.exit('unpack needs --to')
        os.makedirs(a.to, exist_ok=True); T = read_archive()
        for k, v in T.items(): open(os.path.join(a.to, k), 'wb').write(v)
        print(f'{len(T)} Myton block tiles into {a.to}')
    else:
        T = read_archive(); bad = [k for k, v in T.items() if open(os.path.join(a.src, k), 'rb').read() != v]
        print(f'{len(T)} tiles, {len(bad)} differ from {a.src}' + (': ' + ' '.join(bad[:8]) if bad else ''))
        sys.exit(1 if bad else 0)
