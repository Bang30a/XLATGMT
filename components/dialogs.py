import cv2
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QSlider, QLabel, QVBoxLayout, QSpinBox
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