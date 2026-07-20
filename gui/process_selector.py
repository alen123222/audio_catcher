from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QListWidget, QListWidgetItem, QPushButton, QRadioButton, QButtonGroup
)
from PyQt6.QtCore import Qt

class ProcessSelectorDialog(QDialog):
    """音频采集源选择对话框 (支持全局环回 / 识别特定播放器及设备)"""

    def __init__(self, capture_engine, parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择音频捕获源")
        self.resize(520, 420)
        self.capture_engine = capture_engine
        
        self.selected_mode = "system"  # "system" or "device"
        self.selected_device_index = None

        self.init_ui()
        self.load_devices()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # 模式选择单选框组
        self.mode_group = QButtonGroup(self)
        
        self.radio_system = QRadioButton("🌐 截取系统默认音频输出 (全局WASAPI环回)")
        self.radio_system.setChecked(True)
        self.radio_device = QRadioButton("🎯 指定特定声卡/音频设备 (如外接显示器、独立声卡)")

        self.mode_group.addButton(self.radio_system, 1)
        self.mode_group.addButton(self.radio_device, 2)

        layout.addWidget(self.radio_system)
        layout.addWidget(self.radio_device)

        # 搜索过滤框
        filter_layout = QHBoxLayout()
        filter_label = QLabel("过滤源/设备:")
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("输入设备或进程关键字搜索...")
        self.txt_search.textChanged.connect(self.filter_items)
        
        filter_layout.addWidget(filter_label)
        filter_layout.addWidget(self.txt_search)
        layout.addLayout(filter_layout)

        # 设备与进程展示列表
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        # 底部按钮
        btn_layout = QHBoxLayout()
        self.btn_refresh = QPushButton("🔄 刷新设备列表")
        self.btn_confirm = QPushButton("确认选择")
        self.btn_cancel = QPushButton("取消")

        self.btn_refresh.clicked.connect(self.load_devices)
        self.btn_confirm.clicked.connect(self.accept_selection)
        self.btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_confirm)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

        # 事件响应
        self.radio_system.toggled.connect(self.on_mode_changed)

    def load_devices(self):
        """加载 WASAPI 环回设备列表和活跃播放器列表"""
        self.list_widget.clear()

        # 添加默认主扬声器选项
        item = QListWidgetItem("🔊 [系统默认输出] 扬声器/耳机 (推荐)")
        item.setData(Qt.ItemDataRole.UserRole, None)
        self.list_widget.addItem(item)

        # 加载所有环回设备
        devices = self.capture_engine.get_loopback_devices()
        for dev in devices:
            name = dev["name"]
            idx = dev["index"]
            text = f"🎧 {name} (Device #{idx})"
            if dev["is_default"]:
                text += " [默认]"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, idx)
            self.list_widget.addItem(item)

        self.list_widget.setCurrentRow(0)

    def filter_items(self, text: str):
        text = text.lower()
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            item.setHidden(text not in item.text().lower())

    def on_mode_changed(self):
        is_system = self.radio_system.isChecked()
        self.list_widget.setEnabled(not is_system)

    def accept_selection(self):
        if self.radio_system.isChecked():
            self.selected_mode = "system"
            self.selected_device_index = None
        else:
            self.selected_mode = "device"
            curr_item = self.list_widget.currentItem()
            if curr_item:
                data = curr_item.data(Qt.ItemDataRole.UserRole)
                if isinstance(data, int):
                    self.selected_device_index = data

        self.accept()
