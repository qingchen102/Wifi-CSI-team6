# -*- coding: utf-8 -*-
"""演示程序：大字显示 有人/无人 + 运动强度，带时间戳日志，可用于录视频和 12 小时静置测试。

与 rt_infer.py 的区别
  1) 能加载 sklearn 的 .pkl 模型（本房间 HGB、MLP），也能加载 libsvm 的 .model；
  2) 图形界面（tkinter，Python 自带）：大字结论、有人票比例曲线、运动强度、人数（可选）；
  3) 每个判决窗口写一行 CSV（带时间戳），配合 idle_report.py 统计静置误触发；
  4) 手捂/遮挡修复：RSSI 相对近期中位数突变超过阈值时，冻结输出一段时间、屏显"信号受扰"，
     受扰期间的窗口不进入表决队列；
  5) 不依赖任何写死的 D:\\ 路径：课件预处理目录可用 --course-dir 或环境变量 CSI_RT_DIR 指定。

特征与 rt_infer.py / train_local_presence_hgb.py 完全一致（FastDataPreprocess 59 维）；
运动强度/人数模型用 train_collect_models.py 的 31 维特征（本文件内 build_feats31 与之逐行一致）。

用法（在仓库根目录执行）:
  # 实时：本房间模型 + 运动强度，图形界面
  python src/demo_live.py -p COM16

  # 只跑命令行（12 小时静置测试用），日志自动写到 logs/
  python src/demo_live.py -p COM16 --no-gui

  # 回放日志（支持 .txt / .txt.gz），按真实速度播放，用来彩排或录屏
  python src/demo_live.py --from-file data/samples/action_走.txt.gz

  # 回放并尽快跑完，只看统计
  python src/demo_live.py --from-file x.txt --no-gui --speed 0

  # 换模型：大华 SVM / MLP
  python src/demo_live.py -p COM16 -m models/CSI_presence_final.model
  python src/demo_live.py -p COM16 -m models/CSI_presence_mlp_dahua.pkl
"""
import argparse
import collections
import contextlib
import csv
import gzip
import io
import os
import pickle
import queue
import shutil
import statistics
import sys
import tempfile
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FS = 50.0

# 课件 SVM模型运行脚本 目录的候选位置（找到含 csi_data_preprocess_class_RTrun.py 的第一个）
COURSE_CANDIDATES = [
    os.path.join(REPO, 'course'),
    os.path.join(os.path.dirname(REPO), 'wifi感知实践操作说明', 'wifi感知实践操作',
                 '4. 实战效果验证', 'SVM模型运行脚本'),
    os.path.join(os.path.dirname(REPO), 'wifi感知实践操作', '4. 实战效果验证', 'SVM模型运行脚本'),
    r'D:\Wifi CSI\wifi感知实践操作\4. 实战效果验证\SVM模型运行脚本',
]
COURSE_FILE = 'csi_data_preprocess_class_RTrun.py'


def setup_course_path(course_dir=None):
    cands = []
    if course_dir:
        cands.append(course_dir)
    if os.environ.get('CSI_RT_DIR'):
        cands.append(os.environ['CSI_RT_DIR'])
    cands += [HERE] + COURSE_CANDIDATES
    for d in cands:
        if d and os.path.isfile(os.path.join(d, COURSE_FILE)):
            if d not in sys.path:
                sys.path.insert(0, d)
            return d
    print('找不到课件预处理文件 %s。请用 --course-dir 指定"SVM模型运行脚本"目录，' % COURSE_FILE)
    print('或设置环境变量 CSI_RT_DIR。已尝试：')
    for d in cands:
        print('  ', d)
    sys.exit(2)


# ---------------------------------------------------------------- 解析
def parse_rssi(line):
    try:
        return int(line.split(',', 4)[3])
    except (ValueError, IndexError):
        return None


def open_text(path):
    if path.lower().endswith('.gz'):
        return io.TextIOWrapper(gzip.open(path, 'rb'), encoding='utf-8', errors='ignore')
    return open(path, 'r', encoding='utf-8', errors='ignore')


# ---------------------------------------------------------------- 31 维特征
def build_feats31(W):
    """与 train_collect_models.build_feats 逐行一致（窗口 (T,S) → 31 维）。改动时两边同步。"""
    W = np.asarray(W, dtype=float)
    if W.shape[0] < 60:
        return None
    W = W - W.mean(axis=0, keepdims=True)
    T, S = W.shape
    s = W.mean(axis=1)
    sd = s.std() + 1e-9
    f = []
    f += [float(sd), float(np.percentile(s, 95) - np.percentile(s, 5)),
          float(np.abs(s).max() / (np.abs(s).mean() + 1e-9)),
          float(np.mean(np.abs(np.diff(s))) / sd),
          float(np.mean(np.abs(np.diff(np.signbit(s).astype(np.int8)))))]
    spec = np.abs(np.fft.rfft(s * np.hanning(T))) ** 2
    freqs = np.fft.rfftfreq(T, 1.0 / FS)
    tot = spec.sum() + 1e-12
    for lo, hi in [(0, 0.3), (0.3, 0.8), (0.8, 2.0), (2.0, 5.0), (5.0, 10.0)]:
        m = (freqs >= lo) & (freqs < hi)
        f.append(float(spec[m].sum() / tot))
    p = spec / tot
    p = p[p > 1e-12]
    f += [float(-(p * np.log(p)).sum() / np.log(len(spec))),
          float((freqs * spec).sum() / tot)]
    seg = T // 4
    segE = [float(W[i * seg:(i + 1) * seg].std()) for i in range(4)]
    totE = sum(segE) + 1e-9
    f += [e / totE for e in segE]
    f += [float(np.argmax(segE)) / 3.0, float(np.std(segE) / (np.mean(segE) + 1e-9))]
    for lag in (5, 10, 20, 40):
        if T > lag + 10:
            c = np.corrcoef(s[:-lag], s[lag:])[0, 1]
            f.append(float(np.nan_to_num(c)))
        else:
            f.append(0.0)
    C = np.nan_to_num(np.corrcoef(W.T))
    iu = np.triu_indices(S, 1)
    cc = C[iu]
    f += [float(cc.mean()), float(cc.std()), float(np.percentile(cc, 10)),
          float(np.percentile(cc, 90))]
    cov = np.cov(W.T)
    ev = np.clip(np.linalg.eigvalsh(cov), 0, None)[::-1]
    evn = ev / (ev.sum() + 1e-12)
    f += [float(evn[0]), float(evn[1]), float(evn[2])]
    sd_s = W.std(axis=0) + 1e-9
    f += [float(sd_s.mean() / sd), float(sd_s.max() / sd_s.min())]
    return np.asarray(f, dtype=float)


# ---------------------------------------------------------------- 模型
def _load_pickle(path):
    try:
        with open(path, 'rb') as f:
            d = pickle.load(f)
    except ModuleNotFoundError as e:
        # 模型由 scikit-learn 1.8 保存；更新的版本里内部模块 _loss 换了位置
        if "'_loss'" not in str(e):
            raise
        import importlib
        sys.modules['_loss'] = importlib.import_module('sklearn._loss._loss')
        print('提示：scikit-learn 版本与训练时不同，已做兼容加载；建议装 scikit-learn==1.8.0')
        with open(path, 'rb') as f:
            d = pickle.load(f)
    if not isinstance(d, dict):
        d = {'model': d}
    return d


class PresenceModel:
    """统一接口：score(feats59) -> (分数, 是否有人)。"""

    def __init__(self, path, thr=None):
        self.path = path
        self.name = os.path.basename(path)
        if path.lower().endswith('.pkl'):
            d = _load_pickle(path)
            self.kind = 'sklearn'
            self.clf = d['model']
            self.scaler = d.get('scaler')
            classes = list(getattr(self.clf, 'classes_', [0, 1]))
            self.pos = classes.index(1) if 1 in classes else len(classes) - 1
            self.thr = 0.5 if thr is None else thr
            self.score_name = '有人概率'
        else:
            from libsvm.svmutil import svm_load_model, svm_predict
            self._predict = svm_predict
            self.kind = 'libsvm'
            self.m = svm_load_model(_ascii_copy(path))
            if getattr(self.m, 'l', None) is None:
                raise RuntimeError('libsvm 模型加载失败: %s' % path)
            self.thr = 0.0 if thr is None else thr
            self.score_name = '决策值'

    def score(self, feats):
        if self.kind == 'sklearn':
            x = np.asarray(feats, dtype=float).reshape(1, -1)
            if self.scaler is not None:
                x = self.scaler.transform(x)
            s = float(self.clf.predict_proba(x)[0, self.pos])
        else:
            x = {i + 1: float(v) for i, v in enumerate(feats)}
            _, _, vals = self._predict([1], [x], self.m, '-q')
            s = float(vals[0][0])
        return s, s > self.thr


class LabelModel:
    """运动强度 / 人数：31 维特征 → 标签，可剔除某些类（如强度里的"无"）。"""

    def __init__(self, path, drop=()):
        d = _load_pickle(path)
        self.clf = d['model']
        self.labels = [str(x) for x in getattr(self.clf, 'classes_', d.get('labels'))]
        self.keep = [i for i, lb in enumerate(self.labels) if lb not in drop]

    def predict(self, f31):
        p = self.clf.predict_proba(np.asarray(f31).reshape(1, -1))[0]
        i = max(self.keep, key=lambda k: p[k])
        return self.labels[i]


def _ascii_copy(path):
    """libsvm 的 C 实现打不开含中文的路径：非 ASCII 路径先复制到纯英文临时目录。"""
    try:
        path.encode('ascii')
        return path
    except UnicodeEncodeError:
        pass
    for d in (tempfile.gettempdir(), r'C:\wifi_csi_tmp', '/tmp'):
        try:
            d.encode('ascii')
            os.makedirs(d, exist_ok=True)
            dst = os.path.join(d, 'demo_live_model.model')
            shutil.copyfile(path, dst)
            return dst
        except (UnicodeEncodeError, OSError):
            continue
    raise RuntimeError('找不到纯英文临时目录来存放模型')


# ---------------------------------------------------------------- 检测器
class LiveDetector:
    def __init__(self, presence, intensity=None, count=None, vote=75, label_vote=21,
                 rssi_jump=8.0, hold_sec=3.5):
        from build_dataset_rt import parse_line, SUBC, WIN
        from fast_preprocess import FastDataPreprocess
        self.parse_line = parse_line
        self.WIN = WIN
        self.dp = FastDataPreprocess(len(SUBC), WIN, WIN)
        self.presence = presence
        self.intensity = intensity
        self.count = count
        self.votes = collections.deque(maxlen=max(1, vote))
        self.int_votes = collections.deque(maxlen=max(1, label_vote))
        self.cnt_votes = collections.deque(maxlen=max(1, label_vote))
        self.raw_buf = collections.deque(maxlen=WIN)
        self.rssi_hist = collections.deque(maxlen=25)
        self.rssi_jump = rssi_jump
        self.hold_frames = int(hold_sec * FS)
        self.hold_until = -1
        self.n_frame = 0
        self.n_win = 0
        self.n_hold_events = 0
        self.state = None          # 1 有人 / -1 无人 / None 未就绪
        self._null = open(os.devnull, 'w')

    def feed(self, line):
        """喂一行串口文本；产出一个判决窗口时返回 dict，否则 None。"""
        if not line.startswith('CSI_DATA'):
            return None
        mod = self.parse_line(line)
        if mod is None:
            return None
        self.n_frame += 1
        rssi = parse_rssi(line)

        # RSSI 突变检测（手捂/遮挡/松开）
        if rssi is not None and self.rssi_jump > 0:
            if len(self.rssi_hist) >= 10:
                med = statistics.median(self.rssi_hist)
                if abs(rssi - med) > self.rssi_jump:
                    if self.n_frame > self.hold_until:
                        self.n_hold_events += 1
                    self.hold_until = self.n_frame + self.hold_frames
            self.rssi_hist.append(rssi)
        held = self.n_frame <= self.hold_until

        self.raw_buf.append(mod)
        with contextlib.redirect_stdout(self._null):     # 课件跳变检测会刷屏
            feats = self.dp.data_preprocess(mod)
        if not feats:
            return None
        self.n_win += 1
        score, is_on = self.presence.score(feats)

        if not held:
            self.votes.append(1 if is_on else -1)
        if self.votes:
            ratio = sum(1 for v in self.votes if v > 0) / float(len(self.votes))
            if not held:
                self.state = 1 if ratio > 0.5 else -1
        else:
            ratio = 0.0

        inten = cnt = ''
        if (self.intensity or self.count) and len(self.raw_buf) == self.WIN and not held:
            f31 = build_feats31(np.asarray(self.raw_buf))
            if f31 is not None:
                if self.intensity:
                    self.int_votes.append(self.intensity.predict(f31))
                if self.count:
                    self.cnt_votes.append(self.count.predict(f31))
        if self.state == 1:
            if self.int_votes:
                inten = collections.Counter(self.int_votes).most_common(1)[0][0]
            if self.cnt_votes:
                cnt = collections.Counter(self.cnt_votes).most_common(1)[0][0]

        return dict(frame=self.n_frame, window=self.n_win, rssi=rssi, score=score,
                    raw=1 if is_on else -1, state=self.state, ratio=ratio, held=held,
                    intensity=inten, count=cnt)


# ---------------------------------------------------------------- 数据源
def iter_serial(port, baud, stop):
    import serial
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = port, baud, 1
    ser.dtr = False
    ser.rts = False
    ser.open()
    print('已打开 %s @ %d，等待 CSI 数据…（约 4 秒后出第一个判决）' % (port, baud), flush=True)
    try:
        while not stop.is_set():
            line = ser.readline().decode('utf-8', 'ignore')
            if line:
                yield line
    finally:
        ser.close()


def iter_file(path, speed, stop):
    dt = (1.0 / FS / speed) if speed and speed > 0 else 0.0
    t_next = time.time()
    with open_text(path) as f:
        for line in f:
            if stop.is_set():
                return
            if dt and line.startswith('CSI_DATA'):
                t_next += dt
                lag = t_next - time.time()
                if lag > 0:
                    time.sleep(lag)
            yield line


# ---------------------------------------------------------------- 运行
CSV_FIELDS = ['time', 'elapsed_s', 'frame', 'window', 'rssi', 'score', 'raw', 'state',
              'vote_ratio', 'held', 'intensity', 'count']


def worker(args, det, out_q, stop):
    src = (iter_file(args.from_file, args.speed, stop) if args.from_file
           else iter_serial(args.port, args.baud, stop))
    fcsv = w = None
    if args.log:
        os.makedirs(os.path.dirname(os.path.abspath(args.log)), exist_ok=True)
        fcsv = open(args.log, 'w', encoding='utf-8-sig', newline='')
        w = csv.writer(fcsv)
        w.writerow(CSV_FIELDS)
        print('日志: %s' % os.path.abspath(args.log), flush=True)
    t0 = time.time()
    last_state = None
    flips = 0
    try:
        for line in src:
            r = det.feed(line)
            if r is None:
                continue
            # 回放时按帧号换算录制时间（50 Hz），实时按墙钟
            el = r['frame'] / FS if args.from_file else time.time() - t0
            r['time'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t0 + el))
            r['elapsed_s'] = round(el, 2)
            if w:
                w.writerow([r['time'], r['elapsed_s'], r['frame'], r['window'], r['rssi'],
                            '%.4f' % r['score'], r['raw'], r['state'], '%.3f' % r['ratio'],
                            int(r['held']), r['intensity'], r['count']])
                if r['window'] % 50 == 0:
                    fcsv.flush()
            if r['state'] != last_state and r['state'] is not None:
                if last_state is not None:
                    flips += 1
                print('%s  帧%7d  → %s' % (r['time'], r['frame'],
                                           '有人' if r['state'] > 0 else '无人'), flush=True)
                last_state = r['state']
            elif not args.quiet and r['window'] % args.print_every == 0:
                print('%s  窗口%6d  %s=%+.3f  单窗=%s  表决=%s（有人票 %3.0f%%）%s%s'
                      % (r['time'], r['window'], det.presence.score_name, r['score'],
                         '有人' if r['raw'] > 0 else '无人',
                         '有人' if r['state'] == 1 else '无人', 100 * r['ratio'],
                         '  [信号受扰-保持]' if r['held'] else '',
                         ('  强度=' + r['intensity']) if r['intensity'] else ''), flush=True)
            if out_q is not None:
                out_q.put(r)
    except KeyboardInterrupt:
        pass
    except Exception as e:  # 串口拔出等
        print('数据源异常: %r' % (e,), flush=True)
        if out_q is not None:
            out_q.put({'error': repr(e)})
    finally:
        if fcsv:
            fcsv.close()
        el = time.time() - t0
        print('\n结束：帧 %d，判决窗口 %d，用时 %.1f s（%.0f 帧/s），状态切换 %d 次，信号受扰 %d 次'
              % (det.n_frame, det.n_win, el, det.n_frame / el if el else 0, flips,
                 det.n_hold_events), flush=True)
        if out_q is not None:
            out_q.put({'done': True})


def run_gui(args, det, title):
    import tkinter as tk

    out_q = queue.Queue()
    stop = threading.Event()
    th = threading.Thread(target=worker, args=(args, det, out_q, stop), daemon=True)

    root = tk.Tk()
    root.title(title)
    root.configure(bg='#111111')
    root.geometry('980x640')
    big = tk.Label(root, text='准备中…', font=('Microsoft YaHei', 120, 'bold'),
                   fg='#888888', bg='#111111')
    big.pack(pady=(24, 0))
    sub = tk.Label(root, text='等待 CSI 数据（约 4 秒）', font=('Microsoft YaHei', 26),
                   fg='#cccccc', bg='#111111')
    sub.pack()
    info = tk.Label(root, text='', font=('Consolas', 14), fg='#888888', bg='#111111')
    info.pack(pady=(6, 6))
    W, H = 920, 200
    cv = tk.Canvas(root, width=W, height=H, bg='#1b1b1b', highlightthickness=0)
    cv.pack()
    foot = tk.Label(root, text='模型 %s   表决 %d 窗' % (det.presence.name, args.vote),
                    font=('Microsoft YaHei', 12), fg='#666666', bg='#111111')
    foot.pack(pady=(6, 0))

    hist = collections.deque(maxlen=600)     # 有人票比例历史
    st = {'last': None, 'since': time.time(), 'r': None, 'done': False}

    def draw():
        cv.delete('all')
        y50 = H - 0.5 * (H - 20) - 10
        cv.create_line(0, y50, W, y50, fill='#444444', dash=(4, 4))
        cv.create_text(6, y50 - 10, text='50%', anchor='w', fill='#666666', font=('Consolas', 10))
        if len(hist) > 1:
            n = hist.maxlen
            pts = []
            for i, (v, held) in enumerate(hist):
                x = W - (len(hist) - 1 - i) * W / float(n - 1)
                y = H - v * (H - 20) - 10
                pts += [x, y]
            cv.create_line(*pts, fill='#4fc3f7', width=2)
        cv.create_text(W - 6, 12, text='有人票比例', anchor='e', fill='#666666',
                       font=('Microsoft YaHei', 10))

    def poll():
        got = False
        while True:
            try:
                r = out_q.get_nowait()
            except queue.Empty:
                break
            if 'error' in r:
                sub.config(text='数据源异常：' + r['error'][:60])
                continue
            if 'done' in r:
                st['done'] = True
                continue
            hist.append((r['ratio'], r['held']))
            st['r'] = r
            got = True
        r = st['r']
        if got and r is not None:
            if r['state'] != st['last']:
                st['last'] = r['state']
                st['since'] = time.time()
            if r['held']:
                big.config(text='信号受扰', fg='#ffb300')
            elif r['state'] == 1:
                big.config(text='有  人', fg='#ff5252')
            elif r['state'] == -1:
                big.config(text='无  人', fg='#69f0ae')
            parts = ['有人票 %.0f%%' % (100 * r['ratio'])]
            if r['intensity']:
                parts.append('运动强度：' + r['intensity'])
            if r['count']:
                parts.append('人数：' + r['count'])
            if r['held']:
                parts.append('检测到 RSSI 突变，暂停判决')
            sub.config(text='    '.join(parts))
            info.config(text='%s=%+.3f   RSSI %s dBm   帧 %d   窗口 %d   当前状态已持续 %.0f s'
                        % (det.presence.score_name, r['score'], r['rssi'], r['frame'],
                           r['window'], time.time() - st['since']))
            draw()
        if st['done'] and not got:
            foot.config(text=foot.cget('text') + '    【数据结束】')
            st['done'] = False
        root.after(100, poll)

    def on_close():
        stop.set()
        root.after(200, root.destroy)

    root.protocol('WM_DELETE_WINDOW', on_close)
    root.bind('<Escape>', lambda e: on_close())
    root.bind('<F11>', lambda e: root.attributes('-fullscreen',
                                                 not root.attributes('-fullscreen')))
    th.start()
    root.after(100, poll)
    root.mainloop()
    stop.set()


def main():
    ap = argparse.ArgumentParser(description='WiFi CSI 人员存在感知 · 演示程序')
    ap.add_argument('-p', '--port', default='COM16', help='串口，默认 COM16')
    ap.add_argument('-b', '--baud', type=int, default=921600)
    ap.add_argument('--from-file', default=None, help='回放日志（.txt 或 .txt.gz）')
    ap.add_argument('--speed', type=float, default=None,
                    help='回放倍速：1=真实速度（图形界面默认），0=尽快（--no-gui 默认）')
    ap.add_argument('-m', '--model',
                    default=os.path.join(REPO, 'models', 'CSI_presence_local_hgb.pkl'),
                    help='存在检测模型：.pkl（sklearn）或 .model（libsvm）')
    ap.add_argument('--thr', type=float, default=None,
                    help='判"有人"的门限：pkl 默认 0.5（概率），libsvm 默认 0（决策值）')
    ap.add_argument('--vote', type=int, default=75, help='多数表决窗口数，1=关闭')
    ap.add_argument('--intensity', default=os.path.join(REPO, 'models', 'collect_intensity4.pkl'),
                    help='运动强度模型，传 none 关闭')
    ap.add_argument('--count', default='none',
                    help='人数模型（0人/1人/多人），默认关闭；例：models/collect_count3.pkl')
    ap.add_argument('--label-vote', type=int, default=21, help='强度/人数的表决窗口数')
    ap.add_argument('--rssi-jump', type=float, default=8.0,
                    help='RSSI 相对近期中位数突变超过该值（dB）则暂停判决，0=关闭')
    ap.add_argument('--hold', type=float, default=3.5, help='RSSI 突变后暂停判决的秒数')
    ap.add_argument('--log', default=None,
                    help='CSV 日志路径；实时模式默认写到 logs/demo_日期_时间.csv，传 none 关闭')
    ap.add_argument('--no-gui', action='store_true', help='只用命令行（长时间静置测试用）')
    ap.add_argument('--course-dir', default=None, help='课件"SVM模型运行脚本"目录')
    ap.add_argument('--print-every', type=int, default=25, help='命令行每隔多少个窗口打印一行')
    ap.add_argument('--quiet', action='store_true', help='命令行只打印状态切换')
    args = ap.parse_args()

    setup_course_path(args.course_dir)
    sys.path.insert(0, HERE)

    if args.speed is None:
        args.speed = 0.0 if args.no_gui else 1.0
    if args.log is None and not args.from_file:
        args.log = os.path.join(REPO, 'logs', time.strftime('demo_%Y%m%d_%H%M%S.csv'))
    if args.log and args.log.lower() == 'none':
        args.log = None

    presence = PresenceModel(args.model, args.thr)
    inten = None
    if args.intensity and args.intensity.lower() != 'none' and os.path.exists(args.intensity):
        inten = LabelModel(args.intensity, drop=('无',))
    cnt = None
    if args.count and args.count.lower() != 'none':
        cnt = LabelModel(args.count)
    print('存在模型: %s（%s，门限 %s）' % (presence.name, presence.kind, presence.thr))
    print('运动强度: %s    人数: %s' % (os.path.basename(args.intensity) if inten else '关闭',
                                      os.path.basename(args.count) if cnt else '关闭'))
    print('表决 %d 窗（课件预处理每 7 帧出一窗，约 %.1f 秒）  RSSI 突变 %s' %
          (args.vote, args.vote * 7 / FS,
           ('>%g dB 暂停 %.1f s' % (args.rssi_jump, args.hold)) if args.rssi_jump > 0 else '关闭'))

    det = LiveDetector(presence, inten, cnt, vote=args.vote, label_vote=args.label_vote,
                       rssi_jump=args.rssi_jump, hold_sec=args.hold)

    if args.no_gui:
        worker(args, det, None, threading.Event())
    else:
        try:
            import tkinter  # noqa: F401
        except ImportError:
            print('当前 Python 没有 tkinter，改用命令行模式')
            worker(args, det, None, threading.Event())
            return 0
        run_gui(args, det, 'WiFi CSI 人员存在感知 · 第 6 组')
    return 0


if __name__ == '__main__':
    sys.exit(main())
