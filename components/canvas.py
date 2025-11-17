import cv2
import numpy as np
from PyQt6.QtWidgets import QLabel, QInputDialog
from PyQt6.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QFont
from PyQt6.QtCore import Qt, QPoint, QRect, pyqtSignal 

from processors import core

class Canvas(QLabel):
    color_picked = pyqtSignal(QColor) 
    zoom_requested = pyqtSignal(bool)
    selection_made = pyqtSignal(QRect)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.undo_stack = []
        self.redo_stack = []
        self.max_undo_steps = 20 
        
        self.image = QImage(794, 1123, QImage.Format.Format_ARGB32) 
        self.image.fill(QColor(Qt.GlobalColor.white)) 
        self._create_checkerboard_bg()
        
        self.drawing = False
        self.last_point = QPoint()
        self.brush_size = 3
        self.brush_color = QColor(Qt.GlobalColor.black)    
        self.current_tool = "pencil"
        self.start_point = QPoint()
        self.temp_image = None
        
        self.paste_image = None 
        
        self._update_display() 
        self.save_state_for_undo(clear_redo=False) 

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
        # ... (Hàm này giữ nguyên) ...
        if pixmap_to_show is None:
            pixmap_to_draw_on = self.checkerboard_bg.copy()
            painter = QPainter(pixmap_to_draw_on)
            painter.drawImage(0, 0, self.image)
            painter.end()
        else:
            pixmap_to_draw_on = self.checkerboard_bg.copy()
            painter = QPainter(pixmap_to_draw_on)
            painter.drawImage(0, 0, pixmap_to_show) 
            painter.end()
        self.setPixmap(pixmap_to_draw_on)
        
    def set_tool(self, tool_name):
        self.current_tool = tool_name
        if tool_name != "paste_preview":
            self.paste_image = None
        
        print(f"Canvas tool changed to: {self.current_tool}")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            
            if self.current_tool in ["pencil", "eraser"] or self.current_tool.startswith("shape_"):
                self.save_state_for_undo() 
                self.drawing = True
                self.last_point = event.pos()
                if self.current_tool.startswith("shape_"):
                    self.start_point = event.pos()
                    self.temp_image = self.image.copy()
            
            elif self.current_tool == "fill":
                self.save_state_for_undo() 
                self.do_flood_fill(event.pos())
            
            elif self.current_tool == "text":
                self.save_state_for_undo() 
                self.do_draw_text(event.pos())
            
            elif self.current_tool == "selection":
                self.drawing = True
                self.start_point = event.pos()
                self.temp_image = self.image.copy()
            
            elif self.current_tool == "picker":
                self.do_color_pick(event.pos())
            
            elif self.current_tool == "paste_preview":
                self.save_state_for_undo() 
                
                painter = QPainter(self.image)
                painter.drawImage(event.pos(), self.paste_image)
                painter.end()
                
                self._update_display()
                self.set_tool("pencil") # Trở về bút chì
            
            elif self.current_tool == "zoom":
                self.zoom_requested.emit(True)
        
        elif event.button() == Qt.MouseButton.RightButton:
            if self.current_tool == "zoom":
                self.zoom_requested.emit(False)
                
    def mouseMoveEvent(self, event):
        if self.current_tool == "paste_preview":
            preview_image = self.image.copy()
            painter = QPainter(preview_image)
            painter.drawImage(event.pos(), self.paste_image)
            painter.end()
            self._update_display(preview_image)
            return 
        # --------------------------------------------------------

        if not (event.buttons() & Qt.MouseButton.LeftButton and self.drawing):
            return

        if self.current_tool in ["pencil", "eraser"]:
            painter = QPainter(self.image)
            if self.current_tool == "eraser":
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
                painter.setPen(QPen(Qt.GlobalColor.transparent, self.brush_size, 
                                    Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            else:
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
                painter.setPen(QPen(self.brush_color, self.brush_size, 
                                    Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            painter.drawLine(self.last_point, event.pos())
            painter.end()
            self.last_point = event.pos()
            self._update_display() 
        elif self.current_tool.startswith("shape_") or self.current_tool == "selection":
            preview_image = self.temp_image.copy()
            painter = QPainter(preview_image)
            if self.current_tool == "selection":
                pen = QPen(QColor(Qt.GlobalColor.black), 1, Qt.PenStyle.DashLine)
                painter.setPen(pen)
                rect = QRect(self.start_point, event.pos()).normalized()
                painter.drawRect(rect)
            else:
                self._draw_shape_on_painter(painter, self.start_point, event.pos())
            painter.end()
            self._update_display(preview_image) 

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.drawing:
            self.drawing = False 
            if self.current_tool in ["pencil", "eraser"]:
                pass 
            elif self.current_tool.startswith("shape_"):
                final_image = self.temp_image.copy()
                painter = QPainter(final_image)
                self._draw_shape_on_painter(painter, self.start_point, event.pos())
                painter.end()
                self.image = final_image
                self._update_display()
                self.temp_image = None
            elif self.current_tool == "selection":
                final_rect = QRect(self.start_point, event.pos()).normalized()
                self.selection_made.emit(final_rect)
                self._update_display()
                self.temp_image = None
                
    def _draw_shape_on_painter(self, painter, start_point, end_point):
        painter.setPen(QPen(self.brush_color, self.brush_size, 
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if self.current_tool == "shape_rect": rect = QRect(start_point, end_point).normalized(); painter.drawRect(rect)
        elif self.current_tool == "shape_line": painter.drawLine(start_point, end_point)
        elif self.current_tool == "shape_circle": rect = QRect(start_point, end_point).normalized(); painter.drawEllipse(rect)
        elif self.current_tool == "shape_triangle":
            p1 = start_point; p2 = end_point; p3 = QPoint(p1.x() - (p2.x() - p1.x()), p2.y())
            painter.drawPolygon([p1, p2, p3])

    def do_flood_fill(self, seed_point_q):
        print(f"Attempting fill at {seed_point_q}")
        seed_point = (seed_point_q.x(), seed_point_q.y()); cv_image = core.qimage_to_opencv(self.image) 
        cv_bgr = cv2.cvtColor(cv_image, cv2.COLOR_BGRA2BGR); h, w = cv_bgr.shape[:2]
        mask = np.zeros((h + 2, w + 2), np.uint8)
        new_color_bgr = (self.brush_color.blue(), self.brush_color.green(), self.brush_color.red())
        if 0 <= seed_point[0] < w and 0 <= seed_point[1] < h:
            try:
                lo_diff = (10, 10, 10); up_diff = (10, 10, 10)
                cv2.floodFill(cv_bgr, mask, seed_point, new_color_bgr, lo_diff, up_diff, cv2.FLOODFILL_FIXED_RANGE)
                self.image = core.opencv_to_qimage(cv_bgr) 
                self._update_display()
            except Exception as e: print(f"Lỗi Flood Fill: {e}")
        else: print("Click ngoài vùng ảnh!")
            
    def do_color_pick(self, q_point):
        try:
            if self.image.rect().contains(q_point):
                color = self.image.pixelColor(q_point); self.color_picked.emit(color)
            else: print("Click ngoài vùng ảnh!")
        except Exception as e: print(f"Lỗi lấy màu: {e}")
            
    def do_draw_text(self, q_point):
        text, ok = QInputDialog.getText(self, "Add Text", "Bạn muốn viết gì :3 ?")
        if ok and text:
            painter = QPainter(self.image); font = QFont()
            font_size = 10 + (self.brush_size * 4) 
            font.setPixelSize(font_size)
            painter.setPen(QColor(self.brush_color)); painter.setFont(font)
            painter.drawText(q_point, text); painter.end()
            self._update_display() 
            
    def set_new_qimage(self, new_image):
        self.image = new_image.convertToFormat(QImage.Format.Format_ARGB32)
        self._create_checkerboard_bg()
        self.setFixedSize(self.image.size())
        self._update_display()

    def get_opencv_img(self):
        return core.qimage_to_opencv(self.image) 

    def set_opencv_img(self, cv_img):
        qimg = core.opencv_to_qimage(cv_img)
        self.set_new_qimage(qimg)

    def save_state_for_undo(self, clear_redo=True):
        if clear_redo: self.redo_stack.clear()
        self.undo_stack.append(self.image.copy())
        if len(self.undo_stack) > self.max_undo_steps: self.undo_stack.pop(0)
        print(f"State saved. Undo steps: {len(self.undo_stack)}")

    def undo(self):
        if not self.undo_stack: print("Không còn gì để Undo!"); return
        print("Undoing...")
        self.redo_stack.append(self.image.copy())
        self.image = self.undo_stack.pop()
        self._update_display()
        self.setFixedSize(self.image.size())
        if self.checkerboard_bg.size() != self.image.size(): self._create_checkerboard_bg()

    def redo(self):
        if not self.redo_stack: print("Không còn gì để Redo!"); return
        print("Redoing...")
        self.undo_stack.append(self.image.copy())
        self.image = self.redo_stack.pop()
        self._update_display()
        self.setFixedSize(self.image.size())
        if self.checkerboard_bg.size() != self.image.size(): self._create_checkerboard_bg()

    def clear_selection(self, rect):
        """Xóa (thành trong suốt) vùng rect"""
        painter = QPainter(self.image)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        painter.fillRect(rect, Qt.GlobalColor.transparent)
        painter.end()
        self._update_display()
        
    def start_paste_mode(self, image_to_paste):
        """Kích hoạt chế độ dán"""
        if image_to_paste is None:
            return
        self.paste_image = image_to_paste
        self.set_tool("paste_preview")