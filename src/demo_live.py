# -*- coding: utf-8 -*-
"""演示程序：大字显示 有人/无人 + 运动强度，带时间戳日志，可用于录视频和 12 小时静置测试。

与 rt_infer.py 的区别
  1) 能加载 sklearn 的 .pkl 模型（本房间 HGB、MLP），也能加载 libsvm 的 .model；
  2) 图形界面（tkinter，Python 自带）：大字结论、有人票比例曲线、运动强度；
  3) 每个判决窗口写一行 CSV（带时间戳），配合 idle_report.py 统计静置误触发；
  4) 手捂/遮挡修复：RSSI 相对近期中位数突变超过阈值时，冻结输出一段时间、屏显"信号受扰"，
     受扰期间的窗口不进入表决队列；
  5) 不依赖任何写死的 D:\\ 路径：课件预处理目录可用 --course-dir 或环境变量 CSI_RT_DIR 指定。

特征与 rt_infer.py / train_local_presence_hgb.py 完全一致（FastDataPreprocess 59 维）；
运动强度模型用 train_collect_models.py 的 31 维特征（本文件内 build_feats31 与之逐行一致）。

用法（在仓库根目录执行）:
  # 实时：开机空场自适应基线（默认，前 10 秒离开 + 10 秒空场校准），图形界面
  python src/demo_live.py -p COM16

  # 只跑命令行（12 小时静置测试用），日志自动写到 logs/
  python src/demo_live.py -p COM16 --no-gui

  # 回放日志（支持 .txt / .txt.gz），按真实速度播放，用来彩排或录屏
  python src/demo_live.py --from-file data/samples/action_走.txt.gz

  # 回放并尽快跑完，只看统计
  python src/demo_live.py --from-file x.txt --no-gui --speed 0

  # 换用离线模型：本房间 HGB / 大华 SVM / MLP
  python src/demo_live.py -p COM16 -m models/CSI_presence_room.pkl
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


def _window_metrics(W, base_shape=None):
    """提取位置/增益无关的窗口特征 (150, 27) -> (shape_rms, amp_cv, shape_dist, mean_shape)。"""
    W = np.asarray(W, dtype=float)
    norms = np.linalg.norm(W, axis=1, keepdims=True) + 1e-9
    Wn = W / norms  # 逐帧 L2 归一化，消除 AGC / fft_gain 同向增益跳变
    Wc = Wn - Wn.mean(axis=0, keepdims=True)
    k = 5  # 5 帧 (0.1 s) 平滑：抑制热噪声，保留人体运动
    cs = np.cumsum(np.vstack([np.zeros((1, Wn.shape[1])), Wc]), axis=0)
    Ws = (cs[k:] - cs[:-k]) / k
    shape_rms = float(np.sqrt(np.sum(Ws.var(axis=0))))

    raw_s = W.mean(axis=1)
    cs_r = np.cumsum(np.concatenate([[0.0], raw_s]))
    raw_sm = (cs_r[k:] - cs_r[:-k]) / k
    amp_cv = float(raw_sm.std() / (raw_sm.mean() + 1e-9))

    ms = Wn.mean(axis=0)
    ms /= np.linalg.norm(ms) + 1e-9
    shape_dist = float(np.linalg.norm(ms - base_shape)) if base_shape is not None else 0.0
    return shape_rms, amp_cv, shape_dist, ms


class AdaptivePresenceModel:
    """开机/热键空场基线自适应检测：通过相对当前空场的多径形状波动与偏移判有人/无人。"""

    def __init__(self, thr=None, calib_sec=10.0, delay_sec=10.0, ema_alpha=0.002, hold_ratio=0.45):
        self.path = 'adaptive'
        self.name = '空场自适应基线'
        self.kind = 'adaptive'
        self.score_name = '异常分'
        self.thr = 3.5 if thr is None else thr
        self.hold_ratio = float(hold_ratio)
        self.thr_hold = self.thr * self.hold_ratio
        self.calib_sec = max(2.0, float(calib_sec))
        self.ema_alpha = float(ema_alpha)
        self.reset(delay_sec=delay_sec)

    def reset(self, delay_sec=None):
        """重置校准状态；delay_sec<=0 时直接进入空场采样。"""
        if delay_sec is not None:
            self.delay_sec = max(0.0, float(delay_sec))
        self.phase = 'delay' if self.delay_sec > 0 else 'calibrating'
        self._rms_buf = []
        self._cv_buf = []
        self._ms_buf = []
        self.base_shape = None
        self.m_rms = self.s_rms = 0.0
        self.m_cv = self.s_cv = 0.0
        self.m_dist = self.s_dist = 0.0

    def _finalize(self):
        rms_a = np.asarray(self._rms_buf, dtype=float)
        cv_a = np.asarray(self._cv_buf, dtype=float)
        ms_a = np.asarray(self._ms_buf, dtype=float)
        # 剔除波动最大的 20% 窗口，避免人员刚离开的尾巴污染基线
        n_keep = max(5, int(len(rms_a) * 0.8))
        idx = np.argsort(rms_a)[:n_keep]

        base = np.median(ms_a[idx], axis=0)
        self.base_shape = base / (np.linalg.norm(base) + 1e-9)
        dist_a = np.linalg.norm(ms_a[idx] - self.base_shape, axis=1)

        self.m_rms = float(np.median(rms_a[idx]))
        self.s_rms = float(np.clip(1.4826 * np.median(np.abs(rms_a[idx] - self.m_rms)),
                                   max(0.35 * self.m_rms, 0.008), 0.04))
        self.m_cv = float(np.median(cv_a[idx]))
        self.s_cv = float(np.clip(1.4826 * np.median(np.abs(cv_a[idx] - self.m_cv)),
                                  max(0.35 * self.m_cv, 0.010), 0.05))
        self.m_dist = float(np.median(dist_a))
        self.s_dist = float(np.clip(1.4826 * np.median(np.abs(dist_a - self.m_dist)),
                                    0.055, 0.12))
        self.phase = 'ready'
        print('空场校准完成（%d/%d 窗）：shape_rms=%.4f (±%.4f), amp_cv=%.4f (±%.4f), dist0=%.4f (±%.4f)'
              % (n_keep, len(rms_a), self.m_rms, self.s_rms, self.m_cv, self.s_cv,
                 self.m_dist, self.s_dist), flush=True)

    def feed_calib(self, W, frames_since_reset, held=False):
        """推进校准状态机；进入 ready 后返回 True。"""
        if self.phase == 'delay':
            delay_frames = int(round(self.delay_sec * FS))
            if frames_since_reset < delay_frames:
                return {
                    'phase': 'delay',
                    'remain_s': max(0.0, (delay_frames - frames_since_reset) / FS),
                    'progress': 0.0,
                }
            self.phase = 'calibrating'

        if self.phase == 'calibrating':
            n_target = max(15, int(round(self.calib_sec * FS / 7.0)))
            if W is None:
                return {
                    'phase': 'calibrating',
                    'remain_s': max(0.0, (n_target - len(self._rms_buf)) * 7.0 / FS),
                    'progress': len(self._rms_buf) / float(n_target),
                }
            if not held:
                r, c, _, ms = _window_metrics(W)
                self._rms_buf.append(r)
                self._cv_buf.append(c)
                self._ms_buf.append(ms)
            if len(self._rms_buf) < n_target:
                return {
                    'phase': 'calibrating',
                    'remain_s': max(0.0, (n_target - len(self._rms_buf)) * 7.0 / FS),
                    'progress': len(self._rms_buf) / float(n_target),
                }
            self._finalize()
        return {'phase': 'ready'}

    def score_window(self, W, held=False, current_state=None):
        r, c, d, ms = _window_metrics(W, self.base_shape)
        z_rms = (r - self.m_rms) / self.s_rms
        z_cv = (c - self.m_cv) / self.s_cv
        z_dst = (d - self.m_dist) / self.s_dist
        score = max(z_rms, 0.85 * z_cv, 0.70 * z_dst)
        # 迟滞双门限：已判"有人"时用保持门限（防静坐掉回无人）；"无人"时用触发门限（防空房误报）
        eff_thr = self.thr_hold if current_state == 1 else self.thr
        is_on = score > eff_thr
        # 仅在确认"无人"且极安静时极慢速跟踪温漂；"有人"期间（含静坐）冻结基线防吸收
        if not held and self.ema_alpha > 0 and current_state == -1 and score < self.thr * 0.30:
            upd = (1.0 - self.ema_alpha) * self.base_shape + self.ema_alpha * ms
            self.base_shape = upd / (np.linalg.norm(upd) + 1e-9)
        return float(score), bool(is_on), {'z_rms': z_rms, 'z_cv': z_cv, 'z_dst': z_dst}


class LabelModel:
    """运动强度：31 维特征 → 标签，可剔除某些类（如强度里的"无"）。"""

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
        self.parse_line = parse_line
        self.WIN = WIN
        self.presence = presence
        self.dp = None if presence.kind == 'adaptive' else self._make_dp(len(SUBC), WIN)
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
        self._calib_start_frame = 0
        self._step_cnt = 6
        self._null = open(os.devnull, 'w')

    @staticmethod
    def _make_dp(n_subc, win):
        from fast_preprocess import FastDataPreprocess
        return FastDataPreprocess(n_subc, win, win)

    def request_recalibrate(self, delay_sec=10.0):
        """仅 adaptive 模式有效：重置空场基线与投票状态。"""
        if self.presence.kind != 'adaptive':
            return False
        self._calib_start_frame = self.n_frame
        self.presence.reset(delay_sec=delay_sec)
        self.votes.clear()
        self.int_votes.clear()
        self.cnt_votes.clear()
        self.state = None
        self._step_cnt = 6
        return True

    def feed(self, line):
        """喂一行串口文本；产出一个判决窗口或校准状态时返回 dict，否则 None。"""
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
        detail = None
        if self.presence.kind == 'adaptive':
            self._step_cnt += 1
            if self._step_cnt < 7:
                return None
            self._step_cnt = 0
            if self.presence.phase == 'delay':
                st = self.presence.feed_calib(None, self.n_frame - self._calib_start_frame, held=held)
                if st['phase'] == 'delay':
                    return dict(phase=st['phase'], remain_s=st['remain_s'],
                                progress=st['progress'], frame=self.n_frame,
                                rssi=rssi, held=held, state=None)
            if len(self.raw_buf) < self.WIN:
                return None
            W = np.asarray(self.raw_buf, dtype=float)
            if self.presence.phase != 'ready':
                st = self.presence.feed_calib(W, self.n_frame - self._calib_start_frame, held=held)
                if st['phase'] != 'ready':
                    return dict(phase=st['phase'], remain_s=st['remain_s'],
                                progress=st['progress'], frame=self.n_frame,
                                rssi=rssi, held=held, state=None)
            self.n_win += 1
            score, is_on, detail = self.presence.score_window(W, held=held, current_state=self.state)
        else:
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

        return dict(phase='ready', frame=self.n_frame, window=self.n_win, rssi=rssi,
                    score=score, raw=1 if is_on else -1, state=self.state, ratio=ratio,
                    held=held, intensity=inten, count=cnt, detail=detail)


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


def worker(args, det, out_q, stop, recalib_ev=None):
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
    cal_tick = 0
    try:
        for line in src:
            if recalib_ev is not None and recalib_ev.is_set():
                recalib_ev.clear()
                recalib_delay = args.calib_delay if args.calib_delay > 0 else 10.0
                if det.request_recalibrate(delay_sec=recalib_delay):
                    last_state = None
                    cal_tick = 0
                    print('收到重新校准请求：%.0f 秒后开始空场校准…' % recalib_delay, flush=True)
            r = det.feed(line)
            if r is None:
                continue
            if r.get('phase') in ('delay', 'calibrating'):
                cal_tick += 1
                if not args.quiet and cal_tick % 7 == 1:
                    if r['phase'] == 'delay':
                        print('准备校准：请离开设备保持空场（%.1f s 后开始）' % r['remain_s'], flush=True)
                    else:
                        print('空场校准中：%3.0f%%（剩余 %.1f s）'
                              % (100.0 * r['progress'], r['remain_s']), flush=True)
                if out_q is not None:
                    out_q.put(r)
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
                d = r.get('detail')
                d_str = (' (动%.1f 振%.1f 移%.1f)' % (d['z_rms'], d['z_cv'], d['z_dst'])) if d else ''
                print('%s  窗口%6d  %s=%+.3f%s  单窗=%s  表决=%s（有人票 %3.0f%%）%s%s%s'
                      % (r['time'], r['window'], det.presence.score_name, r['score'], d_str,
                         '有人' if r['raw'] > 0 else '无人',
                         '有人' if r['state'] == 1 else '无人', 100 * r['ratio'],
                         '  [信号受扰-保持]' if r['held'] else '',
                         ('  强度=' + r['intensity']) if r['intensity'] else '',
                         ('  人数=' + r['count']) if r.get('count') else ''), flush=True)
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
    recalib_ev = threading.Event()
    th = threading.Thread(target=worker, args=(args, det, out_q, stop, recalib_ev), daemon=True)

    root = tk.Tk()
    root.title(title)
    root.configure(bg='#111111')
    root.geometry('980x660')
    big = tk.Label(root, text='准备中…', font=('Microsoft YaHei', 120, 'bold'),
                   fg='#888888', bg='#111111')
    big.pack(pady=(24, 0))
    sub = tk.Label(root, text='等待 CSI 数据（约 3–4 秒）', font=('Microsoft YaHei', 26),
                   fg='#cccccc', bg='#111111')
    sub.pack()
    info = tk.Label(root, text='', font=('Consolas', 14), fg='#888888', bg='#111111')
    info.pack(pady=(6, 6))
    W, H = 920, 200
    cv = tk.Canvas(root, width=W, height=H, bg='#1b1b1b', highlightthickness=0)
    cv.pack()
    foot_frame = tk.Frame(root, bg='#111111')
    foot_frame.pack(fill='x', padx=30, pady=(8, 4))
    foot_text = '模型 %s   表决 %d 窗' % (det.presence.name, args.vote)
    if det.presence.kind == 'adaptive':
        foot_text += '   [C] 重新校准空场'
    foot = tk.Label(foot_frame, text=foot_text, font=('Microsoft YaHei', 12),
                    fg='#777777', bg='#111111')
    foot.pack(side='left')

    hist = collections.deque(maxlen=600)     # 有人票比例历史
    st = {'last': None, 'since': time.time(), 'r': None, 'done': False}

    def on_recalib(event=None):
        if det.presence.kind != 'adaptive':
            return
        hist.clear()
        st['last'] = None
        st['r'] = None
        big.config(text='准备校准', fg='#ffb300')
        sub.config(text='即将重新校准空场，请离开设备…')
        info.config(text='')
        recalib_ev.set()

    if det.presence.kind == 'adaptive':
        btn = tk.Button(foot_frame, text='重新校准空场 (C)', command=on_recalib,
                        font=('Microsoft YaHei', 11, 'bold'),
                        fg='#111111', bg='#4fc3f7', activebackground='#81d4fa',
                        relief='flat', padx=12, pady=3, cursor='hand2')
        btn.pack(side='right')
        root.bind('<c>', on_recalib)
        root.bind('<C>', on_recalib)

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

    def draw_calib(progress, phase):
        cv.delete('all')
        bw, bh = W - 120, 32
        x0, y0 = 60, (H - bh) // 2
        cv.create_rectangle(x0, y0, x0 + bw, y0 + bh, outline='#444444', fill='#222222', width=2)
        if phase == 'calibrating' and progress > 0:
            fw = max(2, int(bw * min(1.0, progress)))
            cv.create_rectangle(x0, y0, x0 + fw, y0 + bh, outline='', fill='#4fc3f7')
        txt = ('等待人员离开空场…' if phase == 'delay'
               else '正在采样空场基线 %.0f%%（请保持房间无人）' % (100.0 * progress))
        cv.create_text(W // 2, y0 - 24, text=txt, fill='#aaaaaa', font=('Microsoft YaHei', 13))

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
            if r.get('phase') == 'ready':
                hist.append((r['ratio'], r['held']))
            st['r'] = r
            got = True
        r = st['r']
        if got and r is not None:
            phase = r.get('phase', 'ready')
            if phase in ('delay', 'calibrating'):
                if phase == 'delay':
                    big.config(text='准备校准', fg='#ffb300')
                    sub.config(text='请保持空场 / 离开设备   %.1f s 后开始校准' % r['remain_s'])
                else:
                    big.config(text='空场校准中', fg='#4fc3f7')
                    sub.config(text='保持空场不动   %.0f%%（剩余 %.1f s）'
                               % (100.0 * r['progress'], r['remain_s']))
                info.config(text='RSSI %s dBm   帧 %d%s'
                            % (r['rssi'], r['frame'], '   [信号受扰暂停采样]' if r['held'] else ''))
                draw_calib(r['progress'], phase)
            else:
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
                if r.get('count'):
                    parts.append('人数：' + r['count'])
                if r['held']:
                    parts.append('检测到 RSSI 突变，暂停判决')
                sub.config(text='    '.join(parts))
                d = r.get('detail')
                if d:
                    s_txt = '%s=%+.2f（动%.1f 振%.1f 移%.1f / 触发%.1f 保持%.1f）' % (
                        det.presence.score_name, r['score'],
                        d['z_rms'], d['z_cv'], d['z_dst'],
                        det.presence.thr, det.presence.thr_hold)
                else:
                    s_txt = '%s=%+.3f' % (det.presence.score_name, r['score'])
                info.config(text='%s   RSSI %s dBm   帧 %d   窗口 %d   当前状态已持续 %.0f s'
                            % (s_txt, r['rssi'], r['frame'], r['window'], time.time() - st['since']))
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
    ap.add_argument('-m', '--model', default='adaptive',
                    help='存在检测模型：adaptive（开机空场基线自适应，默认）、.pkl 或 .model')
    ap.add_argument('--thr', type=float, default=None,
                    help='判"有人"的触发门限：adaptive 默认 3.5，pkl 默认 0.5，libsvm 默认 0')
    ap.add_argument('--hold-ratio', type=float, default=0.45,
                    help='adaptive 迟滞保持门限系数（保持门限 = 触发门限 × 该系数，默认 0.45）')
    ap.add_argument('--vote', type=int, default=None,
                    help='多数表决窗口数：adaptive 默认 35（约 4.9 s），离线模型默认 75，1=关闭')
    ap.add_argument('--calib-sec', type=float, default=10.0,
                    help='adaptive 模式空场校准秒数，默认 10')
    ap.add_argument('--calib-delay', type=float, default=None,
                    help='adaptive 模式开始校准前的等待秒数（实时默认 10 s，回放默认 0 s）')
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

    is_adaptive = args.model.lower() in ('adaptive', 'auto')
    if args.vote is None:
        args.vote = 35 if is_adaptive else 75
    if args.calib_delay is None:
        args.calib_delay = 0.0 if args.from_file else 10.0

    if is_adaptive:
        presence = AdaptivePresenceModel(thr=args.thr, calib_sec=args.calib_sec,
                                         delay_sec=args.calib_delay, hold_ratio=args.hold_ratio)
    else:
        presence = PresenceModel(args.model, args.thr)

    inten = None
    if args.intensity and args.intensity.lower() != 'none' and os.path.exists(args.intensity):
        inten = LabelModel(args.intensity, drop=('无',))
    cnt = None
    if args.count and args.count.lower() != 'none':
        cnt = LabelModel(args.count)
    if is_adaptive:
        print('存在模型: %s（%s，触发 %.2f / 保持 %.2f）'
              % (presence.name, presence.kind, presence.thr, presence.thr_hold))
        print('空场校准: 等待 %.1f s 后采集 %.1f s 空场基线（界面按 C 键或点按钮可重校）'
              % (args.calib_delay, args.calib_sec))
    else:
        print('存在模型: %s（%s，门限 %s）' % (presence.name, presence.kind, presence.thr))
    print('运动强度: %s    人数: %s' % (os.path.basename(args.intensity) if inten else '关闭',
                                      os.path.basename(args.count) if cnt else '关闭'))
    print('表决 %d 窗（每 7 帧出一窗，约 %.1f 秒）  RSSI 突变 %s' %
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
