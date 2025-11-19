from PyQt6.QtWidgets import (
    QToolBar, QFontComboBox, QComboBox, QToolButton, QWidget, 
    QHBoxLayout, QLabel, QFrame, QButtonGroup
)
from PyQt6.QtGui import QFont, QAction, QIcon
from PyQt6.QtCore import Qt, pyqtSignal

class TextFormatToolbar(QToolBar):
    # Các tín hiệu gửi ra khi người dùng thay đổi cài đặt
    font_family_changed = pyqtSignal(str)
    font_size_changed = pyqtSignal(int)
    bold_toggled = pyqtSignal(bool)
    italic_toggled = pyqtSignal(bool)
    underline_toggled = pyqtSignal(bool)
    alignment_changed = pyqtSignal(Qt.AlignmentFlag)

    def __init__(self, parent=None):
        super().__init__("Công cụ văn bản", parent)
        self.setMovable(False)
        self.setVisible(False) # Mặc định ẩn
        self.setStyleSheet("""
            QToolBar { background-color: #F3F3F3; border-bottom: 1px solid #D0D0D0; padding: 5px; }
            QToolButton { padding: 4px; border-radius: 3px; }
            QToolButton:hover { background-color: #E0E0E0; }
            QToolButton:checked { background-color: #C0E0F0; border: 1px solid #80C0FF; }
        """)

        # 1. Chọn Font chữ (QFontComboBox tự động load font hệ thống)
        self.combo_font = QFontComboBox()
        self.combo_font.setFixedWidth(150)
        self.combo_font.currentFontChanged.connect(lambda f: self.font_family_changed.emit(f.family()))
        self.addWidget(self.combo_font)

        self.addSeparator()

        # 2. Chọn Cỡ chữ
        self.combo_size = QComboBox()
        self.combo_size.setEditable(True)
        self.combo_size.setFixedWidth(60)
        sizes = [8, 9, 10, 11, 12, 14, 16, 18, 20, 22, 24, 26, 28, 36, 48, 72]
        self.combo_size.addItems([str(s) for s in sizes])
        self.combo_size.setCurrentText("12")
        self.combo_size.currentTextChanged.connect(self._on_size_changed)
        self.addWidget(self.combo_size)

        self.addSeparator()

        # 3. Các nút định dạng (B, I, U)
        self.btn_bold = self._create_toggle_button("B", "In đậm")
        self.btn_bold.setStyleSheet("font-weight: bold;")
        self.btn_bold.toggled.connect(self.bold_toggled.emit)

        self.btn_italic = self._create_toggle_button("I", "In nghiêng")
        self.btn_italic.setStyleSheet("font-style: italic; font-family: serif;")
        self.btn_italic.toggled.connect(self.italic_toggled.emit)

        self.btn_underline = self._create_toggle_button("U", "Gạch chân")
        self.btn_underline.setStyleSheet("text-decoration: underline;")
        self.btn_underline.toggled.connect(self.underline_toggled.emit)

        self.addSeparator()

        # 4. Canh lề (Trái, Giữa, Phải)
        self.align_group = QButtonGroup(self)
        self.align_group.setExclusive(True)

        self.btn_align_left = self._create_check_button("Left", "Canh trái", Qt.AlignmentFlag.AlignLeft)
        self.btn_align_center = self._create_check_button("Center", "Canh giữa", Qt.AlignmentFlag.AlignCenter)
        self.btn_align_right = self._create_check_button("Right", "Canh phải", Qt.AlignmentFlag.AlignRight)
        
        self.btn_align_left.setChecked(True) # Mặc định trái

    def _create_toggle_button(self, text, tooltip):
        btn = QToolButton()
        btn.setText(text)
        btn.setToolTip(tooltip)
        btn.setCheckable(True)
        btn.setFixedSize(30, 30)
        self.addWidget(btn)
        return btn

    def _create_check_button(self, text, tooltip, align_flag):
        btn = QToolButton()
        btn.setText(text[0]) # Lấy chữ cái đầu L, C, R
        btn.setToolTip(tooltip)
        btn.setCheckable(True)
        btn.setFixedSize(30, 30)
        btn.clicked.connect(lambda: self.alignment_changed.emit(align_flag))
        self.align_group.addButton(btn)
        self.addWidget(btn)
        return btn

    def _on_size_changed(self, text):
        if text.isdigit():
            self.font_size_changed.emit(int(text))

    def set_state(self, font: QFont, alignment=Qt.AlignmentFlag.AlignLeft):
        """Cập nhật trạng thái toolbar dựa trên text box hiện tại"""
        self.blockSignals(True) # Tạm ngưng phát tín hiệu để không bị loop
        
        self.combo_font.setCurrentFont(font)
        self.combo_size.setCurrentText(str(font.pointSize()))
        self.btn_bold.setChecked(font.bold())
        self.btn_italic.setChecked(font.italic())
        self.btn_underline.setChecked(font.underline())
        
        if alignment & Qt.AlignmentFlag.AlignLeft: self.btn_align_left.setChecked(True)
        elif alignment & Qt.AlignmentFlag.AlignCenter: self.btn_align_center.setChecked(True)
        elif alignment & Qt.AlignmentFlag.AlignRight: self.btn_align_right.setChecked(True)
        
        self.blockSignals(False)