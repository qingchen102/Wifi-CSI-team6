"""12 小时静置测试：分段续采，崩了也不怕。

用法：
    python run_soak.py --hours 12 --port COM5
    python run_soak.py --hours 12 --port COM5 --chunk 600     # 每 10 分钟一段
    python run_soak.py --status                               # 只看进度

原理：
- 每次只录 --chunk 秒，录完立刻把帧数累加进进度文件，再开下一段。
- 所有数据追加到同一个文件 soak_YYYYmmdd.txt（断点续采，不新建文件）。
- 中途蓝屏/断电/串口掉线：重启后重跑同一条命令，会接着上次的进度继续，
  直到累计满 --hours 小时为止。
- 进度存在 soak_progress.json，随时可以看。
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import collect  # noqa: E402

DEFAULT_DIR = os.path.join(os.path.dirname(HERE), 'data', 'collect', 'soak')


def load_progress(path):
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {'seconds': 0.0, 'frames': 0, 'chunks': 0, 'started': None}


def save_progress(path, p):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hours', type=float, default=12.0)
    ap.add_argument('--chunk', type=int, default=600, help='每段秒数，默认 600（10 分钟）')
    ap.add_argument('--port', default='COM5')
    ap.add_argument('--dir', default=DEFAULT_DIR)
    ap.add_argument('--status', action='store_true', help='只看进度')
    args = ap.parse_args()

    os.makedirs(args.dir, exist_ok=True)
    prog_path = os.path.join(args.dir, 'soak_progress.json')
    p = load_progress(prog_path)
    target = args.hours * 3600

    if args.status:
        print('目标 %.1f 小时，已完成 %.2f 小时（%.1f%%）'
              % (args.hours, p['seconds'] / 3600, 100.0 * p['seconds'] / target))
        print('帧数 %d，段数 %d，开始于 %s' % (p['frames'], p['chunks'], p['started']))
        print('数据文件：%s' % p.get('file', '(还没开始)'))
        return 0

    if p['seconds'] >= target:
        print('已经采满了：%.2f 小时 / 目标 %.1f 小时' % (p['seconds'] / 3600, args.hours))
        return 0

    if not p.get('started'):
        p['started'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        p['file'] = os.path.join(args.dir, 'soak_%s.txt' % datetime.now().strftime('%Y%m%d'))

    print('=' * 66)
    print('  静置测试：目标 %.1f 小时，已完成 %.2f 小时' % (args.hours, p['seconds'] / 3600))
    print('  数据文件：%s' % p['file'])
    print('  每段 %d 秒，录完自动接下一段；Ctrl+C 可暂停，重跑命令继续' % args.chunk)
    print('=' * 66)

    while p['seconds'] < target:
        left = target - p['seconds']
        if left < 5:
            break
        sec = max(5, int(min(args.chunk, left)))
        print()
        print('[第 %d 段] 再采 %d 秒（累计 %.2f / %.1f 小时）'
              % (p['chunks'] + 1, sec, p['seconds'] / 3600, args.hours))
        try:
            r = collect.record(args.dir, sec, port=args.port, quiet=False,
                               wait=60, prep=0, append_to=p['file'])
        except KeyboardInterrupt:
            print('\n  已暂停。重跑同一条命令可继续。')
            save_progress(prog_path, p)
            return 0
        except Exception as e:
            print('  这一段失败：%s' % e)
            print('  30 秒后重试（Ctrl+C 退出）')
            try:
                time.sleep(30)
            except KeyboardInterrupt:
                save_progress(prog_path, p)
                return 0
            continue

        if not r or r.get('frames', 0) < sec * 20:
            if r and r.get('error'):
                print('  这一段失败：%s' % r['error'])
                print('  检查板子是否插好、串口是否被别的窗口占用；30 秒后重试')
            else:
                print('  这一段帧数异常（%s 帧），30 秒后重试' % (r or {}).get('frames'))
            time.sleep(30)
            continue

        p['seconds'] += r['seconds']
        p['frames'] += r['frames']
        p['chunks'] += 1
        save_progress(prog_path, p)
        print('  本段 %d 帧 / %.1f 秒 → 累计 %.2f 小时（%.1f%%）'
              % (r['frames'], r['seconds'], p['seconds'] / 3600,
                 100.0 * p['seconds'] / target))

    print()
    print('=' * 66)
    print('  完成：共 %.2f 小时，%d 帧，%d 段' % (p['seconds'] / 3600, p['frames'], p['chunks']))
    print('  数据：%s' % p['file'])
    print('=' * 66)
    return 0


if __name__ == '__main__':
    sys.exit(main())
