# -*- coding: utf-8 -*-
"""采完立刻检查：只用 shoot 组重训，看无人/有人判对率是否达标。

用法：
    python check_shoot.py
    python check_shoot.py --src "D:\\Wifi CSI\\实验工作区\\data\\collect"

判定标准（来自验收线）：
    无人 每段表决后 ≥ 95%
    有人（走动/活动）表决后 ≥ 95%
"""
import argparse
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def py_exe():
    """找可用的 python 解释器：Store 版 sys.executable 常指向不存在的别名。"""
    import shutil
    for c in (shutil.which('python'), shutil.which('python3'), sys.executable):
        if c and os.path.exists(c):
            return c
    return 'python'



def clean_short_files(src, min_lines=1500):
    """把误开/中断留下的短残片移到 _bad，避免污染训练。"""
    bad_dir = os.path.join(src, '_bad')
    moved = []
    for d in sorted(glob.glob(os.path.join(src, 'shoot', '*'))):
        if not os.path.isdir(d):
            continue
        for f in sorted(glob.glob(os.path.join(d, '*.txt'))):
            try:
                with open(f, 'r', encoding='utf-8', errors='ignore') as fh:
                    n = sum(1 for _ in fh)
            except OSError:
                continue
            if n < min_lines:
                os.makedirs(bad_dir, exist_ok=True)
                dst = os.path.join(bad_dir, os.path.basename(f)[:-4] + '_短残片.txt')
                try:
                    os.replace(f, dst)
                    moved.append((f, n))
                except OSError:
                    pass
    return moved


def count_files(src):
    out = {}
    for d in sorted(glob.glob(os.path.join(src, 'shoot', '*'))):
        if os.path.isdir(d):
            out[os.path.basename(d)] = len(glob.glob(os.path.join(d, '*.txt')))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=os.path.join(ROOT, 'data', 'collect'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'data', 'model', 'CSI_presence_room.pkl'))
    ap.add_argument('--cache', default=os.path.join(ROOT, 'data', 'feat_cache_shoot'))
    ap.add_argument('--vote', type=int, default=75)
    args = ap.parse_args()

    moved = clean_short_files(args.src)
    if moved:
        print('已剔除 %d 个短残片（<1500 行，误开/中断产生）：' % len(moved))
        for f, n in moved:
            print('  %s  (%d 行)' % (os.path.basename(f), n))
        print('')

    files = count_files(args.src)
    if not files:
        print('没找到 shoot 数据：%s' % os.path.join(args.src, 'shoot'))
        print('先把 go_shoot.py 跑完再来检查。')
        return 2
    print('shoot 组现有：')
    for k, v in files.items():
        print('  %-10s %d 段' % (k, v))
    n_neg = sum(v for k, v in files.items() if ('无人' in k))
    if n_neg < 3:
        print('\n⚠ 无人只有 %d 段，少于 3 段结论不可靠。' % n_neg)

    cmd = [py_exe(), os.path.join(HERE, 'retrain_presence.py'),
           '--src', args.src, '--groups', 'shoot',
           '--exclude', '155455', '155227',
           '--vote', str(args.vote), '--out', args.out, '--cache', args.cache]
    print('\n开始重训（首次提特征约 1-2 分钟）…\n')
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore')
    print(r.stdout[-4000:] if r.stdout else '')
    if r.returncode != 0:
        print(r.stderr[-2000:] if r.stderr else '')
        return r.returncode

    txt = r.stdout or ''
    def grab(kind):
        m = re.search(r'留一 · %s：单窗 ([\d.]+)%%   表决 %d 窗 ([\d.]+)%%' % (kind, args.vote), txt)
        return (float(m.group(2)) if m else None)

    neg = grab('无人')
    pos = grab('有人')
    print('=' * 56)
    if neg is None or pos is None:
        print('没解析到汇总行，请人工看上面的表。')
        return 1
    ok_neg = neg >= 95.0
    ok_pos = pos >= 95.0
    print('无人 表决判对率：%.2f%%   %s' % (neg, '达标 ✅' if ok_neg else '不达标 ❌（要求 ≥95%）'))
    print('有人 表决判对率：%.2f%%   %s' % (pos, '达标 ✅' if ok_pos else '不达标 ❌（要求 ≥95%）'))
    print('=' * 56)
    if ok_neg and ok_pos:
        print('\n两项都达标，可以继续采剩下的段，或者直接拿去拍。')
        print('模型已存：%s' % args.out)
        print('演示命令：python demo_live.py -p COM5 -m "%s"' % args.out)
        return 0
    print('\n先别往下采。可能原因与处理：')
    if not ok_neg:
        print('  · 无人判错：确认录的时候真没人（包括你自己）；4 段是否都在同一位置')
        print('  · 或者补录 2 段无人（隔 10 分钟），再跑一次本脚本')
    if not ok_pos:
        print('  · 有人判错：确认走动段人确实在 2 m 标记附近、动作幅度够大')
        print('  · 或把 --vote 降到 25（3.5 秒）再看，仍不行就补录走动')
    return 1


if __name__ == '__main__':
    sys.exit(main())
