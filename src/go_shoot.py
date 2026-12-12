# -*- coding: utf-8 -*-
"""一条命令搞定拍摄房间补录：自动找端口 → 自检 → 直接开录。

用法（在 scripts 目录下）：
    python go_shoot.py
    python go_shoot.py --room 实验室 --ap 2.8 --person 麻轩诚

它会：
  1) 自动找 ESP32 的串口（CP210x），找不到会列出所有端口让你选
  2) 等板子重启联网（约 20 秒）确认 CSI 在流、速率正常（约 50 Hz）
  3) 问几个问题（房间/高度/距离/姓名，直接回车用默认值）
  4) 调用 collect_plan.py --phase shoot --auto 开始 13 段采集
"""
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

def py_exe():
    """找可用的 python 解释器：Store 版 sys.executable 常指向不存在的别名。"""
    import shutil
    for c in (shutil.which('python'), shutil.which('python3'), sys.executable):
        if c and os.path.exists(c):
            return c
    return 'python'



def find_port():
    from serial.tools import list_ports
    cands = []
    for p in list_ports.comports():
        d = (p.description or '') + ' ' + (p.hwid or '')
        if 'CP210' in d or '10C4' in d.upper() or 'Silicon Labs' in d:
            cands.append(p.device)
    if len(cands) == 1:
        return cands[0], []
    ports = [p.device for p in list_ports.comports()]
    return (cands[0] if cands else None), ports


def preflight(port, wait_max=35, measure=5):
    """打开串口等板子出数据。

    注意：打开 CP210x 会让板子复位，它要重启 + 联网约 20 秒才吐 CSI_DATA，
    所以不能只等 6 秒。先等第一帧（最多 wait_max 秒），再测 measure 秒的速率。
    """
    import serial
    print('\n[自检] 打开 %s，等板子出数据（它会被复位，重启联网约 20 秒）…' % port, flush=True)
    try:
        ser = serial.Serial()
        ser.port, ser.baudrate, ser.timeout = port, 921600, 1
        ser.dtr = False
        ser.rts = False
        ser.open()
    except Exception as e:
        print('  打不开串口：%s' % e)
        print('  → 板子没插好 / 端口被别的程序占用（课件 GUI、run_realtime.py 都会抢）')
        return False

    t0 = time.time()
    first = None
    n = 0
    ts = []
    last_note = 0.0
    try:
        while time.time() - t0 < wait_max:
            line = ser.readline()
            if not line:
                continue
            s = line.decode('utf-8', 'ignore').strip()
            if not s.startswith('CSI_DATA'):
                continue
            if first is None:
                first = time.time()
                print('  收到第一帧（等了 %.1f 秒），再测 %d 秒速率…' % (first - t0, measure))
            n += 1
            f = s.split(',')
            try:
                ts.append(int(f[9]))
            except (ValueError, IndexError):
                pass
            if time.time() - first >= measure:
                break
            if first is None and time.time() - t0 - last_note > 5:
                last_note = time.time() - t0
                print('  …等待中 %.0f 秒（板子重启/联网中）' % (time.time() - t0), flush=True)
    finally:
        ser.close()

    if n == 0:
        print('  等了 %.0f 秒仍没有 CSI_DATA。' % wait_max)
        print('  → ① 路由器电源开着吗？2.4G 是否还是 11bgn 兼容模式？')
        print('  → ② 板子连不上 WiFi 就不会出数据；按一下 RESET 再跑一次')
        print('  → ③ USB 线是否插在板子下面那个口（CP210x）')
        return False

    dur = time.time() - first
    rate = (n - 1) / ((ts[-1] - ts[0]) / 1e6) if len(ts) > 10 and ts[-1] > ts[0] else n / max(dur, 1e-6)
    print('  收到 %d 帧，%.1f Hz' % (n, rate))
    if rate < 30:
        print('  ⚠ 速率偏低（正常约 50 Hz），可能信号弱或串口不稳；建议重插一次')
    print('  ✓ 自检通过\n')
    return True


def ask(prompt, default):
    v = input('%s [%s]: ' % (prompt, default)).strip()
    return v if v else default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', default=None)
    ap.add_argument('--room', default=None)
    ap.add_argument('--height', default=None)
    ap.add_argument('--ap', default=None)
    ap.add_argument('--person', default=None)
    ap.add_argument('--prep', type=int, default=8)
    ap.add_argument('--skip-preflight', action='store_true')
    ap.add_argument('--auto', action='store_true',
                    help='自动连播（默认手动：每段等你按回车）')
    args = ap.parse_args()

    print('=' * 62)
    print('  拍摄房间补录 · 一条命令版')
    print('=' * 62)
    print("""
开始前确认这 5 件事（决定数据能不能用）：
  1. 板子和路由器都离地约 1.2 m，间距量准并记下来
  2. 地面贴好 1 m / 2 m / 3 m 标记，站在连线上
  3. 电脑位置固定，USB 线插板子【下面】那个口
  4. 录"无人"时必须所有人都出门（包括你），用倒计时跑出去
  5. 空调、灯的状态和拍摄时保持一致
""")

    port = args.port
    if not port:
        port, allports = find_port()
        if port:
            print('自动识别到板子端口：%s' % port)
        else:
            print('没自动认出 CP210x。当前端口：%s' % (', '.join(allports) or '（无）'))
            port = ask('请手动输入端口', 'COM5')

    if not args.skip_preflight:
        if not preflight(port):
            print('\n自检没通过，先别采。排查完再跑一次本命令。')
            return 1

    room = args.room or ask('房间名（写进台账，如：实验室 / 宿舍客厅）', '拍摄房间')
    height = args.height or ask('板子离地高度（米）', '1.2')
    apd = args.ap or ask('路由器到板子的距离（米）', '2.8')
    person = args.person or ask('参与人姓名', '')

    cmd = [py_exe(), os.path.join(HERE, 'collect_plan.py'),
           '--phase', 'shoot', '--port', port, '--prep', str(args.prep),
           '--room', room, '--height', height, '--ap', apd, '--person', person]
    if args.auto:
        cmd.append('--auto')
    print('\n开始采集：13 段 / 约 20 分钟')
    if args.auto:
        print('自动模式：每段板子就绪后倒计时 %d 秒自动开录。' % args.prep)
    else:
        print('手动模式：每段都会停下来等你按回车；按回车后板子就绪再倒计时 %d 秒。' % args.prep)
    print('中途想停按 Ctrl+C，已录的不会丢。\n')
    time.sleep(1.5)
    rc = subprocess.call(cmd)
    print('\n采集进程结束（退出码 %d）。' % rc)
    print('下一步：跑 check_shoot.py 看无人/有人判对率是否达标。')
    return rc


if __name__ == '__main__':
    sys.exit(main())
