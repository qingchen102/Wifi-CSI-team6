# -*- coding: utf-8 -*-
"""统计 demo_live.py 的 CSV 日志：静置测试有没有误触发、每次多久、发生在几点。

用法:
  python src/idle_report.py logs/demo_20261208_220000.csv
  python src/idle_report.py logs/*.csv --skip 60        # 跳过开头 60 秒（人离开房间的时间）
  python src/idle_report.py x.csv --expect exist         # 有人场景：统计漏判（判成无人的时段）

判定（课件 8.2：静态 12 小时内无误触发）：
  误触发 = 表决后状态从"无人"变成"有人"的一次事件，持续多久都算 1 次。
"""
import argparse
import csv
import glob
import sys


def load(path):
    rows = []
    with open(path, 'r', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if not r.get('state'):
                continue
            try:
                r['state'] = int(float(r['state']))
                r['elapsed_s'] = float(r['elapsed_s'])
                r['held'] = int(r.get('held') or 0)
                r['ratio'] = float(r['vote_ratio'])
            except (ValueError, KeyError):
                continue
            rows.append(r)
    return rows


def segments(rows, target):
    """返回状态 == target 的连续时段 [(开始行, 结束行)]。"""
    segs, start = [], None
    for i, r in enumerate(rows):
        if r['state'] == target and start is None:
            start = i
        elif r['state'] != target and start is not None:
            segs.append((rows[start], rows[i - 1]))
            start = None
    if start is not None:
        segs.append((rows[start], rows[-1]))
    return segs


def report(path, skip, expect):
    rows = [r for r in load(path) if r['elapsed_s'] >= skip]
    print('=' * 64)
    print('文件: %s' % path)
    if not rows:
        print('  没有有效记录')
        return None
    t0, t1 = rows[0]['time'], rows[-1]['time']
    dur = rows[-1]['elapsed_s'] - rows[0]['elapsed_s']
    n = len(rows)
    on = sum(1 for r in rows if r['state'] == 1)
    held = sum(1 for r in rows if r['held'])
    raw_on = sum(1 for r in rows if int(r['raw']) == 1)
    print('  时间: %s → %s（%.2f 小时，%d 个判决窗口）' % (t0, t1, dur / 3600.0, n))
    print('  单窗口判有人: %d (%.3f%%)    表决后判有人: %d (%.3f%%)    信号受扰窗口: %d'
          % (raw_on, 100.0 * raw_on / n, on, 100.0 * on / n, held))

    bad_state = 1 if expect == 'none' else -1
    segs = segments(rows, bad_state)
    # 开头就处于该状态的那一段不算"触发"（例如表决还没收敛）
    events = [s for s in segs if s[0] is not rows[0]]
    head = [s for s in segs if s[0] is rows[0]]
    name = '误触发（无人→有人）' if expect == 'none' else '漏判（有人→无人）'
    print('  %s: %d 次' % (name, len(events)))
    pick, word = (max, '最高') if expect == 'none' else (min, '最低')
    for a, b in events:
        print('    %s  持续 %.1f s   %s有人票 %.0f%%'
              % (a['time'], b['elapsed_s'] - a['elapsed_s'], word,
                 100 * pick(float(r['vote_ratio']) for r in rows
                            if a['elapsed_s'] <= r['elapsed_s'] <= b['elapsed_s'])))
    bad = sum(1 for r in rows if r['state'] == bad_state)
    if head:
        a, b = head[0]
        print('  另有开头 %.1f s 一开始就处于该状态（表决未收敛或判错；人刚离开可用 --skip 跳过）'
              % (b['elapsed_s'] - a['elapsed_s']))
    ok = not events and bad == 0
    if expect == 'none':
        verdict = ('达标：0 次误触发' if ok else
                   '未达标：误触发 %d 次，判"有人"窗口占 %.1f%%，逐条对照时间查原因'
                   % (len(events), 100.0 * bad / n))
    else:
        verdict = ('全程判有人' if ok else '漏判 %d 次，判"无人"窗口占 %.1f%%'
                   % (len(events), 100.0 * bad / n))
    print('  结论: %s' % verdict)
    return dict(hours=dur / 3600.0, events=len(events))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('csv', nargs='+')
    ap.add_argument('--skip', type=float, default=0.0, help='跳过开头多少秒')
    ap.add_argument('--expect', choices=['none', 'exist'], default='none',
                    help='该段日志的真实情况：none=无人（统计误触发，默认）；exist=有人（统计漏判）')
    args = ap.parse_args()
    files = []
    for p in args.csv:
        files += sorted(glob.glob(p)) or [p]
    tot_h = tot_e = 0
    for p in files:
        r = report(p, args.skip, args.expect)
        if r:
            tot_h += r['hours']
            tot_e += r['events']
    if len(files) > 1:
        print('=' * 64)
        print('合计 %.2f 小时，事件 %d 次' % (tot_h, tot_e))
    return 0


if __name__ == '__main__':
    sys.exit(main())
