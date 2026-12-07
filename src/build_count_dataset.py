# -*- coding: utf-8 -*-
"""从标定日志生成人数特征表（CSV）。

目录约定（子目录名以人数开头即可，中文/数字都行）：
  data\\人数标定\\
      0人\\  20261201_空房间_1.txt
      1人\\  20261201_一人坐_1.txt
      2人\\  20261201_两人坐_1.txt
      3人\\  20261201_三人坐_1.txt

用法:
  python build_count_dataset.py --src "data\\人数标定" --out "data\\count_feats.csv"
  python build_count_dataset.py --src "data\\人数标定" --out x.csv --stride 25
"""
import argparse
import csv
import glob
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from build_dataset_rt import parse_line, SUBC  # noqa: E402
from fast_preprocess import FastDataPreprocess  # noqa: E402
from csi_count import window_features, FEATURES  # noqa: E402

WIN = 150          # 3 秒窗口（50 Hz）


def class_of_dirname(name):
    m = re.match(r'^\s*(\d+)\s*人?', name)
    if not m:
        return None
    return int(m.group(1))


def collect(src):
    items = []
    for d in sorted(os.listdir(src)):
        full = os.path.join(src, d)
        if not os.path.isdir(full):
            continue
        c = class_of_dirname(d)
        if c is None:
            print('跳过（目录名不含人数）: %s' % d)
            continue
        files = sorted(glob.glob(os.path.join(full, '*.txt')))
        if not files:
            print('跳过（无 txt）: %s' % d)
            continue
        items.append((c, d, files))
    return items


def process_file(path, stride):
    dp = FastDataPreprocess(len(SUBC), 40, 30)
    buf = []
    out = []
    nframe = 0
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            mod = parse_line(line)
            if mod is None:
                continue
            nframe += 1
            filt = dp.hampel_filter_serizl__lenAdapt(mod)
            if len(filt) == 0:
                continue
            buf.append(filt)
            if len(buf) > WIN:
                buf.pop(0)
            if len(buf) == WIN and (nframe % stride == 0):
                feats = window_features(np.asarray(buf), empty_ref=1.0)
                if feats:
                    out.append(feats)
    return nframe, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=r'D:\Wifi CSI\实验工作区\data\人数标定')
    ap.add_argument('--out', default=r'D:\Wifi CSI\实验工作区\data\count_feats.csv')
    ap.add_argument('--stride', type=int, default=50, help='窗口步长（帧），默认 50 = 1 秒')
    args = ap.parse_args()

    if not os.path.isdir(args.src):
        print('目录不存在: %s' % args.src)
        return 1
    items = collect(args.src)
    if not items:
        print('没有找到带人数标签的子目录')
        return 1

    rows = []
    t0 = time.time()
    for cls, dname, files in items:
        for path in files:
            nframe, feats = process_file(path, args.stride)
            name = os.path.basename(path)
            for i, ft in enumerate(feats):
                rows.append(dict(cls=cls, file=name, win=i, **{k: ft[k] for k in FEATURES}))
            print('[%d人] %-40s 帧=%5d 窗口=%4d' % (cls, name[:40], nframe, len(feats)), flush=True)

    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    with open(args.out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['cls', 'file', 'win'] + FEATURES)
        w.writeheader()
        w.writerows(rows)

    print('\n===== 汇总 =====')
    print('文件 %d  窗口 %d  用时 %.1fs' % (sum(len(f) for _, _, f in items), len(rows), time.time() - t0))
    for cls, dname, files in items:
        n = sum(1 for r in rows if r['cls'] == cls)
        print('  %d 人: %d 窗口' % (cls, n))
    print('输出: %s' % args.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
