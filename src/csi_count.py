# -*- coding: utf-8 -*-
"""人数粗估的共享库：窗口特征 + 决策树评估器。

设计取舍
--------
1. 只用 numpy，运行时不依赖 sklearn —— 标定时可以用 sklearn 拟合浅树，
   但导出成 JSON 规则后，实时端（以及课件 GUI）只做 if/else 比较。
2. 特征全部是"形状量"或"相对量"，尽量少受房间/距离影响：
   - rel_energy   = 窗口能量 / 空房间基线能量（标定时记录），跨房间可比
   - corr_mean    = 27 个子载波两两相关系数的均值（人多 → 多径去相关 → 降低）
   - pca_ratio    = 协方差第一特征值占比（人多 → 能量分散 → 降低）
   - diff_std     = 一阶差分标准差（快速抖动，走动比静坐大）
   - peak_factor  = 峰值因子（突发动作）
   - spec_entropy = 频谱熵（多源运动 → 谱更杂乱 → 升高）
   - zcr          = 去均值信号的过零率（抖动快慢）
   - drift        = 窗口内均值漂移 / 标准差（慢速走动）
3. 呼吸频段（0.15–0.5 Hz）在 3 秒窗口下频率分辨率只有 0.33 Hz，不可靠，
   故不采用；人数差异主要靠能量与空间去相关表达。
"""
import numpy as np

FEATURES = [
    'rel_energy', 'corr_mean', 'pca_ratio', 'diff_std',
    'peak_factor', 'spec_entropy', 'zcr', 'drift',
]
FEATURE_CN = {
    'rel_energy': '相对能量',
    'corr_mean': '子载波相关性',
    'pca_ratio': '主成分占比',
    'diff_std': '差分抖动',
    'peak_factor': '峰值因子',
    'spec_entropy': '频谱熵',
    'zcr': '过零率',
    'drift': '均值漂移',
}


def window_features(win, empty_ref=1.0):
    """win: (T, S) 已去噪的幅度窗口，T=150, S=27。返回 dict。"""
    W = np.asarray(win, dtype=np.float64)
    if W.ndim != 2 or W.shape[0] < 8:
        return None
    W = W - W.mean(axis=0, keepdims=True)      # 去各子载波直流
    std_s = W.std(axis=0)
    energy = float(std_s.mean())
    eps = 1e-9

    # 子载波间相关性（27x27，取上三角）
    with np.errstate(invalid='ignore', divide='ignore'):
        C = np.corrcoef(W.T)
    if not np.isfinite(C).all():
        C = np.nan_to_num(C, nan=0.0, posinf=0.0, neginf=0.0)
    iu = np.triu_indices(C.shape[0], 1)
    corr_mean = float(C[iu].mean())

    # PCA 第一主成分能量占比
    cov = np.cov(W.T)
    try:
        ev = np.linalg.eigvalsh(cov)
        ev = np.clip(ev, 0, None)
        pca_ratio = float(ev[-1] / (ev.sum() + eps))
    except np.linalg.LinAlgError:
        pca_ratio = 1.0

    diff_std = float(np.diff(W, axis=0).std())

    absW = np.abs(W)
    peak_factor = float(absW.max() / (energy + eps))
    p95 = float(np.percentile(absW, 95) - np.percentile(absW, 5))

    # 对子载波取平均得到一条"整体运动"时序，做谱特征
    s = W.mean(axis=1)
    n = len(s)
    zcr = float(np.mean(np.abs(np.diff(np.signbit(s).astype(np.int8))) > 0))
    spec = np.abs(np.fft.rfft(s * np.hanning(n)))
    p = spec ** 2
    p = p / (p.sum() + eps)
    p = p[p > 0]
    spec_entropy = float(-(p * np.log(p)).sum() / np.log(len(spec) + eps))

    third = max(1, n // 3)
    drift = float(abs(s[-third:].mean() - s[:third].mean()) / (s.std() + eps))

    return {
        'rel_energy': energy / (empty_ref + eps) if empty_ref else energy,
        'corr_mean': corr_mean,
        'pca_ratio': pca_ratio,
        'diff_std': diff_std,
        'peak_factor': peak_factor,
        'spec_entropy': spec_entropy,
        'zcr': zcr,
        'drift': drift,
        'raw_energy': energy,
        'p95_range': p95,
    }


class TreeEstimator:
    """把 sklearn 决策树导出成嵌套 dict 后，用纯 Python 递归求值。"""

    def __init__(self, spec):
        self.spec = spec
        self.empty_ref = float(spec.get('empty_ref', 1.0))
        self.tree = spec['tree']
        self.classes = spec.get('classes', [0, 1, 2, 3])
        self.features = spec.get('features', FEATURES)

    def _walk(self, node, x):
        while 'class' not in node:
            v = x.get(node['feature'], 0.0)
            node = node['left'] if v <= node['threshold'] else node['right']
        return int(node['class']), node

    def predict(self, feats):
        if feats is None:
            return None
        return self._walk(self.tree, feats)[0]

    def predict_detail(self, feats):
        if feats is None:
            return None
        cls, leaf = self._walk(self.tree, feats)
        return cls, leaf.get('proba', {}), leaf.get('samples', 0)


def export_tree(clf, feature_names, classes, empty_ref):
    """sklearn DecisionTreeClassifier → 可 JSON 序列化的嵌套 dict。"""
    t = clf.tree_
    values = t.value  # (n_nodes, n_classes, 1)

    def build(i):
        if t.children_left[i] == -1:
            counts = values[i][0]
            total = counts.sum()
            proba = {str(int(c)): float(counts[k] / total) for k, c in enumerate(classes)}
            return {
                'class': int(classes[int(np.argmax(counts))]),
                'samples': int(total),
                'proba': proba,
            }
        return {
            'feature': feature_names[t.feature[i]],
            'threshold': float(t.threshold[i]),
            'left': build(int(t.children_left[i])),
            'right': build(int(t.children_right[i])),
        }

    return {
        'empty_ref': float(empty_ref),
        'features': list(feature_names),
        'classes': [int(c) for c in classes],
        'tree': build(0),
    }
