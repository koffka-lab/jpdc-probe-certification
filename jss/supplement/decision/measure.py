"""CPU WebP measurement. Use --check for a live replay or --out NEW_DIR to collect."""
import argparse
import ctypes as ct
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import site
from tempfile import TemporaryDirectory
import numpy as np

ROOT = Path(__file__).resolve().parent
BUILDS = ('0.6.1', '1.5.0', '1.6.0')
QUALITIES = (25, 40, 50, 65)
FACTORS = (2, 4, 8)
PERCENT = (90, 82, 77)
CAL = 600
TEST = 1197
HASHES = (
    '743847c1b1b47713c416cbaa93f12b9a89bd6e7eea872779cb913d69e2c99dd2',
    '5f547b804f9c8f70aa2d64a70d49eb406ec4e295fa0772ebcadfba719f8c8668',
    '6a97159a7c36acacb112618eb74720c97bbab4ecc499a8bfeb495dd726285259',
)


def paths():
    roots = [Path(s) for s in site.getsitepackages()+[site.getusersitepackages()]]
    def wheel(folder, index):
        for root in roots:
            for path in sorted((root/folder).glob('libwebp-*.so*')):
                if sha256(path.read_bytes()).hexdigest() == HASHES[index]:
                    return path
        raise RuntimeError(f'Missing pinned {folder} binary. Supply --libraries in version order.')
    return (wheel('cadquery_ocp.libs', 0), Path('/usr/lib/x86_64-linux-gnu/libwebp.so.7'),
            wheel('pillow.libs', 2))


class Codec:
    def __init__(self, path, index):
        path = Path(path).resolve(strict=True)
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != HASHES[index]:
            raise RuntimeError(f'Binary digest mismatch for {BUILDS[index]}')
        lib = ct.CDLL(str(path), mode=ct.RTLD_LOCAL)
        def bind(name, result, *args):
            fn = getattr(lib, 'WebP'+name)
            fn.argtypes, fn.restype = args, result
            return fn
        def version(kind):
            n = bind('Get'+kind+'Version', ct.c_int)()
            return '.'.join(str((n >> shift) & 255) for shift in (16, 8, 0))
        self.meta = dict(encoder=version('Encoder'), decoder=version('Decoder'), sha256=digest)
        if self.meta['encoder'] != BUILDS[index] or self.meta['decoder'] != BUILDS[index]:
            raise RuntimeError('Unexpected codec version')
        ptr, integer = ct.c_void_p, ct.c_int
        self.encode = bind('EncodeRGB', ct.c_size_t, ptr, integer, integer, integer,
                           ct.c_float, ct.POINTER(ptr))
        self.decode = bind('DecodeRGB', ptr, ptr, ct.c_size_t,
                           ct.POINTER(integer), ct.POINTER(integer))
        self.free = bind('Free', None, ptr)

    def score(self, rgb, quality):
        h, w, _ = rgb.shape
        encoded, decoded = ct.c_void_p(), None
        width, height = ct.c_int(), ct.c_int()
        try:
            n = self.encode(rgb.ctypes.data, w, h, 3*w, quality, ct.byref(encoded))
            if not n or not encoded:
                return -1
            decoded = self.decode(encoded, n, ct.byref(width), ct.byref(height))
            if not decoded or (width.value, height.value) != (w, h):
                return -2
            raw = np.frombuffer(ct.string_at(decoded, rgb.size), np.uint8)
            delta = raw.astype(np.int32)-rgb.reshape(-1)
            return int((delta*delta).sum(dtype=np.int64))
        finally:
            if decoded:
                self.free(decoded)
            if encoded:
                self.free(encoded)


def corpus():
    import sklearn
    from sklearn.datasets import load_digits
    if not sklearn.__version__.startswith('1.8.'):
        raise RuntimeError('Use scikit-learn 1.8 for the live measurement')
    raw = load_digits().images
    pixels = raw.astype(np.uint8)
    if raw.shape != (CAL+TEST, 8, 8) or not np.array_equal(pixels, raw) or pixels.max() > 16:
        raise RuntimeError('Unexpected digit data')
    return pixels


def expand(pixels, factor):
    grey = ((255*pixels.astype(np.uint16)+8)//16).astype(np.uint8)
    large = grey.repeat(factor, axis=1).repeat(factor, axis=2)
    return np.ascontiguousarray(large[:, :, :, None].repeat(3, axis=3))


def calibrate(out, codecs, pixels):
    scores = np.empty((3, CAL), np.int32)
    for e, factor in enumerate(FACTORS):
        scores[e] = [codecs[1].score(rgb, 40) for rgb in expand(pixels[:CAL], factor)]
    if (scores < 0).any():
        raise RuntimeError('A calibration round trip failed. No threshold defined.')
    ranks = [(p*CAL+99)//100 for p in PERCENT]
    limits = [int(np.sort(x)[r-1]) for x, r in zip(scores, ranks)]
    record = dict(builds=[c.meta for c in codecs], calibration_build=BUILDS[1],
                  calibration_quality=40, calibration_size=CAL, test_size=TEST,
                  corpus_sha256_uint8=sha256(pixels.tobytes()).hexdigest(),
                  factors=FACTORS, percentiles=PERCENT, ranks=ranks, limits=limits,
                  qualities=QUALITIES, plan_sha256=sha256((ROOT/'PLAN.md').read_bytes()).hexdigest())
    np.savez_compressed(out/'calibration.npz', sse=scores)
    (out/'calibration.json').write_text(json.dumps(record, indent=2)+'\n')
    print('Saved calibration before evaluation.', limits, flush=True)


def evaluate(out, codecs, pixels):
    record = json.loads((out/'calibration.json').read_text())
    limits = np.array(record['limits'])
    scores = np.empty((3, 4, 3, TEST), dtype=np.int32)
    for e, factor in enumerate(FACTORS):
        inputs = expand(pixels[CAL:], factor)
        for j, codec in enumerate(codecs):
            for k, q in enumerate(QUALITIES):
                scores[j, k, e] = [codec.score(rgb, q) for rgb in inputs]
    np.savez_compressed(out/'scores.npz', sse=scores)
    settings = np.array(list(product(range(3), QUALITIES, QUALITIES, QUALITIES)), dtype=np.int32)
    keys = np.searchsorted(QUALITIES, settings[:, 1:])
    selected = scores[settings[:, :1], keys, np.arange(3)]
    fail = ((selected < 0) | (selected > limits[:, None])).astype(np.uint8)
    np.savez_compressed(out/'profiles.npz', fail=fail, settings=settings)
    print('Saved', scores.size, 'test scores. Codec errors', (scores < 0).sum(), flush=True)


def collect(out, libraries):
    codecs = [Codec(p, i) for i, p in enumerate(libraries)]
    pixels = corpus()
    calibrate(out, codecs, pixels)
    evaluate(out, codecs, pixels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='remeasure and compare with this archive')
    mode.add_argument('--out', type=Path, help='new directory for the five measurement files')
    parser.add_argument('--libraries', nargs=3, type=Path, help='three pinned binaries in version order')
    args = parser.parse_args()
    libraries = args.libraries or paths()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        collect(args.out, libraries)
        return
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        collect(out, libraries)
        if (out/'calibration.json').read_bytes() != (ROOT/'calibration.json').read_bytes():
            raise RuntimeError('Calibration record mismatch')
        for file in ('calibration.npz', 'scores.npz', 'profiles.npz'):
            with np.load(out/file) as actual, np.load(ROOT/file) as ref:
                if set(actual.files) != set(ref.files):
                    raise RuntimeError('Unexpected arrays in '+file)
                for key in ref.files:
                    np.testing.assert_array_equal(actual[key], ref[key], strict=True)
    print('PASS. Live replay matched 1,800 calibration and 43,092 test scores and all 192 profiles.')


if __name__ == '__main__':
    main()
