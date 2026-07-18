import os
import sys

class Config:
    APP_NAME = "AudioCatcher"
    VERSION = "1.0.0"
    
    # 默认录音参数
    DEFAULT_SAMPLE_RATE = 44100
    DEFAULT_CHANNELS = 2
    DEFAULT_FORMAT = "wav"  # wav, flac, ogg
    
    # 支持的输出格式及对应拓展名
    SUPPORTED_FORMATS = {
        "WAV (无损原始波形)": "wav",
        "FLAC (无损压缩)": "flac",
        "OGG (Vorbis压缩)": "ogg"
    }

    @staticmethod
    def get_default_output_dir():
        user_music = os.path.join(os.path.expanduser("~"), "Music", "AudioCatcher")
        os.makedirs(user_music, exist_ok=True)
        return user_music
