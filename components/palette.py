from PyQt6.QtWidgets import (
    QWidget, QGridLayout, QHBoxLayout, QToolButton, QPushButton
)
from PyQt6.QtGui import QColor
from PyQt6.QtCore import pyqtSignal

# =====================================================
# COMPONENT MỚI: BẢNG MÀU (COLORS)
# =====================================================
class ColorPaletteWidget(QWidget):
    color_selected = pyqtSignal(QColor) 

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(220, 100) 
        
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(10)

        # Bảng màu 28 ô
        color_grid = QGridLayout()
        color_grid.setSpacing(2)
        
        colors = [
            "#000000", "#1F1F1F", "#7F0000", "#FF0000", "#FFC90E", "#92D050", "#00B050", "#00B0F0", "#0070C0", "#7030A0",
            "#FFFFFF", "#D0D0D0", "#A5A5A5", "#F79646", "#FDEE00", "#C5E0B3", "#9CD98D", "#A9D0F5", "#8EA9DB", "#B4A0C7",
            "#BFBFBF", "#808080", "#C00000", "#D99B00", "#76933C", "#008037", "#0080A3", "#00528B", "#492370", "#9A325E"
        ]
        
        positions = [(row, col) for row in range(3) for col in range(10)]

        for i, (row, col) in enumerate(positions):
            if i < len(colors):
                color_btn = self._create_color_swatch(QColor(colors[i]))
                color_grid.addWidget(color_btn, row, col)

        main_layout.addLayout(color_grid)

        # Nút Color Picker (bánh xe màu)
        self.btn_color_dialog = QToolButton()
        self.btn_color_dialog.setText("🎨") 
        self.btn_color_dialog.setFixedSize(30, 30)
        self.btn_color_dialog.setStyleSheet("font-size: 20px; border: 1px solid #CCC; border-radius: 15px;")
        main_layout.addWidget(self.btn_color_dialog)
        
        self.setLayout(main_layout)

    def _create_color_swatch(self, color):
        btn = QPushButton()
        btn.setFixedSize(20, 20)
        btn.setStyleSheet(f"background-color: {color.name()}; border: 1px solid #C0C0C0;")
        btn.clicked.connect(lambda: self.color_selected.emit(color))
        return btn