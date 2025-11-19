from PyQt6.QtWidgets import (
    QToolBar, QFrame, QHBoxLayout, QVBoxLayout, QLabel, 
    QToolButton, QSpinBox, QMenu
)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt
from components.palette import ColorPaletteWidget

# =====================================================
# CLASS: RIBBON (THANH CÔNG CỤ)
# Mô phỏng giao diện Ribbon của MS Paint/Office
# =====================================================
class Ribbon(QToolBar):
    def __init__(self, parent):
        super().__init__("Ribbon", parent)
        self.parent_window = parent # Lưu tham chiếu đến cửa sổ chính (MainWindow) để gọi các hàm xử lý
        
        # Cố định thanh Toolbar, không cho kéo thả hay tách rời
        self.setMovable(False)
        self.setFloatable(False)
        # Style: Nền xám nhạt, bỏ viền
        self.setStyleSheet("QToolBar { background-color: #F0F0F0; border: none; padding: 5px; }")

        # Tạo khung chứa nội dung chính
        ribbon_frame = QFrame()
        ribbon_layout = QHBoxLayout(ribbon_frame)
        ribbon_layout.setContentsMargins(0, 0, 0, 0)
        ribbon_layout.setSpacing(10) # Khoảng cách giữa các nhóm chức năng

        # --- KHỞI TẠO CÁC NHÓM CHỨC NĂNG ---
        self._create_selection_group(ribbon_layout) # Nhóm Vùng chọn
        self._create_image_group(ribbon_layout)     # Nhóm Hình ảnh (Crop, Resize...)
        self._create_tools_group(ribbon_layout)     # Nhóm Công cụ (Bút, Tẩy...)
        self._create_brushes_group(ribbon_layout)   # Nhóm Nét vẽ (Kích thước bút)
        self._create_shapes_group(ribbon_layout)    # Nhóm Hình vẽ (Vuông, Tròn...)
        self._create_filters_group(ribbon_layout)   # Nhóm Bộ lọc (Sáng tối, Blur...)
        self._create_colors_group(ribbon_layout)    # Nhóm Màu sắc (Palette)

        # Đẩy tất cả về bên trái
        ribbon_layout.addStretch()
        self.addWidget(ribbon_frame)

    # -------------------------------------------------
    # CÁC HÀM TẠO NHÓM (GROUP CREATION)
    # -------------------------------------------------
    
    def _create_selection_group(self, layout):
        """Nhóm Vùng chọn"""
        group, content = self._create_group_box("Vùng chọn")
        btn_select_rect = self._create_tool_button("⬜\nChọn", 
            self.parent_window.action_set_selection_tool, tooltip="Chọn vùng hình chữ nhật")
        content.addWidget(btn_select_rect)
        layout.addWidget(group)

    def _create_image_group(self, layout):
        """Nhóm Hình ảnh (Chèn, Cắt, Resize, Xoay, Tách nền)"""
        group, content = self._create_group_box("Hình ảnh")
        
        btn_insert = self._create_tool_button("🖼️\nChèn", 
            self.parent_window.action_insert_image, tooltip="Chèn ảnh từ file")

        btn_crop = self._create_tool_button("✂️\nCắt", 
            self.parent_window.action_crop, tooltip="Cắt vùng chọn")

        btn_resize = self._create_tool_button("↔️\nĐổi cỡ", 
            self.parent_window.action_resize, tooltip="Thay đổi kích thước ảnh")
            
        btn_rotate = self._create_tool_button("↪️\nXoay", 
            self.parent_window.action_rotate, tooltip="Xoay 90 độ")
            
        btn_rembg = self._create_tool_button("🎭\nXóa nền", 
            self.parent_window.action_remove_bg, tooltip="Tách nền (GrabCut)")
        
        content.addWidget(btn_insert)
        content.addWidget(btn_crop)
        content.addWidget(btn_resize)
        content.addWidget(btn_rotate)
        content.addWidget(btn_rembg) 
        layout.addWidget(group)

    def _create_tools_group(self, layout):
        """Nhóm Công cụ vẽ cơ bản"""
        group, content = self._create_group_box("Công cụ")
        
        btn_pencil = self._create_tool_button("✏️\nBút chì", 
            self.parent_window.action_set_pencil, tooltip="Vẽ tự do")
        
        btn_fill = self._create_tool_button("🏺\nTô màu", 
            self.parent_window.action_set_fill_tool, tooltip="Đổ màu vùng kín") 
            
        btn_text = self._create_tool_button("A\nChữ", 
            self.parent_window.action_set_text_tool, tooltip="Thêm văn bản")
            
        btn_eraser = self._create_tool_button("🧽\nTẩy", 
            self.parent_window.action_set_eraser, tooltip="Xóa (Trong suốt)")
            
        btn_picker = self._create_tool_button("💧\nHút màu", 
            self.parent_window.action_set_picker_tool, tooltip="Lấy màu từ ảnh")
            
        btn_zoom = self._create_tool_button("🔍\nKính lúp", 
            self.parent_window.action_set_zoom_tool, tooltip="Phóng to / Thu nhỏ")
        
        content.addWidget(btn_pencil); content.addWidget(btn_fill); content.addWidget(btn_text)
        content.addWidget(btn_eraser); content.addWidget(btn_picker); content.addWidget(btn_zoom)
        layout.addWidget(group)

    def _create_brushes_group(self, layout):
        """Nhóm chỉnh kích thước nét vẽ"""
        group, content = self._create_group_box("Nét vẽ")
        
        # Nút menu popup chọn nhanh kích thước
        btn_brushes = QToolButton()
        btn_brushes.setText("🖌️\nCọ vẽ")
        btn_brushes.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_brushes.setFixedSize(60, 50)
        btn_brushes.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        
        brush_menu = QMenu(self.parent_window)
        brush_menu.addAction(QAction("Nét nhỏ (3px)", self.parent_window, 
            triggered=lambda: self.parent_window.change_brush_size(3)))
        brush_menu.addAction(QAction("Nét vừa (8px)", self.parent_window, 
            triggered=lambda: self.parent_window.change_brush_size(8)))
        brush_menu.addAction(QAction("Nét to (15px)", self.parent_window, 
            triggered=lambda: self.parent_window.change_brush_size(15)))
        btn_brushes.setMenu(brush_menu)
        content.addWidget(btn_brushes)
        
        # Ô nhập số (SpinBox) để chỉnh kích thước tùy ý
        self.spin_size = QSpinBox()
        self.spin_size.setRange(1, 100); self.spin_size.setValue(3)
        self.spin_size.valueChanged.connect(self.parent_window.change_brush_size)
        content.addWidget(self.spin_size)
        
        layout.addWidget(group)

    def _create_shapes_group(self, layout):
        """Nhóm hình học (Menu xổ xuống)"""
        group, content = self._create_group_box("Hình vẽ")
        btn_shapes = QToolButton()
        btn_shapes.setText("🔷\nHình")
        btn_shapes.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_shapes.setFixedSize(60, 50)
        btn_shapes.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        
        shape_menu = QMenu(self.parent_window)
        shape_menu.addAction(QAction("⬜ Hình chữ nhật", self.parent_window, triggered=self.parent_window.action_set_shape_rect))
        shape_menu.addAction(QAction("⎯ Đường thẳng", self.parent_window, triggered=self.parent_window.action_set_shape_line))
        shape_menu.addAction(QAction("⚪ Hình tròn", self.parent_window, triggered=self.parent_window.action_set_shape_circle))
        shape_menu.addAction(QAction("△ Hình tam giác", self.parent_window, triggered=self.parent_window.action_set_shape_triangle))
        btn_shapes.setMenu(shape_menu)
        content.addWidget(btn_shapes)
        layout.addWidget(group)

    def _create_filters_group(self, layout):
        """Nhóm bộ lọc ảnh"""
        group, content = self._create_group_box("Bộ lọc")
        btn_gray = self._create_tool_button("⚫\nĐen trắng", self.parent_window.action_filter_grayscale, tooltip="Chuyển sang đen trắng")
        btn_invert = self._create_tool_button("🎨\nÂm bản", self.parent_window.action_filter_invert, tooltip="Đảo ngược màu")
        btn_sharpen = self._create_tool_button("✨\nSắc nét", self.parent_window.action_filter_sharpen, tooltip="Làm nét ảnh")
        btn_blur = self._create_tool_button("💧\nLàm mờ", self.parent_window.action_filter_blur, tooltip="Làm mờ ảnh")
        btn_bright = self._create_tool_button("💡\nSáng/Tối", self.parent_window.action_brightness_contrast, tooltip="Chỉnh độ sáng tương phản")
        
        content.addWidget(btn_gray); content.addWidget(btn_invert); content.addWidget(btn_sharpen)
        content.addWidget(btn_blur); content.addWidget(btn_bright)
        layout.addWidget(group)
        
    def _create_colors_group(self, layout):
        """Nhóm bảng màu"""
        group, content = self._create_group_box("Màu sắc")
        # Sử dụng Widget bảng màu tùy chỉnh (ColorPaletteWidget)
        self.color_palette = ColorPaletteWidget()
        self.color_palette.color_selected.connect(self.parent_window.set_brush_color)
        self.color_palette.btn_color_dialog.clicked.connect(self.parent_window.action_choose_color)
        content.addWidget(self.color_palette)
        layout.addWidget(group)

    # -------------------------------------------------
    # CÁC HÀM TIỆN ÍCH (HELPER METHODS)
    # -------------------------------------------------

    def _create_group_box(self, title):
        """
        Tạo khung chứa cho một nhóm (Group Box).
        Cấu trúc:
          [ Layout chứa các nút (content_layout) ]
          [ Nhãn tên nhóm (title_label)          ]
        """
        group_frame = QFrame(); group_frame.setFrameShape(QFrame.Shape.NoFrame)
        group_main_layout = QVBoxLayout()
        group_main_layout.setContentsMargins(5, 5, 5, 5); group_main_layout.setSpacing(3)
        
        # Layout chứa nút
        content_layout = QHBoxLayout(); content_layout.setSpacing(2)
        group_main_layout.addLayout(content_layout)
        group_main_layout.addStretch() 
        
        # Nhãn tên nhóm ở dưới cùng
        title_label = QLabel(title); title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("font-size: 10px; color: gray;")
        group_main_layout.addWidget(title_label)
        
        group_frame.setLayout(group_main_layout)
        return group_frame, content_layout

    def _create_tool_button(self, text, callback_func, tooltip=""):
        """
        Tạo nút bấm công cụ chuẩn.
        - Text có xuống dòng (\n) để icon ở trên, chữ ở dưới.
        - Kết nối sự kiện click với hàm callback.
        """
        button = QToolButton(); button.setText(text)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon) # Icon trên, chữ dưới
        button.clicked.connect(callback_func); button.setFixedSize(50, 50) 
        if tooltip: button.setToolTip(tooltip)
        
        # CSS cho nút (Hover hiệu ứng sáng lên)
        button.setStyleSheet("""
            QToolButton { border: none; padding: 3px; font-size: 10px; }
            QToolButton:hover { background-color: #E0E0E0; border-radius: 4px; }
            QToolButton:pressed { background-color: #D0D0D0; }
        """)
        return button