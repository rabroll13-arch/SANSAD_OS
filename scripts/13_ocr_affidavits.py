"""Text recognition for downloaded affidavits with RapidOCR (offline), several processes at once. Resumable.
Run with .ocr/Scripts/python.exe. Output goes to a temporary folder outside the project, because pages include PAN numbers and addresses."""
import sys, json, os, time, logging
from pathlib import Path
from multiprocessing import Pool

R = Path(__file__).resolve().parent.parent
PDF = R / 'affidavits' / 'pdf'
E = None


def init():
    global E
    os.environ['OMP_NUM_THREADS'] = '6'
    logging.disable(logging.CRITICAL)
    from rapidocr import RapidOCR
    E = RapidOCR(params={'EngineConfig.onnxruntime.intra_op_num_threads': 6, 'EngineConfig.onnxruntime.inter_op_num_threads': 1, 'Global.use_cls': False, 'Det.limit_side_len': 1100, 'Det.limit_type': 'max'})


def one(a):
    f, dst, want = a
    import pypdfium2, numpy as np
    try:
        d = pypdfium2.PdfDocument(str(f))
        pages = []
        for i in range(len(d)):
            if i not in want:
                pages.append([])
                continue
            p = d[i]
            w, h = p.get_size()
            im = np.array(p.render(scale=1200 / min(w, h)).to_pil().convert('RGB'))
            r = E(im)
            L = []
            if r.boxes is not None:
                for b, t, s in zip(r.boxes, r.txts, r.scores):
                    if s > 0.5:
                        x0, y0 = b[:, 0].min(), b[:, 1].min()
                        L.append([t, int(x0), int(y0), int(b[:, 0].max() - x0), int(b[:, 1].max() - y0)])
            pages.append(L)
        tmp = str(dst) + '.tmp'
        json.dump(pages, open(tmp, 'w', encoding='utf8'))
        os.replace(tmp, dst)
        return None
    except Exception as e:
        return f'{f.name}: {e!r}'[:200]


if __name__ == '__main__':
    OUT = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    n = int(sys.argv[2])
    lim = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6
    PG = json.load(open(R / 'affidavits' / 'pages.json'))
    todo = [(f, OUT / (f.stem + '.json'), set(PG[f.stem]['pages'])) for f in sorted(PDF.glob('*.pdf')) if not (OUT / (f.stem + '.json')).exists() and PG[f.stem]['english'] and PG[f.stem]['b'] is not None]
    step = max(1, len(todo) // lim)
    todo = todo[::step][:lim]
    t0 = time.time()
    with Pool(n, init) as P:
        for i, e in enumerate(P.imap_unordered(one, todo)):
            if e:
                print('ERR', e, flush=True)
            if i % 20 == 0:
                print(i, len(todo), round(time.time() - t0), flush=True)
    print('done', len(list(OUT.glob('*.json'))), round(time.time() - t0), flush=True)
