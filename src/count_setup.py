# -*- coding: utf-8 -*-
"""一条命令完成人数标定：提特征 → 拟合规则 → 导出 JSON。

用法:
  python count_setup.py                       # 用默认目录
  python count_setup.py --src "data\\人数标定" --depth 2
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def run(script, args):
    cmd = [PY, os.path.join(HERE, script)] + args
    print('\n>>> ' + ' '.join(os.path.basename(c) for c in cmd), flush=True)
    r = subprocess.run(cmd)
    return r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=r'D:\Wifi CSI\实验工作区\data\人数标定')
    ap.add_argument('--csv', default=r'D:\Wifi CSI\实验工作区\data\count_feats.csv')
    ap.add_argument('--calib', default=r'D:\Wifi CSI\实验工作区\data\count_calib.json')
    ap.add_argument('--stride', type=int, default=50)
    ap.add_argument('--depth', type=int, default=3)
    ap.add_argument('--min-leaf', type=int, default=40)
    args = ap.parse_args()

    rc = run('build_count_dataset.py', ['--src', args.src, '--out', args.csv,
                                        '--stride', str(args.stride)])
    if rc:
        return rc
    rc = run('count_calibrate.py', ['--csv', args.csv, '--out', args.calib,
                                    '--depth', str(args.depth),
                                    '--min-leaf', str(args.min_leaf)])
    if rc:
        return rc
    print('\n完成。实时试跑:')
    print('  python rt_count.py --port COM5 -c "%s"' % args.calib)
    return 0


if __name__ == '__main__':
    sys.exit(main())
