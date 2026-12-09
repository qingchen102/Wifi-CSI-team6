# -*- coding: utf-8 -*-
"""按计划逐段采集，每段开始前会提示你该做什么，按回车即开录。

用法:
    python collect_plan.py --phase action     # 存在基线 + 动作（约 14 分钟）
    python collect_plan.py --phase bug        # 手捂松开复现（约 3 分钟）
    python collect_plan.py --phase nlos       # 隔墙/隔门（约 12 分钟）
    python collect_plan.py --phase count      # 人数标定（约 12 分钟）
    python collect_plan.py --phase noise      # 嘈杂环境干扰（约 8 分钟）
    python collect_plan.py --phase person2    # 第二个人（约 4 分钟）
    python collect_plan.py --phase action --list    # 只看计划不采

每段: 回车=开始   s=跳过这段   q=退出整个计划
"""
import argparse
import os
import sys
import time

import collect

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(WORK, 'data', 'collect')

S = '站在路由器与板子连线的中点，离板子约 2 米'

# (子目录, 秒数, 标题, 提示)
PLANS = {
    'action': [
        ('action\\无人', 60, '空房间（无人）①',
         '所有人退出房间并关门，不要碰板子和路由器。'),
        ('action\\无人', 60, '空房间（无人）②', '同上，再录 60 秒。'),
        ('action\\静止站', 60, '静止站立 ①',
         S + '，自然站立不动，正常呼吸，别玩手机。'),
        ('action\\静止站', 60, '静止站立 ②', '同上，再站 60 秒。'),
        ('action\\静止坐', 60, '静止坐姿 ①',
         '椅子放在中点，坐下后保持不动（模拟看电视/办公）。'),
        ('action\\静止坐', 60, '静止坐姿 ②', '同上，再坐 60 秒。'),
        ('action\\走', 60, '走动 ①',
         '在连线附近来回走：A 点走到 B 点约 2 米，折返，匀速，不要跑。'),
        ('action\\走', 60, '走动 ②', '同上，再走 60 秒。'),
        ('action\\挥手', 60, '挥手 ①',
         S + '，双臂大幅上下挥动，幅度尽量大，约每秒 1 次。'),
        ('action\\挥手', 60, '挥手 ②', '同上，再挥 60 秒。'),
        ('action\\蹲下', 60, '蹲下-起立 ①',
         S + '，原地蹲下再起立，约 2 秒一次，不要走动。'),
        ('action\\蹲下', 60, '蹲下-起立 ②', '同上，再做 60 秒。'),
        ('action\\坐下', 60, '坐下-起立 ①',
         '椅子放中点，坐下再起立，约 3 秒一次（与"静止坐"不同：要连续起坐）。'),
        ('action\\坐下', 60, '坐下-起立 ②', '同上，再做 60 秒。'),
    ],
    'bug': [
        ('bug\\捂板松开', 60, '手捂板子再松开 ①',
         '用手掌整个盖住板子天线区 3 秒 → 完全拿开 → 坐回原位静坐 10 秒，重复 3 次。'),
        ('bug\\捂板松开', 60, '手捂板子再松开 ②', '同上，再做 60 秒。'),
        ('bug\\捂板松开', 60, '手捂板子再松开 ③', '同上，再做 60 秒。'),
    ],
    'nlos': [
        ('nlos\\隔墙_无人', 90, '隔墙 · 无人 ①',
         '板子在里屋、路由器在外屋，中间隔一堵墙；人全部在外屋且远离门口。'),
        ('nlos\\隔墙_无人', 90, '隔墙 · 无人 ②', '同上，再录 90 秒。'),
        ('nlos\\隔墙_有人', 90, '隔墙 · 有人 ①',
         '摆位不变，人站在里屋（板子那侧）离板子约 1 米，静止或轻微走动。'),
        ('nlos\\隔墙_有人', 90, '隔墙 · 有人 ②', '同上，再录 90 秒。'),
        ('nlos\\隔门_无人', 90, '隔门 · 无人 ①',
         '木门或玻璃门：路由器在门外、板子在门内，门关上，人全部远离门外。'),
        ('nlos\\隔门_无人', 90, '隔门 · 无人 ②', '同上，再录 90 秒。'),
        ('nlos\\隔门_有人', 90, '隔门 · 有人 ①',
         '摆位不变，人站在门内（板子那侧）约 1 米处。'),
        ('nlos\\隔门_有人', 90, '隔门 · 有人 ②', '同上，再录 90 秒。'),
    ],
    'count': [
        ('count\\0人', 90, '0 人 ①', '所有人退出，关门。'),
        ('count\\0人', 90, '0 人 ②', '同上。'),
        ('count\\1人', 90, '1 人 ①', '1 人站在中点，其他人退到房间外。'),
        ('count\\1人', 90, '1 人 ②', '同上。'),
        ('count\\2人', 90, '2 人 ①', '2 人分站中点左右两侧，间距约 1 米。'),
        ('count\\2人', 90, '2 人 ②', '同上。'),
        ('count\\3人', 90, '3 人 ①', '3 人沿连线方向站成一排，间距约 0.8 米。'),
        ('count\\3人', 90, '3 人 ②', '同上。'),
    ],
    'noise': [
        ('noise\\绿植摆动', 120, '绿植摆动（无人）',
         '把一盆绿植放在连线附近，用风扇或手让枝叶持续摆动；人不进房间。'),
        ('noise\\风扇转动', 120, '风扇转动（无人）',
         '电风扇放在房间内对着墙或床吹，人退出房间。'),
        ('noise\\门口路过', 120, '门口有人路过（无人）',
         '人全部在房间外，让一个人在门外走廊来回走动（不进门）。'),
        ('noise\\有人加风扇', 120, '有人 + 风扇',
         '1 人站中点静止，风扇同时开着。'),
    ],
    # 拍摄房间补录：必须在拍视频的同一房间、同一块板、同一摆位采；电脑和 USB 线也保持拍摄时的位置
    'shoot': [
        ('shoot\\无人', 120, '空房间 ①', '所有人出门并关门，电脑留在原位（开着），不碰板子和路由器。'),
        ('shoot\\无人', 120, '空房间 ②', '同上。'),
        ('shoot\\无人', 120, '空房间 ③', '同上（隔 10 分钟以上再录，覆盖环境的缓慢变化）。'),
        ('shoot\\无人', 120, '空房间 ④', '同上；若拍摄时空调会开，这段就开着空调录。'),
        ('shoot\\走动_2m', 90, '走动（连线 2 米处）①', '在连线 2 米标记附近来回走，匀速。'),
        ('shoot\\走动_2m', 90, '走动（连线 2 米处）②', '同上。'),
        ('shoot\\活动_1m', 60, '原地活动 1 米', '站在 1 米标记处：挥手、原地踏步、转身，交替做。'),
        ('shoot\\活动_2m', 60, '原地活动 2 米', '站在 2 米标记处，同上。'),
        ('shoot\\活动_3m', 60, '原地活动 3 米', '站在 3 米标记处，同上。'),
        ('shoot\\坐下起立', 60, '坐下-起立', '椅子放 2 米处，约 3 秒坐下起立一次。'),
        ('shoot\\静坐', 90, '静坐 ①', '椅子放 2 米处，坐着不动、正常呼吸（用来判断静止能不能测到）。'),
        ('shoot\\静坐', 90, '静坐 ②', '同上。'),
        ('shoot\\进出过程', 120, '进出全过程（不参与训练，用来测反应时间）',
         '前 30 秒空房间 → 进门走动 40 秒 → 出门关门 → 空房间 50 秒。记下进门和出门的秒数。'),
    ],
    'person2': [
        ('person2\\静止站', 60, '第二个人 · 静止站立',
         '换另一个人站在中点，静立 60 秒（用于验证模型不是只认第一个人）。'),
        ('person2\\走', 60, '第二个人 · 走动', '同上的人，来回走动 60 秒。'),
        ('person2\\挥手', 60, '第二个人 · 挥手', '同上的人，大幅挥手 60 秒。'),
        ('person2\\蹲下', 60, '第二个人 · 蹲下起立', '同上的人，蹲下起立 60 秒。'),
    ],
}

TITLES = {
    'action': '存在基线 + 动作（无人 / 静止站 / 静止坐 / 走 / 挥手 / 蹲下 / 坐下）',
    'bug': '手捂板子松开复现',
    'nlos': '非视距（隔墙 / 隔门）',
    'count': '人数标定（0/1/2/3 人）',
    'noise': '嘈杂环境干扰（绿植 / 风扇 / 门口路过）',
    'person2': '第二个人（泛化验证）',
    'shoot': '拍摄房间补录（空房间 / 走动 / 1-2-3 米 / 静坐 / 进出过程）',
}

LEDGER = os.path.join(BASE, '台账.csv')
LEDGER_HEAD = '日期,组,段号,类别,时长(s),帧数,速率(Hz),房间,板子高度(m),AP距离(m),站位,参与人,备注'


def append_ledger(phase, idx, sub, sec, r, room, height, ap, person):
    """自动往台账写一行，省得手工记。"""
    import datetime
    if not os.path.exists(LEDGER):
        with open(LEDGER, 'w', encoding='utf-8-sig', newline='') as f:
            f.write(LEDGER_HEAD + '\n')
    row = [datetime.date.today().isoformat(), phase, str(idx),
           os.path.basename(sub), str(sec), str(r['frames']),
           '%.1f' % r['rate'], room, height, ap, '连线中点', person,
           os.path.basename(r['path'])]
    with open(LEDGER, 'a', encoding='utf-8', newline='') as f:
        f.write(','.join(row) + '\n')


def main():
    ap = argparse.ArgumentParser(description='按计划逐段采集 CSI')
    ap.add_argument('--phase', required=True, choices=sorted(PLANS))
    ap.add_argument('--port', default='COM5')
    ap.add_argument('--list', action='store_true', help='只打印计划')
    ap.add_argument('--room', default='未填', help='房间名，写进台账')
    ap.add_argument('--height', default='', help='板子高度（米），写进台账')
    ap.add_argument('--ap', default='', help='AP 与板子距离（米），写进台账')
    ap.add_argument('--person', default='', help='参与人，写进台账')
    ap.add_argument('--auto', action='store_true', help='自动连续：不需要按回车，倒计时后开录')
    ap.add_argument('--prep', type=int, default=5, help='自动模式每段前的倒计时秒数（默认 5）')
    args = ap.parse_args()

    steps = PLANS[args.phase]
    total = sum(s[1] for s in steps)
    print('=' * 68)
    print('  %s' % TITLES[args.phase])
    print('  共 %d 段，纯采集约 %.0f 分钟' % (len(steps), total / 60))
    print('  每段：回车=开始   s=跳过   q=退出')
    print('=' * 68)
    for i, (sub, sec, title, hint) in enumerate(steps, 1):
        print('%2d. %-26s %3ds   %s' % (i, title, sec, sub))
    print('=' * 68)
    if args.list:
        return 0

    done, skipped, failed = [], [], []
    for i, (sub, sec, title, hint) in enumerate(steps, 1):
        print()
        print('-' * 68)
        print('[%d/%d] %s   %d 秒' % (i, len(steps), title, sec))
        print('  做什么: %s' % hint)
        print('  存到:   data\\collect\\%s' % sub)
        if args.auto:
            try:
                for t in range(args.prep, 0, -1):
                    sys.stdout.write('\r  %d 秒后自动开始…（Ctrl+C 中止）' % t)
                    sys.stdout.flush()
                    time.sleep(1)
                sys.stdout.write('\r  开录！                              \n')
            except KeyboardInterrupt:
                print('\n  已中止。')
                break
            ans = ''
        else:
            ans = input('  准备好后按回车开始（s 跳过 / q 退出）: ').strip().lower()
        if ans == 'q':
            print('已退出。')
            break
        if ans == 's':
            skipped.append(title)
            print('  已跳过。')
            continue

        r = collect.record(os.path.join(BASE, sub), sec, args.port)
        if 'error' in r:
            print('  失败: %s' % r['error'])
            failed.append((title, r['error']))
            again = '' if args.auto else input('  重试这一段？(回车=重试 / 其他=继续下一段): ').strip().lower()
            if again == '':
                r = collect.record(os.path.join(BASE, sub), sec, args.port)
                if 'error' in r:
                    print('  仍然失败: %s' % r['error'])
                    failed.append((title, r['error']))
                    continue
            else:
                continue
        done.append((title, r['frames'], r['rate'], r['path']))
        append_ledger(args.phase, i, sub, sec, r, args.room, args.height,
                      args.ap, args.person)
        print('  完成: %d 帧, %.1f Hz' % (r['frames'], r['rate']))

    print()
    print('=' * 68)
    print('  汇总')
    print('=' * 68)
    print('  成功 %d 段 / 跳过 %d 段 / 失败 %d 段' % (len(done), len(skipped), len(failed)))
    for t, n, rt, p in done:
        print('   ✓ %-26s %6d 帧  %5.1f Hz' % (t, n, rt))
    for t in skipped:
        print('   - %-26s 跳过' % t)
    for t, e in failed:
        print('   ✗ %-26s %s' % (t, e))
    if done:
        scenes = ','.join(sorted({os.path.basename(os.path.dirname(p)) for _, _, _, p in done}))
        print()
        print('  下一步：')
        print('    python build_all.py --src "%s" --scenes "%s" --out "data\\feat_%s"'
              % (os.path.join(BASE, args.phase), scenes, args.phase))
    return 0


if __name__ == '__main__':
    sys.exit(main())
