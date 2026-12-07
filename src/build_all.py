# -*- coding: utf-8 -*-
"""并行把日志目录下的全部日志转成特征文件（每文件一个 .feat），供后续抽样合并训练。

用法:
    python build_all.py                              # 默认：三个课件场景 → data\\feat
    python build_all.py --src "data\\collect\\nlos" --out "data\\feat_nlos"
    python build_all.py --src "data\\collect\\action" --scenes "走,坐,站" --out "data\\feat_action"

输出: <out>\\<场景>__<文件名>.feat，每行 <label> 1:v1 2:v2 ... 59:v59
"""
import argparse
import glob
import os
import sys
import time
import traceback
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_dataset_rt as B  # noqa: E402

WORK = os.path.dirname(HERE)
DEFAULT_SRC = os.path.join(WORK, '..', '数据集', '发出给高校学生')
DEFAULT_OUT = os.path.join(WORK, 'data', 'feat')
DEFAULT_SCENES = '穿墙场景,公寓场景,小会议室场景'

OUTDIR = DEFAULT_OUT


def job(path):
    scene = os.path.basename(os.path.dirname(path))
    stem = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(OUTDIR, '%s__%s.feat' % (scene, stem))
    if os.path.exists(out) and os.path.getsize(out) > 0:
        with open(out, 'r', encoding='utf-8') as f:
            n = sum(1 for _ in f)
        return (scene, stem, -1, n, 0.0, 'skip')
    t0 = time.time()
    try:
        r = B.run([path], out, quiet=True)
        return (scene, stem, r['frames'], r['feats'], time.time() - t0, 'ok')
    except Exception:
        return (scene, stem, 0, 0, time.time() - t0, traceback.format_exc()[-300:])


def main():
    global OUTDIR
    ap = argparse.ArgumentParser(description='并行提取 CSI 日志特征')
    ap.add_argument('--src', default=DEFAULT_SRC,
                    help='日志根目录，其下每个子目录是一个类别/场景')
    ap.add_argument('--scenes', default=DEFAULT_SCENES,
                    help='要处理的子目录名，逗号分隔；空字符串表示全部子目录')
    ap.add_argument('--out', default=DEFAULT_OUT, help='.feat 输出目录')
    ap.add_argument('--jobs', type=int, default=3, help='并行进程数')
    args = ap.parse_args()

    OUTDIR = os.path.abspath(args.out)
    os.makedirs(OUTDIR, exist_ok=True)

    src = os.path.abspath(args.src)
    if not os.path.isdir(src):
        raise SystemExit('源目录不存在: %s' % src)

    if args.scenes.strip():
        scenes = [s.strip() for s in args.scenes.split(',') if s.strip()]
    else:
        scenes = sorted(d for d in os.listdir(src) if os.path.isdir(os.path.join(src, d)))

    files = []
    for s in scenes:
        got = sorted(glob.glob(os.path.join(src, s, '*.txt')))
        if not got:
            print('  [跳过] %s：目录下没有 .txt' % s, flush=True)
        files.extend(got)

    print('源目录 %s\n输出 %s\n场景 %s\n文件数 %d'
          % (src, OUTDIR, ','.join(scenes), len(files)), flush=True)
    if not files:
        raise SystemExit('没有找到日志文件')

    t0 = time.time()
    tot_f = tot_s = 0
    with Pool(processes=max(1, args.jobs)) as pool:
        for i, (scene, stem, frames, feats, sec, status) in enumerate(
                pool.imap_unordered(job, files), 1):
            tot_f += max(frames, 0)
            tot_s += feats
            print('[%2d/%d] %-8s %-52s 帧=%-7d 样本=%-7d %5.1fs %s'
                  % (i, len(files), scene, stem[:52], frames, feats, sec,
                     '' if status == 'ok' else status), flush=True)
    el = time.time() - t0
    print('\n===== 完成 用时 %.1f min  帧=%d  样本=%d =====' % (el / 60, tot_f, tot_s))


if __name__ == '__main__':
    main()
