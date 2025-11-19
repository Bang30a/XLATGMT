from PyQt6.QtWidgets import (
    QMainWindow, QLabel, QScrollArea, QWidget, QFileDialog, QColorDialog, 
    QStatusBar, QVBoxLayout, QDialog, QSlider, QMessageBox
)
from PyQt6.QtGui import QImage, QPixmap, QColor, QAction, QPalette, QCloseEvent
from PyQt6.QtCore import Qt, QRect 

# Import các thành phần tùy chỉnh
from components.canvas import Canvas
from components.dialogs import BrightnessContrastDialog, ResizeDialog, QualityDialog, NewCanvasDialog
from components.ribbon import Ribbon
from components.text_toolbar import TextFormatToolbar
from processors import core, filters

# =====================================================
# CLASS: CỬA SỔ CHÍNH (MAIN WINDOW)
# Trung tâm điều khiển của toàn bộ ứng dụng
# =====================================================
class PaintWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Untitled - Paint") 
        self.resize(1200, 800)
        
        # Khởi tạo vùng vẽ (Canvas)
        self.canvas = Canvas()
        
        # Các biến trạng thái của cửa sổ
        self.current_zoom = 1.0         # Mức zoom hiện tại (1.0 = 100%)
        self.current_selection = None   # Vùng đang chọn (QRect)
        self.clipboard_image = None     # Bộ nhớ tạm chứa ảnh Copy
        self.is_modified = False        # Cờ đánh dấu ảnh đã bị sửa đổi (để hỏi khi tắt)
        
        # --- KẾT NỐI TÍN HIỆU (SIGNALS) TỪ CANVAS ---
        # Khi Canvas gửi tín hiệu ra, Window sẽ bắt lấy và xử lý
        self.canvas.color_picked.connect(self.set_brush_color)      # Hút màu -> Cập nhật màu bút
        self.canvas.selection_made.connect(self.set_selection_rect) # Vẽ vùng chọn -> Lưu rect
        self.canvas.content_modified.connect(self.set_modified)     # Vẽ xong -> Đánh dấu đã sửa
        self.canvas.zoom_requested.connect(self.handle_zoom_click)  # Click kính lúp -> Zoom
        
        # --- KẾT NỐI TÍN HIỆU TEXT BOX ---
        # Xử lý riêng cho tính năng nhập văn bản
        self.canvas.text_box_created.connect(self.on_text_box_created)
        self.canvas.text_box_closed.connect(self.on_text_box_closed)
        # -----------------------
        
        self._init_ui()

    def _init_ui(self):
        """Thiết lập giao diện người dùng"""
        self.setCentralWidget(QWidget())
        
        # 1. Thanh Ribbon (Chứa nút bấm công cụ)
        self.ribbon = Ribbon(self) 
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.ribbon)
        
        # 2. Thanh công cụ Văn bản (Mặc định ẩn, chỉ hiện khi gõ chữ)
        self.text_toolbar = TextFormatToolbar(self)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.text_toolbar)
        self.insertToolBarBreak(self.text_toolbar) # Ngắt dòng để toolbar này nằm dưới Ribbon
        
        # 3. Canvas (Đặt trong ScrollArea để có thanh cuộn khi ảnh lớn)
        scroll_area = QScrollArea()
        scroll_area.setWidget(self.canvas)
        # Đặt nền màu xám tối cho vùng xung quanh tranh vẽ
        scroll_area.setBackgroundRole(QPalette.ColorRole.Dark)
        scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter) # Căn giữa tranh
        
        # 4. Status bar (Thanh trạng thái dưới cùng)
        self._create_status_bar() 
        
        # 5. Menu bar (File, Edit, View...)
        self._create_menu_bar()

        # Layout chính
        main_layout = QVBoxLayout(self.centralWidget())
        main_layout.setContentsMargins(0,0,0,0)
        main_layout.addWidget(scroll_area) 

    # ==========================================
    # XỬ LÝ THANH CÔNG CỤ TEXT (DYNAMIC TOOLBAR)
    # ==========================================
    def on_text_box_created(self, text_box):
        """Khi người dùng tạo/click vào hộp chữ: Hiện toolbar format"""
        self.text_toolbar.setVisible(True)
        
        # CỰC KỲ QUAN TRỌNG: Ngắt kết nối cũ trước khi nối mới
        # Lý do: Nếu không ngắt, một nút bấm sẽ kích hoạt sự kiện cho cả hộp cũ và hộp mới
        try: self.text_toolbar.font_family_changed.disconnect()
        except: pass
        try: self.text_toolbar.font_size_changed.disconnect()
        except: pass
        try: self.text_toolbar.bold_toggled.disconnect()
        except: pass
        try: self.text_toolbar.italic_toggled.disconnect()
        except: pass
        try: self.text_toolbar.underline_toggled.disconnect()
        except: pass
        try: self.text_toolbar.alignment_changed.disconnect()
        except: pass

        # Nối tín hiệu từ Toolbar vào hộp chữ đang active
        self.text_toolbar.font_family_changed.connect(text_box.set_font_family)
        self.text_toolbar.font_size_changed.connect(text_box.set_font_size)
        self.text_toolbar.bold_toggled.connect(text_box.set_bold)
        self.text_toolbar.italic_toggled.connect(text_box.set_italic)
        self.text_toolbar.underline_toggled.connect(text_box.set_underline)
        self.text_toolbar.alignment_changed.connect(text_box.set_alignment)
        
        # Cập nhật giao diện Toolbar khớp với định dạng hiện tại của chữ
        self.text_toolbar.set_state(text_box.text_edit.font(), text_box.text_edit.alignment())

    def on_text_box_closed(self):
        """Khi chốt đơn (finalize) hộp chữ: Ẩn toolbar"""
        self.text_toolbar.setVisible(False)

    # ==========================================
    # KHỞI TẠO MENU VÀ STATUS BAR
    # ==========================================
    def _create_status_bar(self):
        self.status_bar = self.statusBar()
        self.status_bar.setStyleSheet("background-color: #F0F0F0;")
        
        # Hiển thị kích thước ảnh
        self.lbl_canvas_size = QLabel(f" {self.canvas.image.width()} x {self.canvas.image.height()} px ")
        self.status_bar.addPermanentWidget(self.lbl_canvas_size)
        
        # Slider Zoom
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(0, 4) # 5 mức zoom
        self.zoom_slider.setValue(2)    # Mức giữa (100%)
        self.zoom_slider.setFixedWidth(150)
        self.zoom_slider.valueChanged.connect(self._slider_zoom_changed)
        self.status_bar.addPermanentWidget(self.zoom_slider)
        
        # Label hiển thị % Zoom
        self.lbl_zoom = QLabel(" 100% ")
        self.status_bar.addPermanentWidget(self.lbl_zoom)
        self.status_bar.showMessage("Sẵn sàng", 3000)
        
    def _create_menu_bar(self):
        menu_bar = self.menuBar()
        menu_bar.setStyleSheet("""
            QMenuBar { background-color: #F0F0F0; }
            QMenu { background-color: white; border: 1px solid #CACACA; }
            QMenu::item:selected { background-color: #E5F3FF; color: black; }
        """)
        
        # Menu File
        file_menu = menu_bar.addMenu("&Tệp (File)") 
        file_menu.addAction(QAction("Trang mới (New)", self, triggered=self.action_new))
        file_menu.addAction(QAction("Mở ảnh (Open)", self, triggered=self.action_open))
        file_menu.addAction(QAction("Lưu (Save)", self, triggered=self.action_save))
        file_menu.addSeparator()
        file_menu.addAction(QAction("Thoát (Exit)", self, triggered=self.close))
        
        # Menu Edit
        edit_menu = menu_bar.addMenu("&Chỉnh sửa (Edit)")
        undo_action = QAction("Hoàn tác (Undo)", self, triggered=self.action_undo)
        undo_action.setShortcut("Ctrl+Z")
        edit_menu.addAction(undo_action)
        
        redo_action = QAction("Làm lại (Redo)", self, triggered=self.action_redo)
        redo_action.setShortcut("Ctrl+Y")
        edit_menu.addAction(redo_action)
        edit_menu.addSeparator()
        
        cut_action = QAction("Cắt (Cut)", self, triggered=self.action_do_cut)
        cut_action.setShortcut("Ctrl+X")
        edit_menu.addAction(cut_action)
        
        copy_action = QAction("Sao chép (Copy)", self, triggered=self.action_do_copy)
        copy_action.setShortcut("Ctrl+C")
        edit_menu.addAction(copy_action)
        
        paste_action = QAction("Dán (Paste)", self, triggered=self.action_do_paste)
        paste_action.setShortcut("Ctrl+V")
        edit_menu.addAction(paste_action)
        
        # Menu View
        view_menu = menu_bar.addMenu("&Hiển thị (View)")
        view_menu.addAction(QAction("Phóng to (Zoom In)", self, triggered=lambda: self.handle_zoom_click(True)))
        view_menu.addAction(QAction("Thu nhỏ (Zoom Out)", self, triggered=lambda: self.handle_zoom_click(False)))
        view_menu.addAction(QAction("Đặt lại Zoom (100%)", self, triggered=lambda: self.set_zoom(1.0)))
        view_menu.addSeparator()
        self.status_bar_action = QAction("Thanh trạng thái", self, checkable=True, checked=True)
        self.status_bar_action.triggered.connect(lambda: self.statusBar().setVisible(self.status_bar_action.isChecked()))
        view_menu.addAction(self.status_bar_action)

    # ==========================================
    # QUẢN LÝ TRẠNG THÁI FILE
    # ==========================================
    def set_modified(self):
        """Đánh dấu ảnh đã bị sửa đổi"""
        if not self.is_modified:
            self.is_modified = True
            self.setWindowTitle("Untitled - Paint (*)") # Thêm dấu sao

    def maybe_save_changes(self):
        """Hỏi người dùng có muốn lưu không trước khi tạo mới/mở/thoát"""
        if not self.is_modified: return True 
        ret = QMessageBox.warning(self, "Chưa lưu thay đổi",
                                  "Tranh đã bị thay đổi.\nBạn có muốn lưu lại không?",
                                  QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
        if ret == QMessageBox.StandardButton.Save: return self.action_save() 
        elif ret == QMessageBox.StandardButton.Cancel: return False 
        else: return True # Discard
            
    def closeEvent(self, event: QCloseEvent):
        """Sự kiện khi bấm nút X đóng cửa sổ"""
        if self.maybe_save_changes(): event.accept()
        else: event.ignore()

    # ==========================================
    # LOGIC ZOOM (PHÓNG TO / THU NHỎ)
    # ==========================================
    def action_set_zoom_tool(self):
        self.canvas.set_tool("zoom")
        self.status_bar.showMessage("Đã chọn Kính lúp. Click Trái để Phóng to, Chuột Phải để Thu nhỏ.", 3000)

    def handle_zoom_click(self, is_zoom_in):
        """Xử lý logic tăng/giảm cấp độ zoom"""
        zoom_levels = [0.25, 0.5, 1.0, 2.0, 4.0] # Các mức zoom cố định
        
        # Tìm index của mức zoom hiện tại gần nhất
        try: current_idx = zoom_levels.index(self.current_zoom)
        except ValueError: current_idx = min(range(len(zoom_levels)), key=lambda i: abs(zoom_levels[i] - self.current_zoom))
        
        if is_zoom_in: new_idx = min(current_idx + 1, len(zoom_levels) - 1)
        else: new_idx = max(current_idx - 1, 0)
        
        self.set_zoom(new_idx)

    def set_zoom(self, zoom_level_or_index):
        """Thực hiện zoom ảnh hiển thị (không đổi kích thước ảnh gốc)"""
        zoom_levels = [0.25, 0.5, 1.0, 2.0, 4.0]
        
        # Xác định giá trị zoom cụ thể
        if isinstance(zoom_level_or_index, int): 
            self.current_zoom = zoom_levels[zoom_level_or_index]
            if self.sender() != self.zoom_slider: self.zoom_slider.setValue(zoom_level_or_index)
        else: 
            self.current_zoom = zoom_level_or_index
            if self.current_zoom in zoom_levels: self.zoom_slider.setValue(zoom_levels.index(self.current_zoom))
            
        # Tạo Pixmap tạm thời đã được scale để hiển thị lên QLabel
        original_size = self.canvas.image.size()
        new_w = int(original_size.width() * self.current_zoom)
        new_h = int(original_size.height() * self.current_zoom)
        
        scaled_pixmap = QPixmap.fromImage(self.canvas.image).scaled(
            new_w, new_h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)
            
        self.canvas.setPixmap(scaled_pixmap)
        self.canvas.setFixedSize(scaled_pixmap.size())
        self.lbl_zoom.setText(f" {int(self.current_zoom * 100)}% ")

    def _slider_zoom_changed(self, index):
        self.set_zoom(index)

    # ==========================================
    # CÁC ACTIONS TỪ RIBBON (CÔNG CỤ)
    # ==========================================
    def set_brush_color(self, color):
        self.canvas.brush_color = color
        self.status_bar.showMessage(f"Đã chọn màu: {color.name()}", 3000)

    def change_brush_size(self, value):
        self.canvas.brush_size = value
        # Đồng bộ hiển thị lên SpinBox ở Ribbon
        if hasattr(self, 'ribbon') and hasattr(self.ribbon, 'spin_size'):
            self.ribbon.spin_size.setValue(value)
    
    def action_new(self):
        """Tạo trang vẽ mới"""
        if not self.maybe_save_changes(): return
        dialog = NewCanvasDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # Ngắt kết nối modified để tránh báo lỗi khi đang reset
            try: self.canvas.content_modified.disconnect(self.set_modified)
            except: pass
            
            w, h = dialog.get_size()
            self.canvas.save_state_for_undo() 
            new_img = QImage(w, h, QImage.Format.Format_ARGB32)
            new_img.fill(QColor(Qt.GlobalColor.white)) 
            
            self.canvas.set_new_qimage(new_img)
            self.lbl_canvas_size.setText(f" {w} x {h} px ")
            self.set_zoom(1.0)
            self.current_selection = None
            self.is_modified = False
            self.setWindowTitle("Untitled - Paint")
            self.status_bar.showMessage(f"Đã tạo trang mới: {w} x {h}", 3000)
            
            # Nối lại tín hiệu
            self.canvas.content_modified.connect(self.set_modified)

    def action_open(self):
        """Mở file ảnh"""
        if not self.maybe_save_changes(): return
        path, _ = QFileDialog.getOpenFileName(self, "Mở ảnh", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if path:
            try: self.canvas.content_modified.disconnect(self.set_modified)
            except: pass
            
            self.canvas.save_state_for_undo()
            loaded_img = QImage(path)
            if not loaded_img.isNull():
                self.canvas.set_new_qimage(loaded_img)
                self.lbl_canvas_size.setText(f" {loaded_img.width()} x {loaded_img.height()} px ")
                self.set_zoom(1.0); self.current_selection = None
                self.is_modified = False 
                self.setWindowTitle(f"{path.split('/')[-1]} - Paint") 
                self.status_bar.showMessage("Đã mở file.", 3000)
            self.canvas.content_modified.connect(self.set_modified)
                
    def action_save(self):
        """Lưu file ảnh"""
        path, _ = QFileDialog.getSaveFileName(self, "Lưu ảnh", "", "JPEG (*.jpg *.jpeg);;PNG (*.png)")
        if not path: return False 
        
        success = False
        # Nếu lưu JPEG thì hỏi chất lượng
        if path.lower().endswith(('.jpg', '.jpeg')):
            dialog = QualityDialog(self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                quality = dialog.get_quality()
                success = self.canvas.image.save(path, "JPG", quality)
                if success: self.status_bar.showMessage(f"Đã lưu ảnh (CL: {quality}%)", 3000)
            else:
                self.status_bar.showMessage("Hủy lưu ảnh.", 2000); return False 
        else:
            # PNG hoặc định dạng khác
            success = self.canvas.image.save(path)
            if success: self.status_bar.showMessage("Đã lưu ảnh.", 3000)
            
        if success:
            self.is_modified = False
            self.setWindowTitle(f"{path.split('/')[-1]} - Paint")
            return True
        return False 

    def action_insert_image(self):
        """Chèn thêm ảnh (Paste) vào tranh hiện tại"""
        file_path, _ = QFileDialog.getOpenFileName(self, "Chèn ảnh", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            image_to_insert = QImage(file_path)
            if not image_to_insert.isNull():
                image_to_insert = image_to_insert.convertToFormat(QImage.Format.Format_ARGB32)
                self.canvas.start_paste_mode(image_to_insert)
                self.status_bar.showMessage("Đang chèn ảnh... Click để đặt vị trí.", 0)
            else: self.status_bar.showMessage("Lỗi: Không thể đọc file ảnh!", 3000)

    # --- Các action chọn công cụ ---
    def action_choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid(): self.set_brush_color(color)

    def action_set_pencil(self):
        self.canvas.set_tool("pencil")
        self.status_bar.showMessage("Đã chọn Pencil...", 3000)
        self.current_selection = None 
    def action_set_eraser(self):
        self.set_brush_color(QColor(Qt.GlobalColor.transparent)) # Tẩy là vẽ màu trong suốt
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
        
    # --- Xử lý Vùng chọn (Selection) ---
    def set_selection_rect(self, rect):
        self.current_selection = rect
        self.status_bar.showMessage(f"Đã chọn vùng: {rect.x()},{rect.y()} w:{rect.width()} h:{rect.height()}", 3000)
    def action_set_selection_tool(self):
        self.canvas.set_tool("selection")
        self.status_bar.showMessage("Đã chọn Selection...", 3000)

    # ==========================================
    # XỬ LÝ ẢNH (PROCESSORS)
    # Pattern chung: Canvas -> OpenCV -> Filter -> Canvas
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
            self.canvas.undo() # Hủy nếu người dùng cancel dialog
        self.current_selection = None

    def action_crop(self):
        """Cắt ảnh theo vùng chọn"""
        if self.current_selection is None:
            self.status_bar.showMessage("Lỗi: Bạn phải 'Chọn' ⬜ vùng cần cắt trước!", 3000); return
        
        self.canvas.save_state_for_undo()
        cv_img = self.canvas.get_opencv_img()
        rect = self.current_selection
        try:
            if rect.width() <= 0 or rect.height() <= 0:
                self.status_bar.showMessage("Lỗi: Vùng chọn không hợp lệ!", 3000); return
            
            if not hasattr(filters, 'crop_image'):
                 print("LỖI: processors/filters.py thiếu hàm 'crop_image'"); return
                 
            processed_img = filters.crop_image(cv_img, rect)
            self.canvas.set_opencv_img(processed_img)
            
            h, w = processed_img.shape[:2]
            self.lbl_canvas_size.setText(f" {w} x {h} px ")
            self.current_selection = None
            self.set_zoom(1.0)
            self.status_bar.showMessage("Đã cắt ảnh (Crop).", 3000)
        except Exception as e: 
            print(f"Lỗi khi crop: {e}")
            self.status_bar.showMessage("Lỗi khi cắt ảnh!", 3000)

    def action_placeholder(self):
        """Hàm dùng tạm cho tính năng chưa phát triển"""
        sender_text = "Unknown"
        if self.sender() and hasattr(self.sender(), 'text'): sender_text = self.sender().text()
        self.status_bar.showMessage(f"Chức năng '{sender_text}' chưa có. :3", 3000)
        self.current_selection = None 

    def action_brightness_contrast(self):
        self.canvas.save_state_for_undo()
        current_cv_img = self.canvas.get_opencv_img()
        
        if not hasattr(filters, 'adjust_brightness_contrast'):
             self.action_placeholder(); return
             
        dialog = BrightnessContrastDialog(self, current_cv_img)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            bright_val, contrast_val = dialog.get_values()
            processed_img = filters.adjust_brightness_contrast(current_cv_img, brightness=bright_val, contrast=contrast_val)
            self.canvas.set_opencv_img(processed_img)
        else: 
            self.canvas.undo(); print("Hủy bỏ thao tác Sáng/Tối.")
        self.current_selection = None

    def action_remove_bg(self):
        """Tách nền (GrabCut)"""
        if self.current_selection is None:
            self.status_bar.showMessage("Lỗi: Bạn phải 'Chọn' ⬜ một vùng bao quanh vật thể trước!", 5000); return
        
        if not hasattr(filters, 'grabcut_remove_background'):
             self.action_placeholder(); return
             
        self.canvas.save_state_for_undo()
        self.status_bar.showMessage("Đang tách nền (GrabCut)... Vui lòng chờ...", 0)
        
        # Cho phép UI cập nhật trước khi chạy tác vụ nặng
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

    # --- Các Action Bộ lọc ---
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
        """Hàm helper để áp dụng bộ lọc bất kỳ"""
        if filter_function is None or not callable(filter_function): return
        if not hasattr(filters, filter_function.__name__): self.action_placeholder(); return
        
        print(f"Đang xử lý bộ lọc: {filter_function.__name__}")
        cv_img = self.canvas.get_opencv_img()
        processed_cv_img = filter_function(cv_img)
        self.canvas.set_opencv_img(processed_cv_img)
        print("Xử lý xong!"); self.current_selection = None

    # ==========================================
    # EDIT (COPY / CUT / PASTE / UNDO)
    # ==========================================
    def action_do_copy(self):
        if self.current_selection is None: self.status_bar.showMessage("Lỗi: Chưa chọn vùng để Copy!", 3000); return
        # Copy vùng ảnh đã chọn vào biến tạm
        self.clipboard_image = self.canvas.image.copy(self.current_selection)
        self.status_bar.showMessage("Đã Copy!", 2000)

    def action_do_cut(self):
        if self.current_selection is None: self.status_bar.showMessage("Lỗi: Chưa chọn vùng để Cut!", 3000); return
        self.action_do_copy() # Copy trước
        
        self.canvas.save_state_for_undo()
        self.canvas.clear_selection(self.current_selection) # Xóa vùng đó trên Canvas
        self.current_selection = None
        self.status_bar.showMessage("Đã Cut!", 2000)

    def action_do_paste(self):
        # Ưu tiên paste từ bộ nhớ trong ứng dụng
        if self.clipboard_image is None:
            # Nếu không có, thử paste từ Clipboard của Windows/Mac
            if self.canvas.paste_from_system_clipboard():
                self.status_bar.showMessage("Đã dán từ Clipboard hệ thống.", 2000)
                return
            self.status_bar.showMessage("Lỗi: Bộ nhớ tạm rỗng!", 3000); return
            
        self.canvas.start_paste_mode(self.clipboard_image)
        self.status_bar.showMessage("Đang Dán... Click vào tranh để đặt ảnh.", 0)

    def action_undo(self):
        self.canvas.undo()
        self.status_bar.showMessage("Đã hoàn tác (Undo).", 2000)
        self.lbl_canvas_size.setText(f" {self.canvas.image.width()} x {self.canvas.image.height()} px ")

    def action_redo(self):
        self.canvas.redo()
        self.status_bar.showMessage("Đã làm lại (Redo).", 2000)
        self.lbl_canvas_size.setText(f" {self.canvas.image.width()} x {self.canvas.image.height()} px ")