import os
import soundfile as sf
import numpy as np
from datetime import datetime
from utils.config import Config

class AudioProcessor:
    """音频数据编码与导出处理器"""

    @staticmethod
    def save_audio(pcm_data: np.ndarray, sample_rate: int, format_ext: str = "wav", custom_filename: str = None) -> str:
        """
        将 PCM 数组保存为指定格式的音频文件
        :param pcm_data: numpy 数组 (samples, channels)
        :param sample_rate: 采样率 (如 44100)
        :param format_ext: 导出格式 ("wav", "flac", "ogg")
        :param custom_filename: 自定义文件名
        :return: 保存的文件绝对路径
        """
        if pcm_data is None or len(pcm_data) == 0:
            raise ValueError("录制的音频数据为空")

        # 自动在最开头添加 1 秒的空白（静音）
        # 计算 1 秒包含的采样点数 (1 秒 * 采样率)
        silence_samples = sample_rate * 1
        
        # 判断数据的维度（单声道还是多声道）并生成对应的 0 数组
        if len(pcm_data.shape) > 1:
            num_channels = pcm_data.shape[1]
            silence_block = np.zeros((silence_samples, num_channels), dtype=pcm_data.dtype)
        else:
            silence_block = np.zeros((silence_samples,), dtype=pcm_data.dtype)
            
        # 将静音块拼接到原始数据的前面 (axis=0 代表沿着时间轴拼接)
        pcm_data = np.concatenate((silence_block, pcm_data), axis=0)

        output_dir = Config.get_default_output_dir()
        
        if not custom_filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            custom_filename = f"AudioCatcher_{timestamp}.{format_ext}"
        elif not custom_filename.endswith(f".{format_ext}"):
            custom_filename = f"{custom_filename}.{format_ext}"

        full_path = os.path.join(output_dir, custom_filename)

        # 选择格式
        format_upper = format_ext.upper()
        if format_upper == "WAV":
            # 使用 32-bit 浮点数保存，与 Windows WASAPI 混音引擎的原始精度完全一致，实现数学级别的 0 损失
            sf.write(full_path, pcm_data, sample_rate, subtype='FLOAT')
        elif format_upper == "FLAC":
            # FLAC 最高支持 24-bit 整数无损压缩
            sf.write(full_path, pcm_data, sample_rate, format='FLAC', subtype='PCM_24')
        elif format_upper == "OGG":
            sf.write(full_path, pcm_data, sample_rate, format='OGG', subtype='VORBIS')
        else:
            sf.write(full_path, pcm_data, sample_rate)

        return full_path
