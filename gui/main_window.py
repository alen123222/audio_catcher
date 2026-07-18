import os
import subprocess
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QComboBox, QLineEdit, QFileDialog, QProgressBar, 
    QMessageBox, QGroupBox, QFrame, QInputDialog
)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QIcon, QFont

from utils.config import Config
from core.capture_engine import CaptureEngine
from core.audio_processor import AudioProcessor
from gui.waveform_widget import WaveformWidget
from gui.process_selector import ProcessSelectorDialog

class MainWindow(QMainWindow):
    """AudioCatcher 主界面"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{Config.APP_NAME} v{Config.VERSION} - 捕获播放器音频工具")
        self.resize(850, 600)
        self.setMinimumSize(720, 500)

        # 录音引擎
        self.capture_engine = CaptureEngine()
        self.capture_engine.audio_chunk_signal.connect(self.on_audio_chunk)
        self.capture_engine.audio_level_signal.connect(self.on_audio_level)
        self.capture_engine.error_signal.connect(self.on_capture_error)

        # 录音计时器
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_timer)
        self.record_seconds = 0
        self.target_duration = 0
        self.is_standby_mode = False

        # 当前参数
        self.selected_device_index = None
        self.selected_source_name = "系统默认音频输出 (WASAPI Loopback)"

        self.init_ui()
        self.load_stylesheet()

    def load_stylesheet(self):
        qss_path = os.path.join(os.path.dirname(__file__), "style.qss")
        if os.path.exists(qss_path):
            with open(qss_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

    def init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(16, 16, 16, 16)

        # 1. 顶部控制栏 (音频源与格式参数)
        top_box = QGroupBox("捕获设置与配置")
        top_layout = QHBoxLayout(top_box)

        self.lbl_source = QLabel(f"音源: <b>{self.selected_source_name}</b>")
        self.btn_select_source = QPushButton("🎯 选择捕获源")
        self.btn_select_source.clicked.connect(self.open_source_selector)

        lbl_fmt = QLabel("导出格式:")
        self.combo_format = QComboBox()
        for label, fmt in Config.SUPPORTED_FORMATS.items():
            self.combo_format.addItem(label, fmt)

        lbl_duration = QLabel("自动停止时长(秒):")
        self.txt_duration = QLineEdit()
        self.txt_duration.setPlaceholderText("留空为手动停止")
        self.txt_duration.setFixedWidth(120)

        lbl_silence = QLabel("开头静音(秒):")
        self.txt_silence = QLineEdit()
        self.txt_silence.setText("1.0")
        self.txt_silence.setFixedWidth(60)

        top_layout.addWidget(self.lbl_source, 1)
        top_layout.addWidget(self.btn_select_source)
        top_layout.addWidget(lbl_duration)
        top_layout.addWidget(self.txt_duration)
        top_layout.addWidget(lbl_silence)
        top_layout.addWidget(self.txt_silence)
        top_layout.addWidget(lbl_fmt)
        top_layout.addWidget(self.combo_format)
        main_layout.addWidget(top_box)

        # 2. 输出路径设置栏
        path_box = QGroupBox("保存路径")
        path_layout = QHBoxLayout(path_box)

        self.txt_output_dir = QLineEdit()
        self.txt_output_dir.setText(Config.get_default_output_dir())
        self.btn_browse = QPushButton("📁 浏览...")
        self.btn_browse.clicked.connect(self.browse_output_dir)
        self.btn_open_folder = QPushButton("📂 打开目录")
        self.btn_open_folder.clicked.connect(self.open_output_dir)

        path_layout.addWidget(self.txt_output_dir, 1)
        path_layout.addWidget(self.btn_browse)
        path_layout.addWidget(self.btn_open_folder)
        main_layout.addWidget(path_box)

        # 3. 实时波形绘制区
        wave_box = QGroupBox("实时音频波形")
        wave_layout = QVBoxLayout(wave_box)
        self.waveform_widget = WaveformWidget()
        wave_layout.addWidget(self.waveform_widget)

        # 实时音量电平条
        vu_layout = QHBoxLayout()
        vu_label = QLabel("音量电平:")
        self.vu_meter = QProgressBar()
        self.vu_meter.setObjectName("vuMeter")
        self.vu_meter.setRange(0, 100)
        self.vu_meter.setValue(0)
        self.vu_meter.setTextVisible(False)
        vu_layout.addWidget(vu_label)
        vu_layout.addWidget(self.vu_meter)
        wave_layout.addLayout(vu_layout)

        main_layout.addWidget(wave_box, 1)

        # 4. 录制控制面板 (计时器 + 核心控制按钮)
        ctrl_box = QFrame()
        ctrl_box.setObjectName("cardContainer")
        ctrl_layout = QHBoxLayout(ctrl_box)

        self.lbl_timer = QLabel("00:00:00")
        self.lbl_timer.setObjectName("lblTimer")
        self.lbl_timer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_standby = QPushButton("🟡 待机 (有声音自动录)")
        self.btn_standby.setObjectName("btnStandby")
        self.btn_standby.clicked.connect(self.start_standby)

        self.btn_record = QPushButton("🔴 开始截取音频")
        self.btn_record.setObjectName("btnRecord")
        self.btn_record.clicked.connect(self.start_recording)

        self.btn_pause = QPushButton("⏸ 暂停")
        self.btn_pause.setObjectName("btnPause")
        self.btn_pause.setEnabled(False)
        self.btn_pause.clicked.connect(self.toggle_pause)

        self.btn_stop = QPushButton("⏹ 停止并保存")
        self.btn_stop.setObjectName("btnStop")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop_recording)

        ctrl_layout.addWidget(self.lbl_timer)
        ctrl_layout.addStretch()
        ctrl_layout.addWidget(self.btn_standby)
        ctrl_layout.addWidget(self.btn_record)
        ctrl_layout.addWidget(self.btn_pause)
        ctrl_layout.addWidget(self.btn_stop)

        main_layout.addWidget(ctrl_box)

        # 5. 底部状态栏
        self.statusBar().showMessage("准备就绪。随时可点击 [开始截取音频] 记录播放器声音。")

    def open_source_selector(self):
        dlg = ProcessSelectorDialog(self.capture_engine, self)
        if dlg.exec():
            if dlg.selected_mode == "system":
                self.selected_device_index = None
                self.selected_source_name = "系统默认音频输出 (WASAPI Loopback)"
            else:
                self.selected_device_index = dlg.selected_device_index
                if dlg.selected_process:
                    p = dlg.selected_process
                    self.selected_source_name = f"应用: {p['display_name']} (PID: {p['pid']})"
                else:
                    self.selected_source_name = f"设备 Device #{dlg.selected_device_index}"
            
            self.lbl_source.setText(f"音源: <b>{self.selected_source_name}</b>")

    def browse_output_dir(self):
        directory = QFileDialog.getExistingDirectory(self, "选择保存目录", self.txt_output_dir.text())
        if directory:
            self.txt_output_dir.setText(directory)

    def open_output_dir(self):
        path = self.txt_output_dir.text()
        if os.path.exists(path):
            os.startfile(path)
        else:
            QMessageBox.warning(self, "警告", "输出目录不存在！")

    def start_standby(self):
        duration_str = self.txt_duration.text().strip()
        self.target_duration = 0
        if duration_str:
            try:
                self.target_duration = int(duration_str)
                if self.target_duration <= 0:
                    raise ValueError
            except ValueError:
                QMessageBox.warning(self, "参数错误", "请输入有效的录制时长(正整数秒)。")
                return

        self.record_seconds = 0
        self.lbl_timer.setText("00:00:00")
        self.waveform_widget.clear_waveform()

        self.capture_engine.start_recording(device_index=self.selected_device_index)
        # 立即暂停，进入待机
        self.capture_engine.toggle_pause()
        self.is_standby_mode = True

        self.btn_standby.setEnabled(False)
        self.btn_record.setEnabled(False)
        self.btn_pause.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_select_source.setEnabled(False)
        self.combo_format.setEnabled(False)
        self.txt_duration.setEnabled(False)
        self.txt_silence.setEnabled(False)

        self.statusBar().showMessage("🟡 处于待机状态：检测到声音将自动开始录制...")

    def start_recording(self):
        duration_str = self.txt_duration.text().strip()
        self.target_duration = 0
        if duration_str:
            try:
                self.target_duration = int(duration_str)
                if self.target_duration <= 0:
                    raise ValueError
            except ValueError:
                QMessageBox.warning(self, "参数错误", "请输入有效的录制时长(正整数秒)。")
                return

        self.record_seconds = 0
        self.lbl_timer.setText("00:00:00")
        self.waveform_widget.clear_waveform()

        self.capture_engine.start_recording(device_index=self.selected_device_index)

        self.is_standby_mode = False
        self.btn_standby.setEnabled(False)
        self.btn_record.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_stop.setEnabled(True)
        self.btn_select_source.setEnabled(False)
        self.combo_format.setEnabled(False)
        self.txt_duration.setEnabled(False)
        self.txt_silence.setEnabled(False)

        self.timer.start()
        self.statusBar().showMessage("正在录制音频中...")

    def toggle_pause(self):
        is_paused = self.capture_engine.toggle_pause()
        if is_paused:
            self.btn_pause.setText("▶ 继续")
            self.timer.stop()
            self.statusBar().showMessage("录制已暂停")
        else:
            self.btn_pause.setText("⏸ 暂停")
            self.timer.start()
            self.statusBar().showMessage("正在录制音频中...")

    def stop_recording(self):
        self.timer.stop()
        self.statusBar().showMessage("正在停止录制并处理音频...")

        pcm_data = self.capture_engine.stop_recording()

        self.btn_standby.setEnabled(True)
        self.btn_record.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_pause.setText("⏸ 暂停")
        self.btn_stop.setEnabled(False)
        self.btn_select_source.setEnabled(True)
        self.combo_format.setEnabled(True)
        self.txt_duration.setEnabled(True)
        self.txt_silence.setEnabled(True)
        self.is_standby_mode = False

        self.vu_meter.setValue(0)

        if len(pcm_data) == 0:
            QMessageBox.warning(self, "提示", "未截取出任何有效的音频数据。")
            self.statusBar().showMessage("录制取消")
            return

        fmt = self.combo_format.currentData()
        
        silence_sec = 1.0
        try:
            silence_sec = float(self.txt_silence.text().strip())
            if silence_sec < 0:
                silence_sec = 0.0
        except ValueError:
            silence_sec = 1.0

        try:
            saved_path = AudioProcessor.save_audio(
                pcm_data=pcm_data,
                sample_rate=self.capture_engine.sample_rate,
                format_ext=fmt,
                prepend_silence_sec=silence_sec
            )
            self.statusBar().showMessage(f"保存成功: {saved_path}")
            
            original_filename = os.path.basename(saved_path)
            original_name, ext = os.path.splitext(original_filename)

            new_name, ok = QInputDialog.getText(
                self,
                "录制完成 - 是否重命名？",
                f"音频已成功保存为:\n{original_filename}\n\n如果您想重命名，请在下方输入新名称 (留空或取消则保留原名):",
                QLineEdit.EchoMode.Normal,
                original_name
            )

            if ok and new_name.strip() and new_name.strip() != original_name:
                new_filename = f"{new_name.strip()}{ext}"
                new_full_path = os.path.join(os.path.dirname(saved_path), new_filename)
                try:
                    if os.path.exists(new_full_path):
                        QMessageBox.warning(self, "重命名失败", "目标文件已存在，已为您保留原默认文件名。")
                    else:
                        os.rename(saved_path, new_full_path)
                        self.statusBar().showMessage(f"重命名成功: {new_full_path}")
                except Exception as e:
                    QMessageBox.warning(self, "重命名失败", f"发生错误: {str(e)}\n\n已为您保留原默认文件名。")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存音频文件失败:\n{str(e)}")
            self.statusBar().showMessage("音频保存失败")

    def on_audio_chunk(self, pcm_chunk):
        self.waveform_widget.update_waveform(pcm_chunk)

    def on_audio_level(self, level: float):
        val = int(level * 100)
        self.vu_meter.setValue(val)

        # 待机模式检测触发 (极小声音即触发)
        if getattr(self, 'is_standby_mode', False) and level > 0.01:
            self.is_standby_mode = False
            self.capture_engine.toggle_pause() # 恢复录制
            self.btn_pause.setEnabled(True)
            self.timer.start()
            self.statusBar().showMessage("🔊 检测到音频，已自动开始录制！")

    def on_capture_error(self, err_msg: str):
        self.timer.stop()
        QMessageBox.critical(self, "录制异常", err_msg)
        self.stop_recording()

    def update_timer(self):
        self.record_seconds += 1
        hours = self.record_seconds // 3600
        minutes = (self.record_seconds % 3600) // 60
        secs = self.record_seconds % 60
        self.lbl_timer.setText(f"{hours:02d}:{minutes:02d}:{secs:02d}")

        if self.target_duration > 0 and self.record_seconds >= self.target_duration:
            self.statusBar().showMessage("已达到设定时长，正在自动停止...")
            self.stop_recording()
