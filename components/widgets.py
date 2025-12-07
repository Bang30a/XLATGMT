from PyQt6.QtWidgets import QFrame, QVBoxLayout, QTextEdit
from PyQt6.QtGui import QPainter, QPen, QFont, QColor
from PyQt6.QtCore import Qt, QPoint, QRect

# =====================================================
# BASE CLASS: LỚP CƠ SỞ CHO CÁC KHUNG KÉO THẢ
# =====================================================
class ResizableWidget(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_canvas = parent
        self.setMouseTracking(True)
        self.setStyleSheet("background: transparent;")
        
        self.margin = 8 
        self.is_moving = False
        self.is_resizing = False
        self.resize_edge = None
        self.start_mouse_pos = QPoint()
        self.start_geometry = QRect()

    def paint_handles(self, painter, w, h):
        m = self.margin
        pen = QPen(Qt.GlobalColor.black, 1, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(m, m, w - 2*m, h - 2*m)
        
        handle_size = 6
        painter.setPen(Qt.GlobalColor.black)
        painter.setBrush(Qt.GlobalColor.white)
        
        points = [
            (m, m), (w//2, m), (w-m, m),
            (m, h//2), (w-m, h//2),
            (m, h-m), (w//2, h-m), (w-m, h-m)
        ]
        for x, y in points:
            painter.drawRect(x - handle_size//2, y - handle_size//2, handle_size, handle_size)

    def get_resize_edge(self, pos):
        w, h = self.width(), self.height()
        m = self.margin
        s = 8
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
                self.is_moving = True
            self.start_mouse_pos = event.globalPosition().toPoint()
            self.start_geometry = self.geometry()
            event.accept()

    def mouseMoveEvent(self, event):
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
                x, y, w, h = geom.x(), geom.y(), geom.width(), geom.height()
                if 'right' in self.resize_edge: w += delta.x()
                if 'left' in self.resize_edge: x += delta.x(); w -= delta.x()
                if 'bottom' in self.resize_edge: h += delta.y()
                if 'top' in self.resize_edge: y += delta.y(); h -= delta.y()
                if w < 20: w = 20
                if h < 20: h = 20
                self.setGeometry(x, y, w, h)
                self.on_resize()
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_moving = False; self.is_resizing = False; self.resize_edge = None
        event.accept()
    
    def on_resize(self): pass

# =====================================================
# CLASS: HỘP VĂN BẢN (FloatingTextEdit)
# =====================================================
class FloatingTextEdit(ResizableWidget):
    def __init__(self, parent, text_color, text_size, initial_rect=None):
        super().__init__(parent)
        if initial_rect: self.setGeometry(initial_rect)
        else: self.setGeometry(50, 50, 200, 100)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(self.margin, self.margin, self.margin, self.margin)
        self.text_edit = QTextEdit()
        self.text_edit.setFrameStyle(QFrame.Shape.NoFrame)
        self.text_edit.setStyleSheet("background-color: rgba(255, 255, 255, 100);")
        self.text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text_edit.setPlaceholderText("Nhập văn bản...")
        self.text_edit.textChanged.connect(self.auto_resize_height)
        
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
        doc = self.text_edit.document()
        doc.setTextWidth(self.text_edit.viewport().width())
        content_h = doc.size().height()
        new_height = int(content_h + (self.margin * 2) + 10)
        current = self.geometry()
        if abs(current.height() - new_height) > 5:
            self.setGeometry(current.x(), current.y(), current.width(), new_height)

    def get_text_data(self):
        return {
            "text": self.text_edit.toPlainText(),
            "font": self.text_edit.font(),
            "color": self.text_edit.textColor(),
            "rect": self.contentsRect(),
            "alignment": self.text_edit.alignment()
        }
    
    def set_font_family(self, f): font = self.text_edit.font(); font.setFamily(f); self.text_edit.setFont(font); self.auto_resize_height()
    def set_font_size(self, s): font = self.text_edit.font(); font.setPointSize(s); self.text_edit.setFont(font); self.auto_resize_height()
    def set_bold(self, b): font = self.text_edit.font(); font.setBold(b); self.text_edit.setFont(font); self.auto_resize_height()
    def set_italic(self, i): font = self.text_edit.font(); font.setItalic(i); self.text_edit.setFont(font); self.auto_resize_height()
    def set_underline(self, u): font = self.text_edit.font(); font.setUnderline(u); self.text_edit.setFont(font); self.auto_resize_height()
    def set_alignment(self, a): self.text_edit.setAlignment(a)

# =====================================================
# CLASS: HỘP HÌNH VẼ (FloatingShape)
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
        r = self.rect().adjusted(m, m, -m, -m)
        
        if self.shape_type == 'shape_rect': painter.drawRect(r)
        elif self.shape_type == 'shape_circle': painter.drawEllipse(r)
        elif self.shape_type == 'shape_triangle':
            p1 = QPoint(r.center().x(), r.top())
            p2 = r.bottomRight(); p3 = r.bottomLeft()
            painter.drawPolygon([p1, p2, p3])

        self.paint_handles(painter, self.width(), self.height())

    def get_shape_data(self):
        geo = self.geometry()
        m = self.margin
        content_rect = QRect(geo.x() + m, geo.y() + m, geo.width() - 2*m, geo.height() - 2*m)
        return {
            "type": self.shape_type,
            "rect": content_rect,
            "pen_color": self.pen_color,
            "pen_size": self.pen_size
        }
    
    def on_resize(self): self.update() 

# =====================================================
# CLASS: ĐƯỜNG THẲNG (FloatingLine)
# =====================================================
class FloatingLine(QFrame):
    def __init__(self, parent, p1, p2, pen_color, pen_size):
        super().__init__(parent)
        self.parent_canvas = parent
        self.p1 = p1 
        self.p2 = p2 
        self.pen_color = pen_color
        self.pen_size = pen_size
        self.setMouseTracking(True)
        self.setStyleSheet("background: transparent;")
        self.handle_size = 8
        self.margin = 15
        self.hover_state = None
        self.is_dragging = False
        self.start_mouse_pos = QPoint()
        self.start_p1 = QPoint(); self.start_p2 = QPoint()
        self.update_geometry_bounds()
        self.show()

    def update_geometry_bounds(self):
        x_min = min(self.p1.x(), self.p2.x()); y_min = min(self.p1.y(), self.p2.y())
        x_max = max(self.p1.x(), self.p2.x()); y_max = max(self.p1.y(), self.p2.y())
        rect = QRect(x_min - self.margin, y_min - self.margin, (x_max - x_min) + 2*self.margin, (y_max - y_min) + 2*self.margin)
        self.setGeometry(rect)
        self.update()

    def get_local_points(self):
        top_left = self.geometry().topLeft()
        return self.p1 - top_left, self.p2 - top_left

    def is_hovering_handle(self, mouse_pos, handle_center):
        return (mouse_pos - handle_center).manhattanLength() <= self.handle_size

    def get_hover_state(self, pos):
        l_p1, l_p2 = self.get_local_points()
        if self.is_hovering_handle(pos, l_p1): return 'p1'
        if self.is_hovering_handle(pos, l_p2): return 'p2'
        return 'move'

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        l_p1, l_p2 = self.get_local_points()
        pen = QPen(self.pen_color, self.pen_size, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(l_p1, l_p2)
        
        painter.setPen(Qt.GlobalColor.black); painter.setBrush(Qt.GlobalColor.white)
        hs = self.handle_size
        painter.drawRect(l_p1.x() - hs//2, l_p1.y() - hs//2, hs, hs)
        painter.drawRect(l_p2.x() - hs//2, l_p2.y() - hs//2, hs, hs)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            state = self.get_hover_state(event.pos())
            if state:
                self.hover_state = state
                self.is_dragging = True
                self.start_mouse_pos = event.globalPosition().toPoint()
                self.start_p1 = self.p1; self.start_p2 = self.p2
                event.accept()
            else: event.ignore()

    def mouseMoveEvent(self, event):
        state = self.get_hover_state(event.pos())
        if state in ['p1', 'p2']: self.setCursor(Qt.CursorShape.CrossCursor)
        elif state == 'move': self.setCursor(Qt.CursorShape.SizeAllCursor)
        else: self.setCursor(Qt.CursorShape.ArrowCursor)

        if self.is_dragging:
            delta = event.globalPosition().toPoint() - self.start_mouse_pos
            if self.hover_state == 'move': self.p1 = self.start_p1 + delta; self.p2 = self.start_p2 + delta
            elif self.hover_state == 'p1': self.p1 = self.start_p1 + delta
            elif self.hover_state == 'p2': self.p2 = self.start_p2 + delta
            self.update_geometry_bounds()
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_dragging = False; self.hover_state = None
        event.accept()

    def get_line_data(self):
        return {"type": "shape_line", "p1": self.p1, "p2": self.p2, "pen_color": self.pen_color, "pen_size": self.pen_size}