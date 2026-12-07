# -*- coding: utf-8 -*-
"""采集一段 CSI 原始日志（供动作检测 / NLOS / 手捂 bug 复现 / 人数标定使用）。

与课件 Collect_CSI_DataSet.py 的区别：
  - 输出目录最后一级自动当标签，文件名带时间戳，不会覆盖
  - 先等板子连上（丢弃启动日志），等第一帧 CSI_DATA 才开始计时
  - 每秒打印一次进度，Ctrl+C 可提前结束，已写入的内容保留

用法:
    python collect.py --out "data\\collect\\action\\走" --sec 90
    python collect.py --out "data\\collect\\nlos\\隔墙_有人" --sec 120

批量按计划采集请用 collect_plan.py。
"""
import argparse
import datetime
import os
import sys
import time

import serial


def record(outdir, sec, port='COM5', baud=921600, quiet=False, wait=20):
    """采集一段，返回 {'path','frames','seconds','rate'}；失败返回 {'error': ...}。"""
    outdir = os.path.abspath(outdir)
    os.makedirs(outdir, exist_ok=True)
    label = os.path.basename(outdir.rstrip('\\/'))
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    path = os.path.join(outdir, '%s_%s.txt' % (label, stamp))

    def say(*a):
        if not quiet:
            print(*a, flush=True)

    try:
        ser = serial.Serial(port, baud, timeout=0.2)
    except Exception as e:
        return {'error': '打不开串口 %s: %s' % (port, e)}

    time.sleep(0.3)
    ser.reset_input_buffer()

    say('  等待板子就绪（最多 %d 秒）...' % wait)
    t_wait = time.time()
    started = False
    f = None
    frames = 0
    t0 = 0.0
    last = -1.0
    try:
        while True:
            line = ser.readline()
            if not line:
                if not started and time.time() - t_wait > wait:
                    return {'error': '20 秒内没收到 CSI_DATA（检查路由器兼容模式 / 按 RESET）'}
                continue
            if b'CSI_DATA' not in line:
                continue
            if not started:
                started = True
                f = open(path, 'w', encoding='utf-8', newline='\n')
                t0 = time.time()
                say('  开始写入...')
            f.write(line.decode('utf-8', 'ignore').rstrip('\r\n') + '\n')
            frames += 1

            el = time.time() - t0
            if el - last >= 2.0:
                last = el
                say('    %5.1fs / %ds   帧 %6d   %5.1f Hz   剩余 %4.1fs'
                    % (el, sec, frames, frames / el if el else 0,
                       max(0.0, sec - el)))
            if el >= sec:
                break
    except KeyboardInterrupt:
        say('  手动结束。')
    finally:
        try:
            ser.close()
        except Exception:
            pass
        if f is not None:
            f.flush()
            f.close()

    if not started:
        return {'error': '没有采集到数据'}
    el = time.time() - t0
    return {'path': path, 'frames': frames, 'seconds': el,
            'rate': frames / max(el, 1e-6)}


def main():
    ap = argparse.ArgumentParser(description='采集一段 CSI 原始日志')
    ap.add_argument('--out', required=True,
                    help='输出目录，最后一级作为标签，如 data\\collect\\action\\走')
    ap.add_argument('--sec', type=int, default=90, help='采集秒数（从第一帧 CSI 起算）')
    ap.add_argument('--port', default='COM5')
    ap.add_argument('--baud', type=int, default=921600)
    ap.add_argument('--note', default='', help='备注（仅打印）')
    args = ap.parse_args()

    label = os.path.basename(os.path.abspath(args.out).rstrip('\\/'))
    print('=' * 62)
    print('  采集: %s   %d 秒' % (label, args.sec))
    if args.note:
        print('  备注: %s' % args.note)
    print('=' * 62)

    r = record(args.out, args.sec, args.port, args.baud)
    if 'error' in r:
        print(r['error'])
        return 3
    print('-' * 62)
    print('完成: %s' % r['path'])
    print('帧数 %d  时长 %.1f 秒  平均 %.1f Hz' % (r['frames'], r['seconds'], r['rate']))
    d = os.path.dirname(r['path'])
    others = [x for x in sorted(os.listdir(d)) if x.endswith('.txt')]
    print('该目录现有 %d 个日志' % len(others))
    return 0


if __name__ == '__main__':
    sys.exit(main())
