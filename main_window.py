from PyQt6.QtWidgets import (
    QMainWindow, QLabel, QScrollArea, QWidget, QFileDialog, QColorDialog, 
    QStatusBar, QVBoxLayout, QDialog, QSlider
)
from PyQt6.QtGui import QImage, QPixmap, QColor, QAction, QPalette
from PyQt6.QtCore import Qt, QRect 

from components.canvas import Canvas
from components.dialogs import BrightnessContrastDialog, ResizeDialog
from components.ribbon import Ribbon
from processors import core, filters

class PaintWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Untitled - Paint") 
        self.resize(1200, 800)
        self.canvas = Canvas()
        self.current_zoom = 1.0
        self.current_selection = None
        self.clipboard_image = None
        # ------------------------------------
        
        self.canvas.color_picked.connect(self.set_brush_color)
        self.canvas.zoom_requested.connect(self.handle_zoom_click)
        self.canvas.selection_made.connect(self.set_selection_rect)
        
        self._init_ui()

    def _init_ui(self):
        self.setCentralWidget(QWidget())
        self._create_status_bar() 
        self._create_menu_bar() 
        self.ribbon = Ribbon(self) 
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.ribbon)
        scroll_area = QScrollArea()
        scroll_area.setWidget(self.canvas)
        scroll_area.setBackgroundRole(QPalette.ColorRole.Dark)
        scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter) 
        main_layout = QVBoxLayout(self.centralWidget())
        main_layout.setContentsMargins(0,0,0,0)
        main_layout.addWidget(scroll_area) 
        
    def _create_status_bar(self):
        self.status_bar = self.statusBar()
        self.status_bar.setStyleSheet("background-color: #F0F0F0;")
        self.lbl_canvas_size = QLabel(f" {self.canvas.image.width()} x {self.canvas.image.height()} px ")
        self.status_bar.addPermanentWidget(self.lbl_canvas_size)
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(0, 4) 
        self.zoom_slider.setValue(2) 
        self.zoom_slider.setFixedWidth(150)
        self.zoom_slider.valueChanged.connect(self._slider_zoom_changed)
        self.status_bar.addPermanentWidget(self.zoom_slider)
        self.lbl_zoom = QLabel(" 100% ")
        self.status_bar.addPermanentWidget(self.lbl_zoom)
        self.status_bar.showMessage("Ready", 3000)
        
    def _create_menu_bar(self):
        menu_bar = self.menuBar()
        menu_bar.setStyleSheet("""
            QMenuBar { background-color: #F0F0F0; }
            QMenu { background-color: white; border: 1px solid #CACACA; }
            QMenu::item:selected { background-color: #E5F3FF; color: black; }
        """)
        file_menu = menu_bar.addMenu("&File") 
        file_menu.addAction(QAction("📄 New", self, triggered=self.action_new))
        file_menu.addAction(QAction("📂 Open", self, triggered=self.action_open))
        file_menu.addAction(QAction("💾 Save", self, triggered=self.action_save))
        file_menu.addSeparator()
        file_menu.addAction(QAction("❌ Exit", self, triggered=self.close))
        
        edit_menu = menu_bar.addMenu("&Edit")
        undo_action = QAction("↩️ Undo", self, triggered=self.action_undo)
        undo_action.setShortcut("Ctrl+Z")
        edit_menu.addAction(undo_action)
        redo_action = QAction("↪️ Redo", self, triggered=self.action_redo)
        redo_action.setShortcut("Ctrl+Y")
        edit_menu.addAction(redo_action)
        edit_menu.addSeparator()
        
        cut_action = QAction("✂️ Cut", self, triggered=self.action_do_cut)
        cut_action.setShortcut("Ctrl+X")
        edit_menu.addAction(cut_action)
        
        copy_action = QAction("📋 Copy", self, triggered=self.action_do_copy)
        copy_action.setShortcut("Ctrl+C")
        edit_menu.addAction(copy_action)
        
        paste_action = QAction("📋 Paste", self, triggered=self.action_do_paste)
        paste_action.setShortcut("Ctrl+V")
        edit_menu.addAction(paste_action)
        # ----------------------------
        
        view_menu = menu_bar.addMenu("&View")
        view_menu.addAction(QAction("Zoom In", self, triggered=lambda: self.handle_zoom_click(True)))
        view_menu.addAction(QAction("Zoom Out", self, triggered=lambda: self.handle_zoom_click(False)))
        view_menu.addAction(QAction("Reset Zoom (100%)", self, triggered=lambda: self.set_zoom(1.0)))
        view_menu.addSeparator()
        self.status_bar_action = QAction("Status Bar", self, checkable=True, checked=True)
        self.status_bar_action.triggered.connect(lambda: self.statusBar().setVisible(self.status_bar_action.isChecked()))
        view_menu.addAction(self.status_bar_action)

    # ==========================================
    # LOGIC ZOOM
    # ==========================================
    def action_set_zoom_tool(self):
        self.canvas.set_tool("zoom")
        self.status_bar.showMessage("Đã chọn Kính lúp...", 3000)
    def handle_zoom_click(self, is_zoom_in):
        zoom_levels = [0.25, 0.5, 1.0, 2.0, 4.0]
        try: current_idx = zoom_levels.index(self.current_zoom)
        except ValueError: current_idx = min(range(len(zoom_levels)), key=lambda i: abs(zoom_levels[i] - self.current_zoom))
        if is_zoom_in: new_idx = min(current_idx + 1, len(zoom_levels) - 1)
        else: new_idx = max(current_idx - 1, 0)
        self.set_zoom(new_idx)
    def set_zoom(self, zoom_level_or_index):
        zoom_levels = [0.25, 0.5, 1.0, 2.0, 4.0]
        if isinstance(zoom_level_or_index, int): 
            self.current_zoom = zoom_levels[zoom_level_or_index]
            if self.sender() != self.zoom_slider: self.zoom_slider.setValue(zoom_level_or_index)
        else: 
            self.current_zoom = zoom_level_or_index
            if self.current_zoom in zoom_levels: self.zoom_slider.setValue(zoom_levels.index(self.current_zoom))
        print(f"Zoom set to: {self.current_zoom}")
        original_size = self.canvas.image.size()
        new_w = int(original_size.width() * self.current_zoom); new_h = int(original_size.height() * self.current_zoom)
        scaled_pixmap = QPixmap.fromImage(self.canvas.image).scaled(
            new_w, new_h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)
        self.canvas.setPixmap(scaled_pixmap)
        self.canvas.setFixedSize(scaled_pixmap.size())
        self.lbl_zoom.setText(f" {int(self.current_zoom * 100)}% ")
    def _slider_zoom_changed(self, index):
        self.set_zoom(index)

    # ==========================================
    # HÀM MỚI CHO UNDO/REDO
    # ==========================================
    def action_undo(self):
        self.canvas.undo()
        self.status_bar.showMessage("Đã hoàn tác (Undo).", 2000)
        self.lbl_canvas_size.setText(f" {self.canvas.image.width()} x {self.canvas.image.height()} px ")
    def action_redo(self):
        self.canvas.redo()
        self.status_bar.showMessage("Đã làm lại (Redo).", 2000)
        self.lbl_canvas_size.setText(f" {self.canvas.image.width()} x {self.canvas.image.height()} px ")
    # ==========================================
    # HÀM MỚI TOANH CHO CLIPBOARD
    # ==========================================
    def action_do_copy(self):
        """Sao chép vùng đã chọn vào bộ nhớ tạm"""
        if self.current_selection is None:
            self.status_bar.showMessage("Lỗi: Chưa chọn vùng để Copy!", 3000)
            return
            
        self.clipboard_image = self.canvas.image.copy(self.current_selection)
        self.status_bar.showMessage("Đã Copy!", 2000)

    def action_do_cut(self):
        """Cắt vùng đã chọn"""
        if self.current_selection is None:
            self.status_bar.showMessage("Lỗi: Chưa chọn vùng để Cut!", 3000)
            return
            
        self.action_do_copy()
        
        self.canvas.save_state_for_undo()
        
        self.canvas.clear_selection(self.current_selection)
        
        self.current_selection = None
        self.status_bar.showMessage("Đã Cut!", 2000)

    def action_do_paste(self):
        """Kích hoạt chế độ Dán"""
        if self.clipboard_image is None:
            self.status_bar.showMessage("Lỗi: Bộ nhớ tạm (Clipboard) rỗng!", 3000)
            return
            
        self.canvas.start_paste_mode(self.clipboard_image)
        self.status_bar.showMessage("Đang Dán... Click vào tranh để đặt ảnh.", 0)

    # ==========================================
    # CÁC HÀM CÔNG CỤ (SỬA LẠI ĐỂ GỌI UNDO)
    # ==========================================
    def set_brush_color(self, color):
        self.canvas.brush_color = color
        self.status_bar.showMessage(f"Đã chọn màu: {color.name()}", 3000)
        
    def change_brush_size(self, value):
        self.canvas.brush_size = value
        if hasattr(self, 'ribbon') and hasattr(self.ribbon, 'spin_size'):
            self.ribbon.spin_size.setValue(value)
    
    def action_new(self):
        self.canvas.save_state_for_undo()
        new_img = QImage(794, 1123, QImage.Format.Format_ARGB32)
        new_img.fill(QColor(Qt.GlobalColor.white)) 
        self.canvas.set_new_qimage(new_img)
        self.lbl_canvas_size.setText(f" {new_img.width()} x {new_img.height()} px ")
        self.set_zoom(1.0); self.current_selection = None
        
    def action_open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Mở ảnh", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if path:
            self.canvas.save_state_for_undo()
            loaded_img = QImage(path)
            if not loaded_img.isNull():
                self.canvas.set_new_qimage(loaded_img)
                self.lbl_canvas_size.setText(f" {loaded_img.width()} x {loaded_img.height()} px ")
                self.set_zoom(1.0); self.current_selection = None
                
    def action_save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Lưu ảnh", "", "PNG (*.png);;JPEG (*.jpg)")
        if path:
            self.canvas.image.save(path)
    
    def action_choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid(): self.set_brush_color(color)
        
    def action_set_pencil(self):
        self.canvas.set_tool("pencil")
        self.status_bar.showMessage("Đã chọn Pencil...", 3000)
        self.current_selection = None 
        
    def action_set_eraser(self):
        self.set_brush_color(QColor(Qt.GlobalColor.transparent)) 
        self.canvas.set_tool("eraser")
        self.status_bar.showMessage("Đã chọn Eraser...", 3000)
        self.current_selection = None 
        
    def action_set_fill_tool(self):
        self.canvas.set_tool("fill")
        self.status_bar.showMessage("Đã chọn Fill...", 3000)
        self.current_selection = None 
        
    def action_set_shape_rect(self):
        self.canvas.set_tool("shape_rect")
        self.status_bar.showMessage("Đã chọn Rectangle...", 3000)
        self.current_selection = None 
        
    def action_set_shape_line(self):
        self.canvas.set_tool("shape_line")
        self.status_bar.showMessage("Đã chọn Line...", 3000)
        self.current_selection = None 
        
    def action_set_shape_circle(self):
        self.canvas.set_tool("shape_circle")
        self.status_bar.showMessage("Đã chọn Circle...", 3000)
        self.current_selection = None 
        
    def action_set_shape_triangle(self):
        self.canvas.set_tool("shape_triangle")
        self.status_bar.showMessage("Đã chọn Triangle...", 3000)
        self.current_selection = None 
        
    def action_set_text_tool(self):
        self.canvas.set_tool("text")
        self.status_bar.showMessage("Đã chọn Text...", 3000)
        self.current_selection = None 
        
    def action_set_picker_tool(self):
        self.canvas.set_tool("picker")
        self.status_bar.showMessage("Đã chọn Color Picker...", 3000)
        
    def set_selection_rect(self, rect):
        self.current_selection = rect
        self.status_bar.showMessage(f"Đã chọn vùng: {rect.x()},{rect.y()} w:{rect.width()} h:{rect.height()}", 3000)
        
    def action_set_selection_tool(self):
        self.canvas.set_tool("selection")
        self.status_bar.showMessage("Đã chọn Selection...", 3000)

    # ==========================================
    # LOGIC GỌI THUẬT TOÁN (SỬA LẠI ĐỂ GỌI UNDO)
    # ==========================================
    def action_rotate(self):
        self.canvas.save_state_for_undo()
        self.apply_filter(filters.rotate_90)
        self.status_bar.showMessage("Đã xoay ảnh 90 độ.", 2000)
        
    def action_resize(self):
        self.canvas.save_state_for_undo()
        cv_img = self.canvas.get_opencv_img()
        h, w = cv_img.shape[:2]
        dialog = ResizeDialog(self, w, h)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_w, new_h = dialog.get_values()
            processed_img = filters.resize_image(cv_img, new_w, new_h)
            self.canvas.set_opencv_img(processed_img)
            self.lbl_canvas_size.setText(f" {new_w} x {new_h} px ")
            self.set_zoom(1.0)
        else:
            self.canvas.undo() 
        self.current_selection = None
        
    def action_placeholder(self):
        sender_text = "Unknown"
        if self.sender() and hasattr(self.sender(), 'text'): sender_text = self.sender().text()
        print(f"Chức năng '{sender_text}' chưa được lập trình. :3")
        self.status_bar.showMessage(f"Chức năng '{sender_text}' chưa có. :3", 3000)
        self.current_selection = None 
        
    def action_brightness_contrast(self):
        self.canvas.save_state_for_undo()
        current_cv_img = self.canvas.get_opencv_img()
        if not hasattr(filters, 'adjust_brightness_contrast'):
             print("LỖI: processors/filters.py thiếu hàm 'adjust_brightness_contrast'")
             self.action_placeholder(); return
        dialog = BrightnessContrastDialog(self, current_cv_img)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            bright_val, contrast_val = dialog.get_values()
            processed_img = filters.adjust_brightness_contrast(..., contrast=contrast_val, brightness=bright_val)
            self.canvas.set_opencv_img(processed_img)
        else:
            print("Hủy bỏ thao tác Sáng/Tối.")
            self.canvas.undo() 
        self.current_selection = None
        
    def action_remove_bg(self):
        if self.current_selection is None:
            self.status_bar.showMessage("Lỗi: Bạn phải 'Chọn' ⬜ một vùng bao quanh vật thể trước!", 5000)
            return
        if not hasattr(filters, 'grabcut_remove_background'):
             print("LỖI: processors/filters.py thiếu hàm 'grabcut_remove_background'")
             self.action_placeholder(); return
        self.canvas.save_state_for_undo()
        self.status_bar.showMessage("Đang tách nền (GrabCut)... Vui lòng chờ...", 0)
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents() 
        cv_img = self.canvas.get_opencv_img()
        rect = self.current_selection
        try:
            processed_img = filters.grabcut_remove_background(cv_img, rect)
            self.canvas.set_opencv_img(processed_img)
            self.status_bar.showMessage("Đã tách nền xong!", 3000)
        except Exception as e:
            print(f"Lỗi khi chạy grabcut: {e}")
            self.status_bar.showMessage("Tách nền thất bại!", 5000)
            self.canvas.undo() 
        self.current_selection = None

    def action_filter_grayscale(self):
        self.canvas.save_state_for_undo() 
        self.apply_filter(filters.apply_grayscale)
        self.status_bar.showMessage("Đã áp dụng bộ lọc Đen trắng.", 2000)

    def action_filter_invert(self):
        self.canvas.save_state_for_undo()
        self.apply_filter(filters.invert_colors)
        self.status_bar.showMessage("Đã áp dụng bộ lọc Âm bản.", 2000)

    def action_filter_sharpen(self):
        self.canvas.save_state_for_undo()
        self.apply_filter(filters.sharpen_image)
        self.status_bar.showMessage("Đã áp dụng bộ lọc Sắc nét.", 2000)
        
    def action_filter_blur(self):
        self.canvas.save_state_for_undo()
        self.apply_filter(filters.apply_blur)
        self.status_bar.showMessage("Đã áp dụng bộ lọc Làm mờ.", 2000)
    
    def apply_filter(self, filter_function):
        if filter_function is None or not callable(filter_function):
            print(f"Lỗi: {filter_function} không phải là một hàm hợp lệ.")
            return
        if not hasattr(filters, filter_function.__name__):
            print(f"LỖI: processors/filters.py thiếu hàm '{filter_function.__name__}'")
            self.action_placeholder()
            return
        print(f"Đang xử lý bộ lọc: {filter_function.__name__}")
        cv_img = self.canvas.get_opencv_img()
        processed_cv_img = filter_function(cv_img)
        self.canvas.set_opencv_img(processed_cv_img)
        print("Xử lý xong!")
        self.current_selection = None