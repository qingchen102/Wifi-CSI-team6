
import sys
import os
import time
from datetime import datetime
import numpy as np
from slidingWindow import SlidingWindow
from hampel import hampel
import pandas as pd
import glob
from scipy import stats
from scipy.fft import fft
from scipy import signal


def highpass_filter_axis0(data, cutoff=0.02, fs=50, order=4):
    """高通滤波"""
    b, a = signal.butter(order, cutoff, btype='high', analog=False)
    return signal.filtfilt(b, a, data, axis=0)


def lowpass_filter_axis0(data, cutoff=0.4, fs=50, order=4):
    """
    低通滤波器：保留低频成分，衰减高频噪声
    
    参数：
        data   : 输入信号（一维数组）
        cutoff : 归一化截止频率 = 实际截止频率 / (fs/2)
        fs     : 采样率 (Hz)
        order  : 滤波器阶数
    """
    b, a = signal.butter(order, cutoff, btype='low', analog=False)
    return signal.filtfilt(b, a, data, axis=0)

#  滤除CSI模长中的低频率的趋势变化，同时保留直流分量  
def csi_detrend_filter_axis0(data):
    """由于去除直流分量， 不利于后续波动性分析;
       再进行高通滤波后，需要重新 补回直流分量"""
    avg_val = np.mean(data,axis=0)
    detrend_data = highpass_filter_axis0(data, cutoff=0.006, fs=50)
    return detrend_data + avg_val

# 滤除 高频噪声
# 同时 滤除CSI模长中的低频率的趋势变化，同时保留直流分量
def csi_bandpass_filter_axis0(np_data, cutoff_low=0.006, cutoff_high=0.4, samp_fs=50)->np.array:
    butterfilted_val = lowpass_filter_axis0(np_data, cutoff=cutoff_high, fs=samp_fs)
    butterfilted_val = csi_detrend_filter_axis0(butterfilted_val)
    return butterfilted_val

def scale_feats(list_arr):
    max_val = max(list_arr)
    min_val = min(list_arr)
    val_width = max_val-min_val
    normal_data = [(item - min_val)/val_width for item in list_arr ]
    return normal_data

#  带直流偏置，全正数的数据，归一化到0-1之间 
def scale_feats_axis0(block):
    avg_val = np.mean(block,axis=0)

    scaled_data = block / avg_val
    return scaled_data

# 已中心化到0的数据，再做归一化
# 如 做了高通滤波后，就需要使用此归一化方式
def center_zero_scale_feats_axis0(block):
    max_val = np.max(block,axis=0)
    min_val = np.min(block,axis=0)
    val_width = max_val-min_val

    scaled_data = (block- min_val)/val_width
    return scaled_data

# 已中心化到0附近，包含负值的数据，再做归一化
# 如 做了高通滤波后，就需要使用此归一化方式
def center_zero_scale2_feats_axis0(block):
    # max_val = np.max(block,axis=0)
    min_val = np.min(block,axis=0)
    # val_width = max_val-min_val
    middle_val = block- min_val
    
    return scale_feats_axis0(middle_val)

def extract_frequency_features(window_data):
    """
    提取频域特征（对每列子载波做 FFT）
    
    利用 FFT 实信号频谱的共轭对称性：第 k 个与第 n-k 个系数互为共轭、幅度相同，
    后一半频率点为冗余数据，因此只保留一半有效数据（正频率部分，含直流与奈奎斯特频率）。
    
    返回：每个子载波的 有效 FFT 幅度谱 + 主频位置 + 主频幅度
         返回形状为 (子载波数, 有效频率点数+2)
    """
    n_cols = window_data.shape[1]          # 子载波数
    n_freq_bins = window_data.shape[0]     # FFT 点数 = 窗口长度
    # 实信号 FFT 有效独立频率点数为 n//2 + 1（含直流分量索引0 和 奈奎斯特频率索引 n//2）
    n_keep = n_freq_bins // 2 + 1
    features = np.zeros((n_cols, n_keep + 2))

    for col in range(n_cols):
        col_data = window_data[:, col]

        # 去均值（FFT 前移除直流分量，便于观察交流频谱）
        mean = np.mean(col_data)
        col_data -= mean
        # 计算 FFT
        fft_result = fft(col_data)
        fft_magnitude = np.abs(fft_result)

        # 只保留一半有效数据（正频率部分），利用 FFT 频谱对称性去掉冗余的负频率部分
        fft_magnitude_half = fft_magnitude[:n_keep]

        # 主频位置（有效频谱中最大 FFT 系数的位置，归一化到 [0, 0.5]）
        max_idx = np.argmax(fft_magnitude_half)
        max_freq_idx = max_idx / n_freq_bins
        # 主频幅度
        max_magnitude = np.max(fft_magnitude_half)

        # 拼接：有效 FFT 幅度谱 + 主频位置 + 主频幅度
        features[col] = np.concatenate([fft_magnitude_half, [max_freq_idx, max_magnitude]])

    return features

def extract_statistics_features(window_data):
    """
    提取统计特征（每列40个子载波）
    返回：均值、方差、标准差、最大值、最小值、峰值因子、偏度、峰度
    """
    features = []
    peak_factor_list = []
    std_list = []
    volati_list = []
    
    for col in range(window_data.shape[1]):
        col_data = window_data[:, col]
        
        # 均值
        mean = np.mean(col_data)
        # 标准差
        std = np.std(col_data, ddof=0)
        # 最大值
        max_val = np.max(col_data)
        # 最小值
        min_val = np.min(col_data)
        # 峰值因子（峰值/均方根值）
        rms = np.sqrt(np.mean(col_data**2))
        peak_factor = max_val / rms if rms > 0 else 0
        peak_factor = peak_factor -1 #  防止特征中此值大于1， 相对其他值过大, 导致模型训练效果不好
        
        val_width = max_val-min_val
        # 波动率 
        volati = val_width/mean

        # features.extend([mean, var, std, max_val, min_val, peak_factor, skewness, kurtosis])
        # features.extend([peak_factor, std, volati])
        peak_factor_list.extend([peak_factor])
        std_list.extend([std])
        volati_list.extend([volati])
    
    # 计算均值
    peak_factor_mean = np.mean(peak_factor_list)
    std_mean = np.mean(std_list)
    volati_mean = np.mean(volati_list)
    features.extend([peak_factor_mean, std_mean, volati_mean])
    return features


def extract_subcarrier_correlation_features(window_data):
    """
    提取子载波间相关性特征（B1特征）

    物理原理：人体存在会产生多径效应，导致不同子载波经历不同的频率选择性衰落，
    从而破坏相邻子载波幅度序列的时间相关性。无人时CSI频谱平滑，
    相邻子载波高度相关；有人时相关性显著降低。

    对滑窗 [时间点 x 子载波] 的矩阵，对每个相邻子载波对（共 n_carrier-1 对），
    计算该窗口内两个子载波幅度序列的皮尔逊相关系数。

    返回：
        correlation_pairs : 每个相邻子载波对的相关系数 (n_carrier-1 维)
        corr_mean         : 相关系数均值
        corr_std          : 相关系数标准差
        corr_min          : 最小相关系数
        corr_max          : 最大相关系数
    """
    n_time, n_carrier = window_data.shape
    corr_list = []

    for col in range(n_carrier - 1):
        x = window_data[:, col]
        y = window_data[:, col + 1]

        # 手动计算皮尔逊相关系数，避免 scipy 逐对调用的开销
        x_mean = np.mean(x)
        y_mean = np.mean(y)
        x_centered = x - x_mean
        y_centered = y - y_mean

        denom = np.sqrt(np.sum(x_centered ** 2) * np.sum(y_centered ** 2))
        if denom == 0:
            corr_list.append(0.0)
        else:
            corr_val = np.sum(x_centered * y_centered) / denom
            # 数值防御：剪裁到[-1,1]，避免浮点误差越界
            corr_list.append(max(-1.0, min(1.0, corr_val)))

    corr_arr = np.array(corr_list)
    features = corr_arr.tolist()
    features.extend([
        np.mean(corr_arr),
        np.std(corr_arr, ddof=0),
        np.min(corr_arr),
        np.max(corr_arr),
    ])
    del features[18]  #  删除第19个元素; 因为目前选择的38个子载波，在中间的两个子载波处于STBC上下两半的衔接处，从统计的分析图可以看出，这两个子载波的信道相关性非常低，因此删除这两个子载波的信道相关性特征
    return features

def extract_jmp_features(window_data):
    """
    提取统计特征（按子载波维度）
    返回： 
    """
    features = []
    
    print("extract_jmp_features()  window_data.shape[1]: ", window_data.shape[1])
    for col in range(window_data.shape[1]):
        col_data = window_data[:, col]
        
        # 均值
        mean = np.mean(col_data)
        # 最大值
        max_val = np.max(col_data)
        # 最小值
        min_val = np.min(col_data)
        # 峰值因子（峰值/均方根值）
        rms = np.sqrt(np.mean(col_data**2))
        peak_factor = max_val / rms if rms > 0 else 0
        
        features.extend([peak_factor])
    
    return features

def is_all_zero(lst):
    for  x in lst:
        if x != 0.0:
            return False
    return True


class DataPreprocess:
    # ============= 调试输出开关：默认关闭 =============
    # 为 True 时，会在 hampel_filter_serizl__lenAdapt() 中
    # 将每个样本滤波后数据写入 filted_ampl_log_<时间戳>.csv
    # 该文件每样本一次 write()，是性能热点，默认应保持关闭
    DEBUG_WRITE_FILTED_AMPL = False
    # ================================================
    DATA_JUDGE_PER_CSI_NUM = 6

    def __init__(self,csi_len, filter_wind_size=40, feat_seq_len=30):
        # self.length=histroy_len
        self.csi_subcarrier_num = csi_len
        self.filter_wind_size = filter_wind_size
        self.feat_seq_size = feat_seq_len
        self.filter_pool_len =0  # 滤波队列中的元素个数   
        self.filter_pool = np.empty( [filter_wind_size+1,csi_len])  # 用于存储历史输入的列表   filter_mod_pool 
        self.sw = SlidingWindow(self.feat_seq_size, self.csi_subcarrier_num)
        self.var_sw = SlidingWindow(self.feat_seq_size, self.csi_subcarrier_num)
        self.dataJudge_jmp_cnt = self.DATA_JUDGE_PER_CSI_NUM  # 不需要每输入一份CSI进行一次判决, 间隔多少次进行一次判决  

        ## ============= 调试输出文件（仅在开关开启时创建） ==============
        # self.filted_ampl_fd = None
        # if self.DEBUG_WRITE_FILTED_AMPL:
        #     time_str = time.strftime('_%m%d_%H%M%S',time.localtime())
        #     filter_ampl_file="filted_ampl_log"+time_str+".csv"
        #     self.filted_ampl_fd=open(filter_ampl_file,'a')
        ## calc_input_filter_ampl_file="calc_input_ampl_"+time_str+".csv"
        ## self.calc_input_filted_ampl_fd=open(calc_input_filter_ampl_file,'a')
        ## ============= end of 调试输出文件 ==============
    
    def hampel_filter_serizl__lenAdapt(self,mod_list, filter_sigma=1.5) -> list:
        if len(mod_list) < 20:
            print(" input csi len err, is " , len(mod_list))
            return []

        if self.filter_pool_len < (self.filter_wind_size+1):  #41:
            self.filter_pool[self.filter_pool_len, :] = mod_list
            self.filter_pool_len += 1
            out_mod = []
        else:
            self.filter_pool[:-1, :] = self.filter_pool[1:, :]
            self.filter_pool[-1, :] = mod_list

            out_mod = np.zeros(self.csi_subcarrier_num)
            for i in range(0, self.csi_subcarrier_num):
                raw_data = self.filter_pool[:, i]
                filter_rst = hampel(raw_data, window_size=self.filter_wind_size, n_sigma=filter_sigma)

                filter_rst_data = filter_rst.filtered_data.tolist()
                out_mod[i] = filter_rst_data[self.filter_wind_size // 2]
            # ============= 调试输出滤波后数据（仅在开关开启时写入） ==============
            # if self.filted_ampl_fd is not None:
                # filter_ampl_formatted = ','.join(f'{x:.3f}' for x in out_mod)
                # self.filted_ampl_fd.write(filter_ampl_formatted)
                # self.filted_ampl_fd.write('\n')
            # ============= end of 调试输出滤波后数据 ==============

        return out_mod

    def data_preprocess(self,data_list):
        if(len(data_list) != self.csi_subcarrier_num):
            print("input len: ", len(data_list), " error")
            return []
        usefull_values=data_list #[2:54]
        filted_values = self.hampel_filter_serizl__lenAdapt(usefull_values,filter_sigma=2.5)
        if len(filted_values)==0 or is_all_zero(filted_values):
            return []

        value_block = self.sw.process_input(filted_values.tolist())
        if len(value_block) == 0:
            return []

        # 每隔几份CSI数据进行一次数据分析 
        if self.dataJudge_jmp_cnt < self.DATA_JUDGE_PER_CSI_NUM:
            self.dataJudge_jmp_cnt += 1
            # print("dataJudge_jmp_cnt: ", self.dataJudge_jmp_cnt)
            return []
        self.dataJudge_jmp_cnt = 0

        # 如果存在突变数据，则直接返回 
        # 用于解决底层芯片 应增益突变等导致的 输出模长值突变的情况  
        if self.detect_has_jump(value_block, threshold=0.8, axis=0) == True:
            return []
        
        np_ValueBlock = np.array(value_block)
        # self.calc_input_filted_ampl_fd.write('\n===================\nRaw_Amplitude_Data\n')
        # for row in np_ValueBlock:
        #     self.calc_input_filted_ampl_fd.write(','.join(f'{x:.3f}' for x in row) + '\n')
        # # self.calc_input_filted_ampl_fd.write('\n')
        # butterfilted_val = lowpass_filter_axis0(np_ValueBlock, cutoff=0.4, fs=50)
        # butterfilted_val = csi_detrend_filter_axis0(butterfilted_val)
        butterfilted_val = csi_bandpass_filter_axis0(np_ValueBlock, cutoff_low=0.006, cutoff_high=0.4, samp_fs=50)
        
        # ============= 验证分析 滤波效果 =================
        # sa_formatted = ','.join(f'{x:.3f}' for x in butterfilted_val.flatten())
        # self.calc_input_filted_ampl_fd.write(sa_formatted)
        # # for row in butterfilted_val:
        # #     self.calc_input_filted_ampl_fd.write(','.join(f'{x:.3f}' for x in row) + '\n')
        # self.calc_input_filted_ampl_fd.write('\n')
        # ============== ==========================
        
        #  二维数组 沿各子载波方向独立 计算标准化;   
        csi_sample = scale_feats_axis0( butterfilted_val )
        # self.calc_input_filted_ampl_fd.write('scale_feats_axis0 scaled_val_Data\n')
        # for row in csi_sample:
        #     self.calc_input_filted_ampl_fd.write(','.join(f'{x:.3f}' for x in row) + '\n')
        # self.calc_input_filted_ampl_fd.write('===================\n')

        vari_each_subCarrier = np.var(csi_sample, axis=0)
        newFeat = vari_each_subCarrier.tolist()
        newFeat.extend(extract_statistics_features(csi_sample))

        # ===== B1特征：子载波间相关性 =====
        # 人体存在破坏相邻子载波的时间相关性（多径频率选择性衰落）
        newFeat.extend(extract_subcarrier_correlation_features(csi_sample))

        return newFeat

    def detect_has_jump(self, data_block,threshold=1.0, axis=1):
        """
        检测二维数据中是否存在跳变
        
        参数:
            data: 二维数组 (n行, m列)
            threshold: 跳变阈值，默认10.0
            axis: 检测方向，0表示按列检测，1表示按行检测（默认）
        
        返回:
            jump_positions: 列表，包含跳变的位置 [(行, 列), ...]
            has_jump: 布尔值，是否存在跳变
        """
        data = np.array(data_block, dtype=float)
        jump_positions = []
        
        if axis == 1:  # 按行检测（水平方向）
            for j in range(data.shape[1] - 1):
                sum1 = np.sum(data[:, j])
                sum2 = np.sum(data[:, j+1])
                avg = (sum1 + sum2) / 2
                diff = abs(sum2 - sum1)
                dif_coef = diff / avg
                if dif_coef > threshold:
                    jump_positions.append((0,j,0,j+1,dif_coef))
        else:  # 按列检测（垂直方向）
            for i in range(data.shape[0] - 1):
                sum1 = np.sum(data[i,:])
                sum2 = np.sum(data[i+1,:])
                avg = (sum1 + sum2) / 2
                diff = abs(sum2 - sum1)
                dif_coef = diff / avg
                if dif_coef > threshold:
                    jump_positions.append((i, 0, i+1, 0, dif_coef))
        
        if len(jump_positions) > 0:
            for pos in jump_positions:
                print(f"  行{pos[0]}列{pos[1]} -> 行{pos[2]}列{pos[3]}, 差值比例: {pos[4]:.2f}")
            return True
        else:
            return False

