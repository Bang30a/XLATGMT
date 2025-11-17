import cv2
import numpy as np
from PyQt6.QtGui import QImage

def qimage_to_opencv(qimage):
    """Chuyển đổi QImage (Qt ARGB32) sang Numpy Array (OpenCV BGRA)"""
    qimage = qimage.convertToFormat(QImage.Format.Format_ARGB32)
    width = qimage.width()
    height = qimage.height()

    ptr = qimage.bits()
    ptr.setsize(qimage.sizeInBytes())
    
    arr = np.array(ptr, copy=True).reshape(height, width, 4) 
    return arr 

def opencv_to_qimage(cv_image):
    """Chuyển đổi Numpy Array (OpenCV BGRA hoặc BGR) sang QImage (Qt)"""
    
    if len(cv_image.shape) == 3:
        if cv_image.shape[2] == 4:
            h, w, ch = cv_image.shape
            bytes_per_line = ch * w
            return QImage(cv_image.data, w, h, bytes_per_line, QImage.Format.Format_ARGB32).copy()
            
        elif cv_image.shape[2] == 3:
            rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            qimg = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            return qimg.convertToFormat(QImage.Format.Format_ARGB32).copy()
            
    elif len(cv_image.shape) == 2:
        gray_image = cv_image
        h, w = gray_image.shape
        bytes_per_line = w
        qimg = QImage(gray_image.data, w, h, bytes_per_line, QImage.Format.Format_Grayscale8)
        return qimg.convertToFormat(QImage.Format.Format_ARGB32).copy()
        
    print("LỖI core.py: Không thể chuyển đổi định dạng ảnh OpenCV!")
    return QImage() 