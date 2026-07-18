import numpy as np
from PyQt6.QtWidgets import QWidget, QVBoxLayout
import pyqtgraph as pg

class WaveformWidget(QWidget):
    """
    基于 pyqtgraph 的高性能实时音频波形显示控件
    """
    def __init__(self, parent=None, max_samples: int = 2048):
        super().__init__(parent)
        self.max_samples = max_samples
        
        # 布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 配置 pg 图表全局选项
        pg.setConfigOptions(antialias=True)
        
        # 创建 PlotWidget
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('#0d1117')
        self.plot_widget.showGrid(x=True, y=True, alpha=0.15)
        self.plot_widget.setYRange(-1.0, 1.0)
        self.plot_widget.setMenuEnabled(False)
        self.plot_widget.setMouseEnabled(x=False, y=False)
        self.plot_widget.hideAxis('bottom')
        self.plot_widget.hideAxis('left')
        
        layout.addWidget(self.plot_widget)
        
        # 曲线定义
        pen_left = pg.mkPen(color='#3fb950', width=2)   # 荧光绿 (左声道/主声道)
        pen_right = pg.mkPen(color='#58a6ff', width=1.5)  # 炫酷蓝 (右声道)
        
        self.curve_left = self.plot_widget.plot(pen=pen_left)
        self.curve_right = self.plot_widget.plot(pen=pen_right)
        
        # 缓冲环
        self.buffer_left = np.zeros(self.max_samples, dtype=np.float32)
        self.buffer_right = np.zeros(self.max_samples, dtype=np.float32)

    def update_waveform(self, pcm_chunk: np.ndarray):
        """更新波形缓存并刷新视图"""
        if pcm_chunk is None or len(pcm_chunk) == 0:
            return
            
        try:
            # 判断声道
            if pcm_chunk.ndim == 2 and pcm_chunk.shape[1] >= 2:
                left_samples = pcm_chunk[:, 0]
                right_samples = pcm_chunk[:, 1]
            elif pcm_chunk.ndim == 2:
                left_samples = pcm_chunk[:, 0]
                right_samples = left_samples
            else:
                left_samples = pcm_chunk
                right_samples = pcm_chunk

            n_samples = len(left_samples)
            if n_samples > self.max_samples:
                left_samples = left_samples[-self.max_samples:]
                right_samples = right_samples[-self.max_samples:]
                n_samples = self.max_samples

            # 环形滑动覆盖更新
            self.buffer_left = np.roll(self.buffer_left, -n_samples)
            self.buffer_left[-n_samples:] = left_samples

            self.buffer_right = np.roll(self.buffer_right, -n_samples)
            self.buffer_right[-n_samples:] = right_samples

            # 重绘曲线
            self.curve_left.setData(self.buffer_left)
            self.curve_right.setData(self.buffer_right)
        except Exception as e:
            print(f"波形更新失败: {e}")

    def clear_waveform(self):
        self.buffer_left.fill(0)
        self.buffer_right.fill(0)
        self.curve_left.setData(self.buffer_left)
        self.curve_right.setData(self.buffer_right)
