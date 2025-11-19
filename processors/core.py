import cv2
import numpy as np
from PyQt6.QtGui import QImage

# =====================================================
# MODULE CHUYỂN ĐỔI DỮ LIỆU ẢNH (CORE UTILS)
# Chức năng: Cầu nối giữa giao diện (PyQt QImage) và
# thuật toán xử lý (OpenCV Numpy Array).
# =====================================================

def qimage_to_opencv(qimage):
    """
    Chuyển đổi QImage (Qt ARGB32) sang Numpy Array (OpenCV BGRA).
    Hàm này dùng để lấy ảnh đang hiển thị trên màn hình đưa vào thuật toán xử lý.
    """
    # 1. Chuyển về định dạng chuẩn ARGB32
    # Lý do: Để đảm bảo thứ tự byte trong bộ nhớ là B-G-R-A (trên máy tính little-endian)
    # giúp OpenCV đọc đúng màu mà không bị sai lệch.
    qimage = qimage.convertToFormat(QImage.Format.Format_ARGB32)
    width = qimage.width()
    height = qimage.height()

    # 2. Lấy con trỏ (pointer) trỏ tới vùng nhớ chứa dữ liệu pixel thô của QImage
    ptr = qimage.bits()
    ptr.setsize(qimage.sizeInBytes())
    
    # 3. Tạo mảng Numpy từ vùng nhớ đó
    # reshape(height, width, 4): Vì ARGB32 có 4 kênh màu (Blue, Green, Red, Alpha)
    # copy=True: Tạo bản sao sâu để tách biệt dữ liệu, tránh lỗi khi QImage bị hủy
    arr = np.array(ptr, copy=True).reshape(height, width, 4) 
    return arr 

def opencv_to_qimage(cv_image):
    """
    Chuyển đổi Numpy Array (OpenCV) sang QImage (Qt).
    Hàm này dùng để hiển thị kết quả sau khi xử lý OpenCV lên giao diện.
    Hỗ trợ 3 trường hợp: 4 kênh (BGRA), 3 kênh (BGR), 1 kênh (Grayscale).
    """
    
    # --- TRƯỜNG HỢP 1: ẢNH MÀU (3 CHIỀU) ---
    if len(cv_image.shape) == 3:
        # A. Nếu ảnh có 4 kênh (BGRA - Có độ trong suốt)
        if cv_image.shape[2] == 4:
            h, w, ch = cv_image.shape
            bytes_per_line = ch * w # Số byte trên một dòng quét
            
            # Tạo QImage từ dữ liệu raw data
            # Format_ARGB32 tương thích trực tiếp với BGRA của OpenCV
            return QImage(cv_image.data, w, h, bytes_per_line, QImage.Format.Format_ARGB32).copy()
            
        # B. Nếu ảnh có 3 kênh (BGR - Ảnh màu thường, không trong suốt)
        elif cv_image.shape[2] == 3:
            # OpenCV mặc định dùng BGR, nhưng Qt Format_RGB888 cần RGB
            # -> Cần đảo ngược kênh màu trước
            rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            
            qimg = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            # Convert về ARGB32 để thống nhất định dạng đầu ra cho toàn bộ ứng dụng
            return qimg.convertToFormat(QImage.Format.Format_ARGB32).copy()
            
    # --- TRƯỜNG HỢP 2: ẢNH XÁM (2 CHIỀU - GRAYSCALE) ---
    elif len(cv_image.shape) == 2:
        gray_image = cv_image
        h, w = gray_image.shape
        bytes_per_line = w # Với ảnh xám, mỗi pixel là 1 byte
        
        qimg = QImage(gray_image.data, w, h, bytes_per_line, QImage.Format.Format_Grayscale8)
        # Vẫn convert về ARGB32 để đồng bộ với Canvas
        return qimg.convertToFormat(QImage.Format.Format_ARGB32).copy()
        
    # Trường hợp dữ liệu đầu vào không hợp lệ
    print("LỖI core.py: Không thể chuyển đổi định dạng ảnh OpenCV!")
    return QImage()