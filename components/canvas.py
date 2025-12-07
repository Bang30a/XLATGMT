import cv2
import numpy as np
from PyQt6.QtWidgets import QLabel, QApplication
from PyQt6.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QCursor
from PyQt6.QtCore import Qt, QPoint, QRect, pyqtSignal

from processors import core
# IMPORT CÁC CLASS ĐÃ TÁCH
from components.widgets import FloatingLine, FloatingShape, FloatingTextEdit

# =====================================================
# COMPONENT CHÍNH: VÙNG VẼ (CANVAS)
# =====================================================
class Canvas(QLabel):
    color_picked = pyqtSignal(QColor)
    selection_made = pyqtSignal(QRect)
    content_modified = pyqtSignal()
    zoom_requested = pyqtSignal(bool)
    text_box_created = pyqtSignal(object)
    text_box_closed = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True) 
        
        self.undo_stack = []
        self.redo_stack = []
        self.max_undo_steps = 20 
        
        self.image = QImage(794, 1123, QImage.Format.Format_ARGB32)
        self.image.fill(Qt.GlobalColor.white) 
        self._create_checkerboard_bg()
        
        self.drawing = False
        self.last_point = QPoint()
        self.brush_size = 3
        self.brush_color = QColor(Qt.GlobalColor.black)    
        self.current_tool = "pencil"
        self.start_point = QPoint()
        
        self.temp_image = None
        self.paste_image = None
        self.paste_pos = QPoint(0, 0)
        self.is_dragging_paste = False
        self.drag_offset = QPoint(0, 0)
        self.first_paste_move = False
        
        # Quản lý các widget nổi (đang active)
        self.active_text_box = None 
        self.active_shape_box = None
        self.active_line_box = None 
        
        self._update_display() 
        self.save_state_for_undo(clear_redo=False, check_text_box=False) 

    def _create_checkerboard_bg(self):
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
        if pixmap_to_show is None:
            final_pixmap = self.checkerboard_bg.copy()
            painter = QPainter(final_pixmap)
            painter.drawImage(0, 0, self.image)
        else:
            final_pixmap = self.checkerboard_bg.copy()
            painter = QPainter(final_pixmap)
            painter.drawImage(0, 0, pixmap_to_show)

        if self.current_tool == "paste_preview" and self.paste_image is not None:
            painter.drawImage(self.paste_pos, self.paste_image)
            pen = QPen(Qt.GlobalColor.black, 1, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            rect = QRect(self.paste_pos, self.paste_image.size())
            painter.drawRect(rect)
        painter.end()
        self.setPixmap(final_pixmap)
        
    def set_tool(self, tool_name):
        self.finalize_text_box()
        self.finalize_shape_box()
        self.finalize_line_box() 
        
        self.current_tool = tool_name
        if tool_name != "paste_preview":
            self.paste_image = None
        print(f"Canvas tool changed to: {self.current_tool}")

    def mousePressEvent(self, event):
        global_pos = event.globalPosition().toPoint()
        
        if self.active_text_box:
            box_rect = QRect(self.active_text_box.mapToGlobal(QPoint(0,0)), self.active_text_box.size())
            if not box_rect.contains(global_pos): self.finalize_text_box(); return
            else: return

        if self.active_shape_box:
            box_rect = QRect(self.active_shape_box.mapToGlobal(QPoint(0,0)), self.active_shape_box.size())
            if not box_rect.contains(global_pos): self.finalize_shape_box(); return
            else: return
            
        if self.active_line_box:
            box_rect = QRect(self.active_line_box.mapToGlobal(QPoint(0,0)), self.active_line_box.size())
            if not box_rect.contains(global_pos): self.finalize_line_box(); return
            else: return

        if event.button() == Qt.MouseButton.LeftButton:
            if self.current_tool == "paste_preview":
                if self.first_paste_move:
                    self.first_paste_move = False 
                    self._update_display(); return 
                img_rect = QRect(self.paste_pos, self.paste_image.size())
                if img_rect.contains(event.pos()):
                    self.is_dragging_paste = True
                    self.drag_offset = event.pos() - self.paste_pos
                else:
                    self.save_state_for_undo() 
                    painter = QPainter(self.image)
                    painter.drawImage(self.paste_pos, self.paste_image)
                    painter.end()
                    self.paste_image = None
                    self.set_tool("pencil") 
                    self._update_display()
                    self.content_modified.emit() 
                return 

            if self.current_tool.startswith("shape_"):
                self.drawing = True
                self.start_point = event.pos()
                self.temp_image = self.image.copy()
                return

            if self.current_tool in ["pencil", "eraser"]:
                self.save_state_for_undo() 
                self.drawing = True
                self.last_point = event.pos()
            
            elif self.current_tool == "fill":
                self.save_state_for_undo() 
                self.do_flood_fill(event.pos())
                self.content_modified.emit() 
            
            elif self.current_tool == "text":
                self.drawing = True
                self.start_point = event.pos()
                self.temp_image = self.image.copy()
            elif self.current_tool == "selection":
                self.drawing = True
                self.start_point = event.pos()
                self.temp_image = self.image.copy()
            
            elif self.current_tool == "picker":
                self.do_color_pick(event.pos())
            elif self.current_tool == "zoom":
                self.zoom_requested.emit(True)
        
        elif event.button() == Qt.MouseButton.RightButton:
            if self.current_tool == "zoom":
                self.zoom_requested.emit(False)
                
    def mouseMoveEvent(self, event):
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
            
        elif self.current_tool == "selection" or self.current_tool == "text":
            preview_image = self.temp_image.copy()
            painter = QPainter(preview_image)
            pen = QPen(QColor(Qt.GlobalColor.black), 1, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            rect = QRect(self.start_point, event.pos()).normalized()
            painter.drawRect(rect)
            painter.end()
            self._update_display(preview_image)
            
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
            
            elif self.current_tool == "shape_line":
                start = self.start_point
                end = event.pos()
                if (start - end).manhattanLength() < 5:
                    end = start + QPoint(50, 50)
                
                self.active_line_box = FloatingLine(self, start, end, self.brush_color, self.brush_size)
                self.active_line_box.show()
                self._update_display()
                self.temp_image = None
            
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
            
            elif self.current_tool == "text":
                rect = QRect(self.start_point, event.pos()).normalized()
                if rect.width() < 20 or rect.height() < 20:
                    rect.setWidth(200); rect.setHeight(100)
                self.active_text_box = FloatingTextEdit(self, self.brush_color, self.brush_size, initial_rect=rect)
                self.active_text_box.show()
                self.text_box_created.emit(self.active_text_box)
                self._update_display()
                self.temp_image = None

            elif self.current_tool == "selection":
                final_rect = QRect(self.start_point, event.pos()).normalized()
                self.selection_made.emit(final_rect)
                self._update_display() 
                self.temp_image = None
    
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
        self.finalize_text_box(); self.finalize_shape_box(); self.finalize_line_box() 
        return core.qimage_to_opencv(self.image)
    def set_opencv_img(self, cv_img): qimg = core.opencv_to_qimage(cv_img); self.set_new_qimage(qimg); self.content_modified.emit() 
    
    def save_state_for_undo(self, clear_redo=True, check_text_box=True):
        if check_text_box:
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