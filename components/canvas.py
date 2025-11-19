import cv2
import numpy as np
from PyQt6.QtWidgets import QLabel, QTextEdit, QApplication, QSizeGrip, QFrame, QVBoxLayout, QGraphicsDropShadowEffect
from PyQt6.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QFont, QTextCursor, QTextCharFormat, QCursor, QTextDocument
from PyQt6.QtCore import Qt, QPoint, QRect, pyqtSignal, QSize, QRectF

from processors import core

# =====================================================
# CLASS MỚI: ĐƯỜNG THẲNG (FLOATING LINE)
# Mục đích: Tạo ra một widget trong suốt đè lên Canvas để người dùng
# có thể chỉnh sửa 2 đầu mút (P1, P2) trước khi "đóng dấu" xuống ảnh thật.
# =====================================================
class FloatingLine(QFrame):
    def __init__(self, parent, p1, p2, pen_color, pen_size):
        super().__init__(parent)
        self.parent_canvas = parent
        # Lưu tọa độ thực tế trên Canvas (Tọa độ toàn cục so với hình ảnh)
        self.p1 = p1 
        self.p2 = p2 
        self.pen_color = pen_color
        self.pen_size = pen_size
        
        # Bật theo dõi chuột để đổi icon con trỏ khi hover
        self.setMouseTracking(True)
        self.setStyleSheet("background: transparent;") # Nền trong suốt
        
        self.handle_size = 8      # Kích thước ô vuông ở 2 đầu mút
        self.margin = 15          # Lề rộng hơn chút để dễ bắt chuột vào đường thẳng
        
        self.hover_state = None   # Trạng thái chuột: 'p1' (đầu 1), 'p2' (đầu 2), 'move' (thân), hoặc None
        self.is_dragging = False  # Cờ đang kéo thả
        self.start_mouse_pos = QPoint()
        self.start_p1 = QPoint()
        self.start_p2 = QPoint()
        
        # Tính toán kích thước khung widget bao quanh đường thẳng
        self.update_geometry_bounds()
        self.show()

    def update_geometry_bounds(self):
        """Tính toán hình chữ nhật bao quanh 2 điểm P1, P2 để setGeometry cho widget"""
        x_min = min(self.p1.x(), self.p2.x())
        y_min = min(self.p1.y(), self.p2.y())
        x_max = max(self.p1.x(), self.p2.x())
        y_max = max(self.p1.y(), self.p2.y())
        
        # Widget sẽ bao trùm 2 điểm + margin an toàn
        rect = QRect(x_min - self.margin, y_min - self.margin, 
                     (x_max - x_min) + 2*self.margin, (y_max - y_min) + 2*self.margin)
        self.setGeometry(rect)
        self.update() # Vẽ lại

    def get_local_points(self):
        """Chuyển đổi tọa độ từ Canvas (Global) sang tọa độ cục bộ của Widget để vẽ"""
        top_left = self.geometry().topLeft()
        local_p1 = self.p1 - top_left
        local_p2 = self.p2 - top_left
        return local_p1, local_p2

    def is_hovering_handle(self, mouse_pos, handle_center):
        """Kiểm tra chuột có chạm vào handle (điểm mút) không"""
        # Dùng khoảng cách Manhattan cho nhanh
        return (mouse_pos - handle_center).manhattanLength() <= self.handle_size

    def get_hover_state(self, pos):
        """Xác định chuột đang nằm ở đâu: đầu P1, đầu P2 hay thân đường thẳng"""
        l_p1, l_p2 = self.get_local_points()
        
        if self.is_hovering_handle(pos, l_p1): return 'p1'
        if self.is_hovering_handle(pos, l_p2): return 'p2'
        
        # Nếu không chạm handle mà nằm trong vùng widget (đã tính toán sát đường thẳng)
        # thì coi như chạm vào thân đường thẳng để di chuyển
        return 'move'

    def paintEvent(self, event):
        """Vẽ đường thẳng và 2 đầu mút lên Widget"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        l_p1, l_p2 = self.get_local_points()
        
        # 1. Vẽ đường thẳng chính
        pen = QPen(self.pen_color, self.pen_size, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(l_p1, l_p2)
        
        # 2. Vẽ Handle (2 ô vuông ở đầu mút để người dùng nắm kéo)
        painter.setPen(Qt.GlobalColor.black)
        painter.setBrush(Qt.GlobalColor.white)
        hs = self.handle_size
        
        # Handle P1
        painter.drawRect(l_p1.x() - hs//2, l_p1.y() - hs//2, hs, hs)
        # Handle P2
        painter.drawRect(l_p2.x() - hs//2, l_p2.y() - hs//2, hs, hs)
        
        # Vẽ khung nét đứt mờ (tùy chọn để debug vùng chọn)
        pen_dash = QPen(Qt.GlobalColor.gray, 1, Qt.PenStyle.DashLine)
        painter.setPen(pen_dash)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        # painter.drawRect(self.rect().adjusted(0,0,-1,-1)) 

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            state = self.get_hover_state(event.pos())
            if state:
                self.hover_state = state
                self.is_dragging = True
                # Lưu vị trí bắt đầu để tính delta khi di chuyển
                self.start_mouse_pos = event.globalPosition().toPoint()
                self.start_p1 = self.p1
                self.start_p2 = self.p2
                event.accept()
            else:
                event.ignore()

    def mouseMoveEvent(self, event):
        state = self.get_hover_state(event.pos())
        
        # Đổi hình con trỏ chuột tùy theo vị trí
        if state in ['p1', 'p2']:
            self.setCursor(Qt.CursorShape.CrossCursor) # Hình dấu cộng để chỉnh điểm
        elif state == 'move':
            self.setCursor(Qt.CursorShape.SizeAllCursor) # Hình mũi tên 4 chiều để di chuyển
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

        if self.is_dragging:
            # Tính khoảng dịch chuyển
            delta = event.globalPosition().toPoint() - self.start_mouse_pos
            
            if self.hover_state == 'move':
                # Di chuyển cả đường thẳng (cộng delta vào cả 2 điểm)
                self.p1 = self.start_p1 + delta
                self.p2 = self.start_p2 + delta
            elif self.hover_state == 'p1':
                # Chỉ di chuyển đầu P1
                self.p1 = self.start_p1 + delta
            elif self.hover_state == 'p2':
                # Chỉ di chuyển đầu P2
                self.p2 = self.start_p2 + delta
            
            # Cập nhật lại kích thước widget theo vị trí mới
            self.update_geometry_bounds()
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_dragging = False
        self.hover_state = None
        event.accept()

    def get_line_data(self):
        """Trả về dữ liệu để Canvas vẽ chính thức lên ảnh"""
        return {
            "type": "shape_line",
            "p1": self.p1,
            "p2": self.p2,
            "pen_color": self.pen_color,
            "pen_size": self.pen_size
        }


# =====================================================
# BASE CLASS: LỚP CƠ SỞ CHO CÁC KHUNG KÉO THẢ (CŨ)
# Mục đích: Xử lý logic resize 8 hướng (trên, dưới, trái, phải, 4 góc)
# Dùng chung cho Text box và Shape box (trừ Line)
# =====================================================
class ResizableWidget(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_canvas = parent
        self.setMouseTracking(True)
        self.setStyleSheet("background: transparent;")
        
        self.margin = 8 # Khoảng cách viền để vẽ handle resize
        
        self.is_moving = False
        self.is_resizing = False
        self.resize_edge = None # Lưu cạnh đang được kéo (ví dụ: 'top_left')
        self.start_mouse_pos = QPoint()
        self.start_geometry = QRect()

    def paint_handles(self, painter, w, h):
        """Vẽ khung nét đứt và 8 điểm resize xung quanh"""
        m = self.margin
        pen = QPen(Qt.GlobalColor.black, 1, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(m, m, w - 2*m, h - 2*m)
        
        handle_size = 6
        painter.setPen(Qt.GlobalColor.black)
        painter.setBrush(Qt.GlobalColor.white)
        
        # Tọa độ 8 điểm resize
        points = [
            (m, m), (w//2, m), (w-m, m),         # Hàng trên
            (m, h//2), (w-m, h//2),              # Hàng giữa
            (m, h-m), (w//2, h-m), (w-m, h-m)    # Hàng dưới
        ]
        for x, y in points:
            painter.drawRect(x - handle_size//2, y - handle_size//2, handle_size, handle_size)

    def get_resize_edge(self, pos):
        """Xác định xem chuột đang nằm ở cạnh/góc nào để resize"""
        w, h = self.width(), self.height()
        m = self.margin
        s = 8 # Vùng nhạy cảm để bắt chuột
        if pos.x() < m+s and pos.y() < m+s: return 'top_left'
        if pos.x() > w-m-s and pos.y() < m+s: return 'top_right'
        if pos.x() < m+s and pos.y() > h-m-s: return 'bottom_left'
        if pos.x() > w-m-s and pos.y() > h-m-s: return 'bottom_right'
        if pos.y() < m+s: return 'top'
        if pos.y() > h-m-s: return 'bottom'
        if pos.x() < m+s: return 'left'
        if pos.x() > w-m-s: return 'right'
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            edge = self.get_resize_edge(event.pos())
            if edge:
                self.is_resizing = True
                self.resize_edge = edge
            else:
                # Nếu không chạm cạnh thì là di chuyển
                self.is_moving = True
            self.start_mouse_pos = event.globalPosition().toPoint()
            self.start_geometry = self.geometry()
            event.accept()

    def mouseMoveEvent(self, event):
        # Cập nhật hình con trỏ chuột
        edge = self.get_resize_edge(event.pos())
        if edge in ['top_left', 'bottom_right']: self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif edge in ['top_right', 'bottom_left']: self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif edge in ['top', 'bottom']: self.setCursor(Qt.CursorShape.SizeVerCursor)
        elif edge in ['left', 'right']: self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif self.rect().contains(event.pos()): self.setCursor(Qt.CursorShape.SizeAllCursor)
        else: self.setCursor(Qt.CursorShape.ArrowCursor)

        if self.is_resizing or self.is_moving:
            delta = event.globalPosition().toPoint() - self.start_mouse_pos
            geom = self.start_geometry
            
            if self.is_moving:
                self.move(geom.topLeft() + delta)
            elif self.is_resizing:
                # Tính toán lại geometry dựa trên việc kéo cạnh nào
                x, y, w, h = geom.x(), geom.y(), geom.width(), geom.height()
                if 'right' in self.resize_edge: w += delta.x()
                if 'left' in self.resize_edge: x += delta.x(); w -= delta.x()
                if 'bottom' in self.resize_edge: h += delta.y()
                if 'top' in self.resize_edge: y += delta.y(); h -= delta.y()
                
                # Giới hạn kích thước tối thiểu
                if w < 20: w = 20
                if h < 20: h = 20
                self.setGeometry(x, y, w, h)
                self.on_resize() # Gọi hàm hook (nếu class con cần xử lý thêm)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_moving = False; self.is_resizing = False; self.resize_edge = None
        event.accept()
    
    def on_resize(self): pass # Hàm ảo để override

# =====================================================
# CLASS: HỘP VĂN BẢN (FloatingTextEdit)
# Kế thừa ResizableWidget để có thể kéo dãn
# =====================================================
class FloatingTextEdit(ResizableWidget):
    def __init__(self, parent, text_color, text_size, initial_rect=None):
        super().__init__(parent)
        if initial_rect: self.setGeometry(initial_rect)
        else: self.setGeometry(50, 50, 200, 100)
        
        # Setup layout và QTextEdit bên trong
        layout = QVBoxLayout(self)
        layout.setContentsMargins(self.margin, self.margin, self.margin, self.margin)
        self.text_edit = QTextEdit()
        self.text_edit.setFrameStyle(QFrame.Shape.NoFrame)
        self.text_edit.setStyleSheet("background-color: rgba(255, 255, 255, 100);") # Nền trắng mờ
        self.text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text_edit.setPlaceholderText("Nhập văn bản...")
        
        # Tự động dãn chiều cao khi nhập
        self.text_edit.textChanged.connect(self.auto_resize_height)
        
        # Cài đặt font và màu chữ
        font = QFont("Arial", 10 + (text_size * 2))
        self.text_edit.setFont(font)
        self.text_edit.setTextColor(text_color)
        layout.addWidget(self.text_edit)
        
        self.show()
        self.text_edit.setFocus()
        self.auto_resize_height()

    def paintEvent(self, event):
        painter = QPainter(self)
        self.paint_handles(painter, self.width(), self.height())

    def auto_resize_height(self):
        """Tự động thay đổi chiều cao widget khi nội dung dài ra"""
        doc = self.text_edit.document()
        doc.setTextWidth(self.text_edit.viewport().width())
        content_h = doc.size().height()
        new_height = int(content_h + (self.margin * 2) + 10)
        current = self.geometry()
        if abs(current.height() - new_height) > 5:
            self.setGeometry(current.x(), current.y(), current.width(), new_height)

    def get_text_data(self):
        """Lấy dữ liệu văn bản để vẽ xuống Canvas"""
        return {
            "text": self.text_edit.toPlainText(),
            "font": self.text_edit.font(),
            "color": self.text_edit.textColor(),
            "rect": self.contentsRect(),
            "alignment": self.text_edit.alignment()
        }
    
    # Các hàm helper để định dạng chữ
    def set_font_family(self, f): font = self.text_edit.font(); font.setFamily(f); self.text_edit.setFont(font); self.auto_resize_height()
    def set_font_size(self, s): font = self.text_edit.font(); font.setPointSize(s); self.text_edit.setFont(font); self.auto_resize_height()
    def set_bold(self, b): font = self.text_edit.font(); font.setBold(b); self.text_edit.setFont(font); self.auto_resize_height()
    def set_italic(self, i): font = self.text_edit.font(); font.setItalic(i); self.text_edit.setFont(font); self.auto_resize_height()
    def set_underline(self, u): font = self.text_edit.font(); font.setUnderline(u); self.text_edit.setFont(font); self.auto_resize_height()
    def set_alignment(self, a): self.text_edit.setAlignment(a)

# =====================================================
# CLASS: HỘP HÌNH VẼ (Rect, Circle, Triangle)
# Lưu ý: Đã tách shape_line ra class riêng ở trên
# =====================================================
class FloatingShape(ResizableWidget):
    def __init__(self, parent, shape_type, pen_color, pen_size, initial_rect):
        super().__init__(parent)
        self.shape_type = shape_type 
        self.pen_color = pen_color
        self.pen_size = pen_size
        self.setGeometry(initial_rect)
        self.show()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        pen = QPen(self.pen_color, self.pen_size, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush) 
        
        m = self.margin
        # Vùng vẽ hình phải trừ đi margin của handle
        r = self.rect().adjusted(m, m, -m, -m)
        
        # Vẽ hình dựa trên type
        if self.shape_type == 'shape_rect':
            painter.drawRect(r)
        elif self.shape_type == 'shape_circle':
            painter.drawEllipse(r)
        elif self.shape_type == 'shape_triangle':
            p1 = QPoint(r.center().x(), r.top())
            p2 = r.bottomRight()
            p3 = r.bottomLeft()
            painter.drawPolygon([p1, p2, p3])

        # Vẽ các điểm điều khiển resize đè lên trên
        self.paint_handles(painter, self.width(), self.height())

    def get_shape_data(self):
        """Lấy dữ liệu hình học để vẽ xuống Canvas"""
        geo = self.geometry()
        m = self.margin
        # Tính toán lại rect thực tế trên canvas (đã trừ margin)
        content_rect = QRect(
            geo.x() + m,
            geo.y() + m,
            geo.width() - 2*m,
            geo.height() - 2*m
        )
        return {
            "type": self.shape_type,
            "rect": content_rect,
            "pen_color": self.pen_color,
            "pen_size": self.pen_size
        }
    
    def on_resize(self): self.update() 

# =====================================================
# COMPONENT CHÍNH: VÙNG VẼ (CANVAS)
# Quản lý toàn bộ việc vẽ, công cụ, lịch sử undo/redo
# =====================================================
class Canvas(QLabel):
    # Các tín hiệu (Signal) gửi ra ngoài cho Main Window
    color_picked = pyqtSignal(QColor)   # Khi hút màu
    selection_made = pyqtSignal(QRect)  # Khi chọn vùng
    content_modified = pyqtSignal()     # Khi nội dung thay đổi (để bật nút Save)
    zoom_requested = pyqtSignal(bool)   # Zoom in/out
    text_box_created = pyqtSignal(object) # Khi tạo text box mới
    text_box_closed = pyqtSignal()        # Khi đóng text box
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True) 
        
        # Quản lý lịch sử (Undo/Redo)
        self.undo_stack = []
        self.redo_stack = []
        self.max_undo_steps = 20 
        
        # Khởi tạo ảnh chính (vùng vẽ)
        self.image = QImage(794, 1123, QImage.Format.Format_ARGB32) # Khổ A4 @ 96dpi (xấp xỉ)
        self.image.fill(Qt.GlobalColor.white) 
        self._create_checkerboard_bg() # Tạo nền caro
        
        # Các biến trạng thái
        self.drawing = False
        self.last_point = QPoint()
        self.brush_size = 3
        self.brush_color = QColor(Qt.GlobalColor.black)    
        self.current_tool = "pencil"
        self.start_point = QPoint()
        
        # Biến cho tính năng Paste (dán ảnh)
        self.temp_image = None
        self.paste_image = None
        self.paste_pos = QPoint(0, 0)
        self.is_dragging_paste = False
        self.drag_offset = QPoint(0, 0)
        self.first_paste_move = False
        
        # Quản lý các widget nổi (đang active)
        self.active_text_box = None 
        self.active_shape_box = None
        self.active_line_box = None # Thêm quản lý Line
        
        self._update_display() 
        self.save_state_for_undo(clear_redo=False, check_text_box=False) 

    def _create_checkerboard_bg(self):
        """Tạo nền bàn cờ (caro) xám trắng để hiển thị trong suốt"""
        size = 20 
        tile = QPixmap(size * 2, size * 2)
        tile.fill(Qt.GlobalColor.white)
        painter = QPainter(tile)
        gray_color = QColor(220, 220, 220)
        painter.fillRect(0, 0, size, size, gray_color)
        painter.fillRect(size, size, size, size, gray_color)
        painter.end()
        self.checkerboard_bg = QPixmap(self.image.size())
        painter_bg = QPainter(self.checkerboard_bg)
        painter_bg.drawTiledPixmap(self.checkerboard_bg.rect(), tile)
        painter_bg.end()

    def _update_display(self, pixmap_to_show=None):
        """Cập nhật hiển thị lên QLabel (kết hợp nền caro + ảnh vẽ)"""
        if pixmap_to_show is None:
            final_pixmap = self.checkerboard_bg.copy()
            painter = QPainter(final_pixmap)
            painter.drawImage(0, 0, self.image)
        else:
            final_pixmap = self.checkerboard_bg.copy()
            painter = QPainter(final_pixmap)
            painter.drawImage(0, 0, pixmap_to_show)

        # Vẽ thêm hình đang paste (nếu có)
        if self.current_tool == "paste_preview" and self.paste_image is not None:
            painter.drawImage(self.paste_pos, self.paste_image)
            pen = QPen(Qt.GlobalColor.black, 1, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            rect = QRect(self.paste_pos, self.paste_image.size())
            painter.drawRect(rect)
        painter.end()
        self.setPixmap(final_pixmap)
        
    def set_tool(self, tool_name):
        """Chuyển đổi công cụ vẽ"""
        # Trước khi đổi tool, phải "đóng dấu" các box đang mở
        self.finalize_text_box()
        self.finalize_shape_box()
        self.finalize_line_box() 
        
        self.current_tool = tool_name
        if tool_name != "paste_preview":
            self.paste_image = None
        print(f"Canvas tool changed to: {self.current_tool}")

    def mousePressEvent(self, event):
        global_pos = event.globalPosition().toPoint()
        
        # LOGIC: Nếu click ra ngoài widget đang active thì đóng (finalize) widget đó
        if self.active_text_box:
            box_rect = QRect(self.active_text_box.mapToGlobal(QPoint(0,0)), self.active_text_box.size())
            if not box_rect.contains(global_pos): self.finalize_text_box(); return
            else: return # Click vào widget thì để widget tự xử lý

        if self.active_shape_box:
            box_rect = QRect(self.active_shape_box.mapToGlobal(QPoint(0,0)), self.active_shape_box.size())
            if not box_rect.contains(global_pos): self.finalize_shape_box(); return
            else: return
            
        if self.active_line_box:
            box_rect = QRect(self.active_line_box.mapToGlobal(QPoint(0,0)), self.active_line_box.size())
            if not box_rect.contains(global_pos): self.finalize_line_box(); return
            else: return

        if event.button() == Qt.MouseButton.LeftButton:
            # Xử lý công cụ Paste (Dán ảnh)
            if self.current_tool == "paste_preview":
                if self.first_paste_move:
                    self.first_paste_move = False 
                    self._update_display(); return 
                img_rect = QRect(self.paste_pos, self.paste_image.size())
                if img_rect.contains(event.pos()):
                    self.is_dragging_paste = True
                    self.drag_offset = event.pos() - self.paste_pos
                else:
                    # Click ra ngoài ảnh paste -> Đóng dấu ảnh vào Canvas
                    self.save_state_for_undo() 
                    painter = QPainter(self.image)
                    painter.drawImage(self.paste_pos, self.paste_image)
                    painter.end()
                    self.paste_image = None
                    self.set_tool("pencil") 
                    self._update_display()
                    self.content_modified.emit() 
                return 

            # --- CHUẨN BỊ VẼ HÌNH (Preview mode) ---
            if self.current_tool.startswith("shape_"):
                self.drawing = True
                self.start_point = event.pos()
                self.temp_image = self.image.copy() # Copy ảnh tạm để vẽ preview
                return
            # ----------------------

            # Bút vẽ / Tẩy
            if self.current_tool in ["pencil", "eraser"]:
                self.save_state_for_undo() 
                self.drawing = True
                self.last_point = event.pos()
            
            # Đổ màu (Flood Fill)
            elif self.current_tool == "fill":
                self.save_state_for_undo() 
                self.do_flood_fill(event.pos())
                self.content_modified.emit() 
            
            # Công cụ Text / Selection
            elif self.current_tool == "text":
                self.drawing = True
                self.start_point = event.pos()
                self.temp_image = self.image.copy()
            elif self.current_tool == "selection":
                self.drawing = True
                self.start_point = event.pos()
                self.temp_image = self.image.copy()
            
            # Hút màu / Zoom
            elif self.current_tool == "picker":
                self.do_color_pick(event.pos())
            elif self.current_tool == "zoom":
                self.zoom_requested.emit(True) # Left click -> Zoom in
        
        elif event.button() == Qt.MouseButton.RightButton:
            if self.current_tool == "zoom":
                self.zoom_requested.emit(False) # Right click -> Zoom out
                
    def mouseMoveEvent(self, event):
        # Xử lý di chuyển ảnh Paste
        if self.current_tool == "paste_preview":
            if self.first_paste_move:
                w, h = self.paste_image.width(), self.paste_image.height()
                self.paste_pos = QPoint(event.pos().x() - w//2, event.pos().y() - h//2)
                self._update_display(); return
            if self.is_dragging_paste:
                self.paste_pos = event.pos() - self.drag_offset
                self._update_display()
            return

        if not (event.buttons() & Qt.MouseButton.LeftButton and self.drawing): return

        # Vẽ tự do (Pencil/Eraser)
        if self.current_tool in ["pencil", "eraser"]:
            painter = QPainter(self.image)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            if self.current_tool == "eraser":
                painter.setPen(QPen(Qt.GlobalColor.white, self.brush_size, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            else:
                painter.setPen(QPen(self.brush_color, self.brush_size, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            
            painter.drawLine(self.last_point, event.pos())
            painter.end()
            self.last_point = event.pos()
            self._update_display() 
            self.content_modified.emit() 
            
        # Vẽ khung chọn hoặc khung Text (nét đứt)
        elif self.current_tool == "selection" or self.current_tool == "text":
            preview_image = self.temp_image.copy()
            painter = QPainter(preview_image)
            pen = QPen(QColor(Qt.GlobalColor.black), 1, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            rect = QRect(self.start_point, event.pos()).normalized()
            painter.drawRect(rect)
            painter.end()
            self._update_display(preview_image)
            
        # Vẽ preview các hình Shape
        elif self.current_tool.startswith("shape_"):
            preview_image = self.temp_image.copy()
            painter = QPainter(preview_image)
            self._draw_preview_shape(painter, self.start_point, event.pos())
            painter.end()
            self._update_display(preview_image)

    def mouseReleaseEvent(self, event):
        if self.current_tool == "paste_preview":
            self.is_dragging_paste = False; return

        if event.button() == Qt.MouseButton.LeftButton and self.drawing:
            self.drawing = False 
            if self.current_tool in ["pencil", "eraser"]: pass 
            
            # --- KHI THẢ CHUỘT SAU KHI KÉO HÌNH ---
            
            # 1. Tạo Line Widget
            elif self.current_tool == "shape_line":
                start = self.start_point
                end = event.pos()
                # Nếu click quá nhanh (độ dài < 5) -> Tạo line mặc định
                if (start - end).manhattanLength() < 5:
                    end = start + QPoint(50, 50)
                
                self.active_line_box = FloatingLine(self, start, end, self.brush_color, self.brush_size)
                self.active_line_box.show()
                self._update_display()
                self.temp_image = None
            
            # 2. Tạo Shape Widget (Rect, Circle...)
            elif self.current_tool.startswith("shape_") and self.current_tool != "shape_line":
                start = self.start_point
                end = event.pos()
                rect = QRect(start, end).normalized()
                
                if rect.width() < 10 or rect.height() < 10: 
                    rect.setWidth(100); rect.setHeight(100)
                    
                self.active_shape_box = FloatingShape(self, self.current_tool, self.brush_color, self.brush_size, rect)
                self.active_shape_box.show()
                self._update_display()
                self.temp_image = None
            
            # 3. Tạo Text Widget
            elif self.current_tool == "text":
                rect = QRect(self.start_point, event.pos()).normalized()
                if rect.width() < 20 or rect.height() < 20:
                    rect.setWidth(200); rect.setHeight(100)
                self.active_text_box = FloatingTextEdit(self, self.brush_color, self.brush_size, initial_rect=rect)
                self.active_text_box.show()
                self.text_box_created.emit(self.active_text_box)
                self._update_display()
                self.temp_image = None

            # 4. Hoàn tất vùng chọn
            elif self.current_tool == "selection":
                final_rect = QRect(self.start_point, event.pos()).normalized()
                self.selection_made.emit(final_rect)
                self._update_display() 
                self.temp_image = None
    
    # --- CÁC HÀM FINALIZE: Chuyển Widget thành hình vẽ chết lên ảnh ---
    def finalize_line_box(self):
        if self.active_line_box:
            data = self.active_line_box.get_line_data()
            self.save_state_for_undo(check_text_box=False)
            painter = QPainter(self.image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(data["pen_color"], data["pen_size"], Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawLine(data["p1"], data["p2"])
            painter.end()
            
            self._update_display()
            self.content_modified.emit()
            self.active_line_box.deleteLater()
            self.active_line_box = None

    def finalize_text_box(self):
        if self.active_text_box:
            data = self.active_text_box.get_text_data()
            text = data["text"]
            if text.strip(): 
                self.save_state_for_undo(check_text_box=False)
                painter = QPainter(self.image)
                painter.setPen(data["color"])
                painter.setFont(data["font"])
                
                # Tính toán vị trí vẽ văn bản dựa trên vị trí widget
                text_box_geometry = self.active_text_box.geometry()
                target_rect = QRect(
                    text_box_geometry.x() + self.active_text_box.margin,
                    text_box_geometry.y() + self.active_text_box.margin,
                    text_box_geometry.width() - 2 * self.active_text_box.margin,
                    text_box_geometry.height() - 2 * self.active_text_box.margin
                )
                
                flags = Qt.TextFlag.TextWordWrap
                if data.get("alignment"): 
                    flags = flags | data["alignment"]
                else:
                    flags = flags | Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop

                painter.drawText(target_rect, flags, text)
                painter.end()
                self._update_display()
                self.content_modified.emit()
            self.active_text_box.deleteLater()
            self.active_text_box = None
            self.text_box_closed.emit()

    def finalize_shape_box(self):
        if self.active_shape_box:
            data = self.active_shape_box.get_shape_data()
            self.save_state_for_undo(check_text_box=False)
            painter = QPainter(self.image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(data["pen_color"], data["pen_size"], Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            r = data["rect"]
            shape_type = data["type"]
            if shape_type == 'shape_rect': painter.drawRect(r)
            elif shape_type == 'shape_circle': painter.drawEllipse(r)
            elif shape_type == 'shape_triangle':
                p1 = QPoint(r.center().x(), r.top()); p2 = r.bottomRight(); p3 = r.bottomLeft()
                painter.drawPolygon([p1, p2, p3])
            
            painter.end()
            self._update_display()
            self.content_modified.emit()
            self.active_shape_box.deleteLater()
            self.active_shape_box = None

    def _draw_preview_shape(self, painter, start, end):
        """Vẽ hình tạm thời khi đang kéo chuột (chưa thả)"""
        pen = QPen(self.brush_color, self.brush_size, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        
        if self.current_tool == "shape_line":
            painter.drawLine(start, end)
        else:
            rect = QRect(start, end).normalized()
            if self.current_tool == "shape_rect": painter.drawRect(rect)
            elif self.current_tool == "shape_circle": painter.drawEllipse(rect)
            elif self.current_tool == "shape_triangle":
                p1 = QPoint(rect.center().x(), rect.top()); p2 = rect.bottomRight(); p3 = rect.bottomLeft()
                painter.drawPolygon([p1, p2, p3])

    def do_flood_fill(self, seed_point_q):
        """Đổ màu bằng thuật toán Flood Fill của OpenCV"""
        seed_point = (seed_point_q.x(), seed_point_q.y()); cv_image = core.qimage_to_opencv(self.image) 
        cv_bgr = cv2.cvtColor(cv_image, cv2.COLOR_BGRA2BGR); h, w = cv_bgr.shape[:2]
        mask = np.zeros((h + 2, w + 2), np.uint8)
        new_color_bgr = (self.brush_color.blue(), self.brush_color.green(), self.brush_color.red())
        if 0 <= seed_point[0] < w and 0 <= seed_point[1] < h:
            try:
                lo_diff = (10, 10, 10); up_diff = (10, 10, 10)
                cv2.floodFill(cv_bgr, mask, seed_point, new_color_bgr, lo_diff, up_diff, cv2.FLOODFILL_FIXED_RANGE)
                self.image = core.opencv_to_qimage(cv_bgr); self._update_display(); self.content_modified.emit() 
            except Exception: pass
            
    def do_color_pick(self, q_point):
        try:
            if self.image.rect().contains(q_point): color = self.image.pixelColor(q_point); self.color_picked.emit(color)
        except Exception: pass
    def do_draw_text(self, q_point): pass
    def set_new_qimage(self, new_image):
        self.image = new_image.convertToFormat(QImage.Format.Format_ARGB32); self._create_checkerboard_bg(); self.setFixedSize(self.image.size()); self._update_display()
    def get_opencv_img(self):
        """Lấy ảnh hiện tại dưới dạng OpenCV (để lưu file)"""
        # Phải đóng dấu tất cả các widget đang mở trước khi lưu
        self.finalize_text_box(); self.finalize_shape_box(); self.finalize_line_box() 
        return core.qimage_to_opencv(self.image)
    def set_opencv_img(self, cv_img): qimg = core.opencv_to_qimage(cv_img); self.set_new_qimage(qimg); self.content_modified.emit() 
    
    def save_state_for_undo(self, clear_redo=True, check_text_box=True):
        """Lưu trạng thái hiện tại vào Undo Stack"""
        if check_text_box:
            # Nếu đang có box active, đóng nó trước khi lưu state mới
            if self.active_text_box: self.finalize_text_box(); return
            if self.active_shape_box: self.finalize_shape_box(); return 
            if self.active_line_box: self.finalize_line_box(); return
        if clear_redo: self.redo_stack.clear()
        self.undo_stack.append(self.image.copy())
        if len(self.undo_stack) > self.max_undo_steps: self.undo_stack.pop(0)
    
    def undo(self):
        self.finalize_text_box(); self.finalize_shape_box(); self.finalize_line_box()
        if not self.undo_stack: return
        self.redo_stack.append(self.image.copy())
        self.image = self.undo_stack.pop()
        self._update_display()
        self.setFixedSize(self.image.size())
        if self.checkerboard_bg.size() != self.image.size(): self._create_checkerboard_bg()
        self.content_modified.emit() 
    
    def redo(self):
        self.finalize_text_box(); self.finalize_shape_box(); self.finalize_line_box()
        if not self.redo_stack: return
        self.undo_stack.append(self.image.copy())
        self.image = self.redo_stack.pop()
        self._update_display()
        self.setFixedSize(self.image.size())
        if self.checkerboard_bg.size() != self.image.size(): self._create_checkerboard_bg()
        self.content_modified.emit() 
    
    def clear_selection(self, rect):
        painter = QPainter(self.image)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        painter.fillRect(rect, Qt.GlobalColor.transparent)
        painter.end(); self._update_display(); self.content_modified.emit() 
    
    def start_paste_mode(self, image_to_paste):
        if image_to_paste is None: return
        self.paste_image = image_to_paste
        self.set_tool("paste_preview")
        self.first_paste_move = True 
        self.paste_pos = QPoint(0, 0) 
        cursor_pos = self.mapFromGlobal(QCursor.pos())
        w, h = self.paste_image.width(), self.paste_image.height()
        self.paste_pos = QPoint(cursor_pos.x() - w//2, cursor_pos.y() - h//2)
        self._update_display() 
    
    def paste_from_system_clipboard(self):
        clipboard = QApplication.clipboard(); mime_data = clipboard.mimeData()
        if mime_data.hasImage():
            image = QImage(mime_data.imageData())
            if not image.isNull():
                image = image.convertToFormat(QImage.Format.Format_ARGB32)
                self.start_paste_mode(image); return True
        return False