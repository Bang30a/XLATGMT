import cv2
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QSlider, QLabel, QVBoxLayout,
    QSpinBox, QComboBox, QRadioButton, QGroupBox, QHBoxLayout
)
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtCore import Qt

from processors import core, filters

# =====================================================
# COMPONENT: HỘP THOẠI ĐIỀU CHỈNH SÁNG/TỐI
# =====================================================
class BrightnessContrastDialog(QDialog):
    def __init__(self, parent=None, cv_image=None):
        super().__init__(parent)
        self.setWindowTitle("Chỉnh Độ sáng / Tương phản")
        self.setFixedSize(500, 400) 

        if not hasattr(filters, 'adjust_brightness_contrast'):
            self.reject() 
            print("LỖI: Bạn chưa thêm hàm 'adjust_brightness_contrast' vào file processors/filters.py")
            return

        self.original_cv_image = cv_image
        self.preview_cv_image = cv2.resize(cv_image, (400, 300), interpolation=cv2.INTER_AREA)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout()
        self.lbl_preview = QLabel("Preview")
        self.lbl_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview.setFixedSize(400, 300)
        self.lbl_preview.setStyleSheet("border: 1px solid gray")
        layout.addWidget(self.lbl_preview, alignment=Qt.AlignmentFlag.AlignCenter)
        
        form_layout = QFormLayout()
        self.slider_bright = QSlider(Qt.Orientation.Horizontal)
        self.slider_bright.setRange(-127, 127); self.slider_bright.setValue(0)
        self.slider_bright.valueChanged.connect(self.update_preview)
        form_layout.addRow("Độ sáng:", self.slider_bright)
        
        self.slider_contrast = QSlider(Qt.Orientation.Horizontal)
        self.slider_contrast.setRange(-100, 100); self.slider_contrast.setValue(0)
        self.slider_contrast.valueChanged.connect(self.update_preview)
        form_layout.addRow("Tương phản:", self.slider_contrast)
        layout.addLayout(form_layout)
        
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept); btns.rejected.connect(self.reject) 
        layout.addWidget(btns)
        self.setLayout(layout)
        self.update_preview()

    def update_preview(self):
        b = self.slider_bright.value(); c = self.slider_contrast.value()
        processed_preview = filters.adjust_brightness_contrast(self.preview_cv_image, brightness=b, contrast=c)
        qimg = core.opencv_to_qimage(processed_preview)
        self.lbl_preview.setPixmap(QPixmap.fromImage(qimg))

    def get_values(self):
        return self.slider_bright.value(), self.slider_contrast.value()
# =====================================================
# COMPONENT: HỘP THOẠI THAY ĐỔI KÍCH THƯỚC (RESIZE)
# =====================================================
class ResizeDialog(QDialog):
    def __init__(self, parent=None, current_width=0, current_height=0):
        super().__init__(parent)
        self.setWindowTitle("Resize Image")
        self.setFixedSize(300, 150) # Cố định kích thước

        layout = QVBoxLayout()
        form_layout = QFormLayout()

        # 1. Ô nhập Chiều rộng (Width)
        self.spin_width = QSpinBox()
        self.spin_width.setRange(1, 10000) # Giới hạn 1 -> 10000 px
        self.spin_width.setValue(current_width) # Đặt giá trị hiện tại
        form_layout.addRow("Width (px):", self.spin_width)

        # 2. Ô nhập Chiều cao (Height)
        self.spin_height = QSpinBox()
        self.spin_height.setRange(1, 10000)
        self.spin_height.setValue(current_height)
        form_layout.addRow("Height (px):", self.spin_height)

        layout.addLayout(form_layout)

        # 3. Nút OK / Cancel
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self.setLayout(layout)

    def get_values(self):
        """Hàm để lấy giá trị cuối cùng khi bấm OK"""
        return self.spin_width.value(), self.spin_height.value()
    
class QualityDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Chất lượng ảnh (Nén)")
        self.setFixedSize(300, 120)

        layout = QVBoxLayout()
        form_layout = QFormLayout()

        # Thanh trượt chất lượng (1-100)
        self.slider_quality = QSlider(Qt.Orientation.Horizontal)
        self.slider_quality.setRange(1, 100)
        self.slider_quality.setValue(90) # Mặc định 90%
        
        # Nhãn hiển thị số %
        self.lbl_value = QLabel("90")
        self.slider_quality.valueChanged.connect(lambda val: self.lbl_value.setText(str(val)))
        
        form_layout.addRow("Chất lượng (%):", self.slider_quality)
        form_layout.addRow("", self.lbl_value) # Hiện số bên dưới

        layout.addLayout(form_layout)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self.setLayout(layout)

    def get_quality(self):
        return self.slider_quality.value()
    
class NewCanvasDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Tạo trang mới")
        self.setFixedSize(350, 250)

        layout = QVBoxLayout()

        # 1. ComboBox chọn Presets
        form_layout = QFormLayout()
        self.combo_presets = QComboBox()
        self.combo_presets.addItems(["A4 (794 x 1123 px)", "A3 (1123 x 1587 px)", "HD (1280 x 720 px)", "Full HD (1920 x 1080 px)", "Custom"])
        self.combo_presets.currentIndexChanged.connect(self.on_preset_changed)
        form_layout.addRow("Khổ giấy:", self.combo_presets)
        layout.addLayout(form_layout)

        # 2. Nhập kích thước Width/Height
        size_group = QGroupBox("Kích thước (Pixels)")
        size_layout = QFormLayout()
        self.spin_width = QSpinBox()
        self.spin_width.setRange(1, 10000)
        self.spin_width.setValue(794) # Mặc định A4 width
        
        self.spin_height = QSpinBox()
        self.spin_height.setRange(1, 10000)
        self.spin_height.setValue(1123) # Mặc định A4 height
        
        size_layout.addRow("Chiều rộng:", self.spin_width)
        size_layout.addRow("Chiều cao:", self.spin_height)
        size_group.setLayout(size_layout)
        layout.addWidget(size_group)

        # 3. Chọn Hướng giấy (Ngang/Dọc)
        orient_group = QGroupBox("Hướng giấy")
        orient_layout = QHBoxLayout()
        self.radio_portrait = QRadioButton("Dọc")
        self.radio_landscape = QRadioButton("Ngang")
        self.radio_portrait.setChecked(True)
        
        # Logic đảo chiều
        self.radio_portrait.toggled.connect(self.on_orientation_changed)
        self.radio_landscape.toggled.connect(self.on_orientation_changed)
        
        orient_layout.addWidget(self.radio_portrait)
        orient_layout.addWidget(self.radio_landscape)
        orient_group.setLayout(orient_layout)
        layout.addWidget(orient_group)

        # 4. Buttons
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self.setLayout(layout)

    def on_preset_changed(self, index):
        # Logic chọn preset
        if index == 0: # A4
            w, h = 794, 1123
        elif index == 1: # A3
            w, h = 1123, 1587
        elif index == 2: # HD
            w, h = 1280, 720
        elif index == 3: # Full HD
            w, h = 1920, 1080
        else: return # Custom

        # Điều chỉnh theo hướng giấy hiện tại
        if self.radio_landscape.isChecked():
            self.spin_width.setValue(max(w, h))
            self.spin_height.setValue(min(w, h))
        else:
            self.spin_width.setValue(min(w, h))
            self.spin_height.setValue(max(w, h))

    def on_orientation_changed(self):
        w = self.spin_width.value()
        h = self.spin_height.value()
        
        # Nếu chọn Ngang mà Width < Height -> Đảo
        if self.radio_landscape.isChecked() and w < h:
            self.spin_width.setValue(h)
            self.spin_height.setValue(w)
        # Nếu chọn Dọc mà Width > Height -> Đảo
        elif self.radio_portrait.isChecked() and w > h:
            self.spin_width.setValue(h)
            self.spin_height.setValue(w)

    def get_size(self):
        return self.spin_width.value(), self.spin_height.value()