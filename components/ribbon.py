from PyQt6.QtWidgets import (
    QToolBar, QFrame, QHBoxLayout, QVBoxLayout, QLabel, 
    QToolButton, QSpinBox, QMenu
)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt
from components.palette import ColorPaletteWidget

class Ribbon(QToolBar):
    def __init__(self, parent):
        super().__init__("Ribbon", parent)
        self.parent_window = parent 
        self.setMovable(False)
        self.setFloatable(False)
        self.setStyleSheet("QToolBar { background-color: #F0F0F0; border: none; padding: 5px; }")

        ribbon_frame = QFrame()
        ribbon_layout = QHBoxLayout(ribbon_frame)
        ribbon_layout.setContentsMargins(0, 0, 0, 0)
        ribbon_layout.setSpacing(10)

        self._create_selection_group(ribbon_layout)
        self._create_image_group(ribbon_layout)
        self._create_tools_group(ribbon_layout)
        self._create_brushes_group(ribbon_layout)
        self._create_shapes_group(ribbon_layout)
        self._create_filters_group(ribbon_layout) 
        # ---------------------
        self._create_colors_group(ribbon_layout)

        ribbon_layout.addStretch() 
        self.addWidget(ribbon_frame)


    def _create_selection_group(self, layout):
        group, content = self._create_group_box("Selection")
        btn_select_rect = self._create_tool_button("⬜\nSelect", 
            self.parent_window.action_set_selection_tool, tooltip="Rectangle Selection")
        content.addWidget(btn_select_rect)
        layout.addWidget(group)

    def _create_image_group(self, layout):
        """Nhóm này giờ chỉ còn Resize, Rotate, RemoveBG"""
        group, content = self._create_group_box("Image")
        btn_resize = self._create_tool_button("↔️\nResize", 
            self.parent_window.action_resize, tooltip="Resize Image")
        btn_rotate = self._create_tool_button("↪️\nRotate", 
            self.parent_window.action_rotate, tooltip="Rotate 90°")
        btn_rembg = self._create_tool_button("🎭\nRm BG", 
            self.parent_window.action_remove_bg, tooltip="Remove Background (GrabCut)")
        
        content.addWidget(btn_resize)
        content.addWidget(btn_rotate)
        content.addWidget(btn_rembg) 
        layout.addWidget(group)

    def _create_tools_group(self, layout):
        group, content = self._create_group_box("Tools")
        btn_pencil = self._create_tool_button("✏️\nPencil", 
            self.parent_window.action_set_pencil, tooltip="Pencil")
        btn_fill = self._create_tool_button("🏺\nFill", 
            self.parent_window.action_set_fill_tool, tooltip="Fill with color") 
        btn_text = self._create_tool_button("A\nText", 
            self.parent_window.action_set_text_tool, tooltip="Add text")
        btn_eraser = self._create_tool_button("🧽\nEraser", 
            self.parent_window.action_set_eraser, tooltip="Eraser")
        btn_picker = self._create_tool_button("💧\nPicker", 
            self.parent_window.action_set_picker_tool, tooltip="Color picker")
        btn_zoom = self._create_tool_button("🔍\nZoom", 
            self.parent_window.action_set_zoom_tool, tooltip="Magnifier Tool")
        
        content.addWidget(btn_pencil); content.addWidget(btn_fill); content.addWidget(btn_text)
        content.addWidget(btn_eraser); content.addWidget(btn_picker); content.addWidget(btn_zoom)
        layout.addWidget(group)

    def _create_brushes_group(self, layout):
        group, content = self._create_group_box("Brushes")
        btn_brushes = QToolButton()
        btn_brushes.setText("🖌️\nBrushes")
        btn_brushes.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_brushes.setFixedSize(60, 50)
        btn_brushes.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        brush_menu = QMenu(self.parent_window)
        brush_menu.addAction(QAction("Simple Brush", self.parent_window, 
            triggered=lambda: self.parent_window.change_brush_size(3)))
        brush_menu.addAction(QAction("Medium Brush", self.parent_window, 
            triggered=lambda: self.parent_window.change_brush_size(8)))
        brush_menu.addAction(QAction("Large Brush", self.parent_window, 
            triggered=lambda: self.parent_window.change_brush_size(15)))
        btn_brushes.setMenu(brush_menu)
        content.addWidget(btn_brushes)
        self.spin_size = QSpinBox()
        self.spin_size.setRange(1, 100); self.spin_size.setValue(3)
        self.spin_size.valueChanged.connect(self.parent_window.change_brush_size)
        content.addWidget(self.spin_size)
        layout.addWidget(group)

    def _create_shapes_group(self, layout):
        # ... (Hàm này giữ nguyên) ...
        group, content = self._create_group_box("Shapes")
        btn_shapes = QToolButton()
        btn_shapes.setText("Shapes")
        btn_shapes.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_shapes.setFixedSize(60, 50)
        btn_shapes.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        shape_menu = QMenu(self.parent_window)
        shape_menu.addAction(QAction("⬜ Rectangle", self.parent_window, triggered=self.parent_window.action_set_shape_rect))
        shape_menu.addAction(QAction("⎯ Line", self.parent_window, triggered=self.parent_window.action_set_shape_line))
        shape_menu.addAction(QAction("⚪ Circle", self.parent_window, triggered=self.parent_window.action_set_shape_circle))
        shape_menu.addAction(QAction("△ Triangle", self.parent_window, triggered=self.parent_window.action_set_shape_triangle))
        btn_shapes.setMenu(shape_menu)
        content.addWidget(btn_shapes)
        layout.addWidget(group)
        
    def _create_colors_group(self, layout):
        group, content = self._create_group_box("Colors")
        self.color_palette = ColorPaletteWidget()
        self.color_palette.color_selected.connect(self.parent_window.set_brush_color)
        self.color_palette.btn_color_dialog.clicked.connect(self.parent_window.action_choose_color)
        content.addWidget(self.color_palette)
        layout.addWidget(group)

    def _create_filters_group(self, layout):
        """Tạo nhóm Bộ lọc (Filters)"""
        group, content = self._create_group_box("Filters")
        
        btn_gray = self._create_tool_button("⚫\nĐen trắng", 
            self.parent_window.action_filter_grayscale, tooltip="Grayscale")
            
        btn_invert = self._create_tool_button("🎨\nÂm bản", 
            self.parent_window.action_filter_invert, tooltip="Invert Colors")
            
        btn_sharpen = self._create_tool_button("✨\nSắc nét", 
            self.parent_window.action_filter_sharpen, tooltip="Sharpen")
            
        btn_blur = self._create_tool_button("💧\nLàm mờ", 
            self.parent_window.action_filter_blur, tooltip="Blur")
            
        btn_bright = self._create_tool_button("💡\nSáng/Tối", 
            self.parent_window.action_brightness_contrast, tooltip="Brightness/Contrast")
        
        content.addWidget(btn_gray)
        content.addWidget(btn_invert)
        content.addWidget(btn_sharpen)
        content.addWidget(btn_blur)
        content.addWidget(btn_bright)
        layout.addWidget(group)
    # -----------------------

    def _create_group_box(self, title):
        group_frame = QFrame(); group_frame.setFrameShape(QFrame.Shape.NoFrame)
        group_main_layout = QVBoxLayout()
        group_main_layout.setContentsMargins(5, 5, 5, 5); group_main_layout.setSpacing(3)
        content_layout = QHBoxLayout(); content_layout.setSpacing(2)
        group_main_layout.addLayout(content_layout)
        group_main_layout.addStretch() 
        title_label = QLabel(title); title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("font-size: 10px; color: gray;")
        group_main_layout.addWidget(title_label)
        group_frame.setLayout(group_main_layout)
        return group_frame, content_layout

    def _create_tool_button(self, text, callback_func, tooltip=""):
        button = QToolButton(); button.setText(text)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        button.clicked.connect(callback_func); button.setFixedSize(50, 50) 
        if tooltip: button.setToolTip(tooltip)
        button.setStyleSheet("""
            QToolButton { border: none; padding: 3px; font-size: 10px; }
            QToolButton:hover { background-color: #E0E0E0; border-radius: 4px; }
            QToolButton:pressed { background-color: #D0D0D0; }
        """)
        return button