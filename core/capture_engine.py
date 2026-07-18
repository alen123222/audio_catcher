import time
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal
import pyaudiowpatch as pyaudio

class CaptureEngine(QThread):
    """
    WASAPI 音频捕获引擎线程
    支持系统 Loopback 实时录制，低延迟流处理
    """
    audio_chunk_signal = pyqtSignal(np.ndarray)  # 发送实时 PCM 音频块供波形渲染
    audio_level_signal = pyqtSignal(float)       # 发送当前音量电平 (0.0 ~ 1.0)
    error_signal = pyqtSignal(str)               # 错误通知

    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_recording = False
        self.is_paused = False
        self.recorded_chunks = []
        self.target_device_index = None
        self.sample_rate = 44100
        self.channels = 2
        self.pa = None

    def get_loopback_devices(self):
        """获取所有可用 WASAPI Loopback 输入/输出设备"""
        p = pyaudio.PyAudio()
        devices = []
        try:
            # 找到 WASAPI Host API
            wasapi_info = None
            for i in range(p.get_host_api_count()):
                api_info = p.get_host_api_info_by_index(i)
                if api_info["type"] == pyaudio.paWASAPI:
                    wasapi_info = api_info
                    break

            if not wasapi_info:
                return []

            # 遍历设备查找 Loopback 设备
            default_speakers = p.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
            
            for i in range(p.get_device_count()):
                dev = p.get_device_info_by_index(i)
                if dev["hostApi"] == wasapi_info["index"]:
                    if dev.get("isLoopbackDevice", False) or dev["name"] == default_speakers["name"]:
                        is_default = (dev["name"] == default_speakers["name"] or dev.get("isLoopbackDevice", False))
                        devices.append({
                            "index": dev["index"],
                            "name": dev["name"],
                            "is_loopback": dev.get("isLoopbackDevice", False),
                            "max_input_channels": dev["maxInputChannels"],
                            "max_output_channels": dev["maxOutputChannels"],
                            "default_sample_rate": int(dev["defaultSampleRate"]),
                            "is_default": is_default
                        })
        except Exception as e:
            print(f"获取设备失败: {e}")
        finally:
            p.terminate()

        return devices

    def set_target_device(self, device_index: int = None):
        self.target_device_index = device_index

    def start_recording(self, device_index: int = None):
        self.target_device_index = device_index
        self.recorded_chunks = []
        self.is_recording = True
        self.is_paused = False
        self.start()

    def stop_recording(self) -> np.ndarray:
        self.is_recording = False
        self.wait(2000)  # 等待线程安全结束
        if self.recorded_chunks:
            return np.concatenate(self.recorded_chunks, axis=0)
        return np.array([])

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        return self.is_paused

    def run(self):
        """后台捕获循环"""
        self.pa = pyaudio.PyAudio()
        try:
            loopback_device = None
            
            # 如果指定了设备索引，直接读取
            if self.target_device_index is not None:
                try:
                    loopback_device = self.pa.get_device_info_by_index(self.target_device_index)
                except Exception:
                    loopback_device = None

            # 若未指定或无效，寻找默认 Loopback 设备
            if not loopback_device:
                wasapi_info = self.pa.get_host_api_info_by_type(pyaudio.paWASAPI)
                default_speakers = self.pa.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
                
                if not default_speakers.get("isLoopbackDevice", False):
                    for loopback in self.pa.get_loopback_device_info_generator():
                        if default_speakers["name"] in loopback["name"]:
                            loopback_device = loopback
                            break
                    if not loopback_device:
                        loopback_device = self.pa.get_default_loopback_device_info()
                else:
                    loopback_device = default_speakers

            if not loopback_device:
                self.error_signal.emit("未检测到系统 WASAPI 音频输出设备")
                return

            self.sample_rate = int(loopback_device["defaultSampleRate"])
            self.channels = loopback_device["maxInputChannels"] or 2

            # 打开音频流
            stream = self.pa.open(
                format=pyaudio.paFloat32,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=loopback_device["index"],
                frames_per_buffer=1024
            )

            while self.is_recording:
                try:
                    data = stream.read(1024, exception_on_overflow=False)
                    if not data:
                        continue
                    
                    # 转为 numpy float32 数组 [-1.0, 1.0]
                    pcm_chunk = np.frombuffer(data, dtype=np.float32)
                    
                    # 调整 shape (samples, channels)
                    if self.channels > 1 and len(pcm_chunk) % self.channels == 0:
                        pcm_chunk = pcm_chunk.reshape(-1, self.channels)

                    # 计算实时音量 RMS
                    if len(pcm_chunk) > 0:
                        rms = np.sqrt(np.mean(np.square(pcm_chunk)))
                        self.audio_level_signal.emit(float(min(1.0, rms * 3.0))) # 缩放到合适视觉电平

                    if not self.is_paused:
                        self.recorded_chunks.append(pcm_chunk)

                    # 触发实时波形信号
                    self.audio_chunk_signal.emit(pcm_chunk)

                except Exception as stream_err:
                    print(f"数据读取异常: {stream_err}")
                    time.sleep(0.01)

            stream.stop_stream()
            stream.close()

        except Exception as e:
            self.error_signal.emit(f"捕获引擎异常: {str(e)}")
        finally:
            if self.pa:
                self.pa.terminate()
