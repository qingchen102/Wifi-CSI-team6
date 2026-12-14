# -*- coding: utf-8 -*-
r"""拍摄前自检：串口 -> CSI 数据流 -> 模型加载，三关全绿再开拍。

用法：
    python scripts\preflight.py
    python scripts\preflight.py -p COM5 -m "交付物\04_模型\CSI_presence_final.model"
"""
import argparse
import os
import shutil
import sys
import time

DEFAULT_MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             '交付物', '04_模型', 'CSI_presence_final.model')
ASCII_DIR = r'D:\wifi_csi_work\model'


def find_cp210():
    from serial.tools import list_ports
    return [p for p in list_ports.comports()
            if 'CP210' in (p.description or '') or 'Silicon' in (p.description or '')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-p', '--port', default=None)
    ap.add_argument('-m', '--model', default=DEFAULT_MODEL)
    ap.add_argument('-s', '--seconds', type=float, default=5.0)
    args = ap.parse_args()

    print('=' * 60)
    print(' 拍摄前自检')
    print('=' * 60)

    # ---------- 1 串口 ----------
    print('\n[1/3] 串口')
    from serial.tools import list_ports
    cands = find_cp210()
    if args.port:
        port = args.port
        print('  使用指定端口 %s' % port)
    elif cands:
        port = cands[0].device
        print('  OK  %s  (%s)' % (port, cands[0].description))
    else:
        print('  FAIL  没找到 CP210x 设备。当前串口：')
        for p in list_ports.comports():
            print('        %-6s %s' % (p.device, p.description))
        print('  → 检查三件事：①线插在板子【下面】那个口 ②用的是数据线不是充电线 ③驱动装了没')
        return 2

    # ---------- 2 CSI 数据流 ----------
    print('\n[2/3] CSI 数据流（%.0f 秒）' % args.seconds)
    import serial
    try:
        ser = serial.Serial()
        ser.port = port
        ser.baudrate = 921600
        ser.timeout = 1
        ser.dtr = False
        ser.rts = False
        ser.open()
    except Exception as e:
        print('  FAIL  打不开 %s：%s' % (port, e))
        print('  → 串口被占用：关掉串口助手 / 上一个 python 窗口 / 课件的实时界面')
        return 2

    n = 0
    n_field = None
    t0 = time.time()
    sample = None
    while time.time() - t0 < args.seconds:
        line = ser.readline()
        if b'CSI_DATA' in line:
            n += 1
            if sample is None:
                sample = line.decode('utf-8', 'ignore').strip()
                parts = sample.split(',')
                n_field = len(parts)
    ser.close()

    if n == 0:
        print('  FAIL  %.0f 秒内没有 CSI_DATA' % args.seconds)
        print('  → 依次排查：')
        print('     1) 板子连上路由器了吗？板子上的灯常亮？')
        print('     2) 路由器 2.4G 的【兼容模式】开了吗？不开的话板子用 11ax 连，CSI 不出来')
        print('     3) 按一下板子的 RESET，看串口助手 921600 有没有启动日志')
        print('     4) 启动日志里找 phymode：要 11bgn，不能是 11ax')
        return 2

    rate = n / args.seconds
    print('  OK  %.0f 秒收到 %d 帧，约 %.0f Hz' % (args.seconds, n, rate))
    if n_field:
        print('      单行字段数 %d（正常 15 段 / len=228）' % n_field)

    # ---------- 3 模型 ----------
    print('\n[3/3] 模型加载')
    if not os.path.exists(args.model):
        print('  FAIL  模型不存在：%s' % args.model)
        return 2
    os.makedirs(ASCII_DIR, exist_ok=True)
    tmp = os.path.join(ASCII_DIR, 'preflight.model')
    shutil.copyfile(args.model, tmp)
    from libsvm.svmutil import svm_load_model
    m = svm_load_model(tmp)
    if not m:
        print('  FAIL  libsvm 读不了模型（中文路径已规避，仍失败说明文件坏了）')
        return 2
    print('  OK  模型已加载：%s' % os.path.basename(args.model))

    print('\n' + '=' * 60)
    print(' 三关全绿，可以开拍。')
    print(' 启动界面：python scripts\\run_realtime.py -p %s' % port)
    print('=' * 60)
    return 0


if __name__ == '__main__':
    sys.exit(main())
