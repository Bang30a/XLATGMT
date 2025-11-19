import cv2
import numpy as np

# =====================================================
# MODULE XỬ LÝ ẢNH CƠ BẢN
# Lưu ý chung: Các hàm đều kiểm tra 'shape[2] == 4' để
# xử lý riêng cho ảnh có nền trong suốt (PNG).
# =====================================================

def apply_grayscale(cv_image):
    """
    Chuyển ảnh sang màu Đen Trắng (Grayscale).
    """
    # Nếu ảnh có 4 kênh (BGRA), bỏ kênh Alpha đi chỉ lấy màu để chuyển đổi
    if cv_image.shape[2] == 4:
        cv_image = cv2.cvtColor(cv_image, cv2.COLOR_BGRA2BGR)
        
    # Chuyển sang xám
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    
    # Quan trọng: Chuyển ngược lại định dạng BGR (dù vẫn là màu xám)
    # để tương thích với các hàm khác (vì các hàm khác thường mong đợi ảnh màu 3 kênh)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

def apply_blur(cv_image, kernel_size=21):
    """
    Làm mờ ảnh (Blur) sử dụng Gaussian Blur.
    """
    # Kernel size phải là số lẻ (quy tắc của GaussianBlur)
    k = kernel_size if kernel_size % 2 == 1 else kernel_size + 1
    
    if cv_image.shape[2] == 4:
        # Tách kênh màu (BGR) và kênh trong suốt (Alpha)
        bgr = cv_image[:, :, 0:3]
        alpha = cv_image[:, :, 3]
        
        # Chỉ làm mờ phần màu, giữ nguyên độ trong suốt
        # (Nếu làm mờ cả Alpha, viền ảnh sẽ bị nhòe xấu)
        blurred_bgr = cv2.GaussianBlur(bgr, (k, k), 0)
        
        # Gộp lại
        return cv2.merge([blurred_bgr, alpha])
    else:
        # Ảnh thường (JPG) thì làm mờ trực tiếp
        return cv2.GaussianBlur(cv_image, (k, k), 0)

def adjust_brightness_contrast(cv_img, brightness=0, contrast=0):
    """
    Điều chỉnh độ Sáng (Brightness) và Tương phản (Contrast).
    Công thức: g(x) = alpha * f(x) + beta
    """
    # Tách kênh Alpha nếu có
    if cv_img.shape[2] == 4:
        bgr = cv_img[:, :, 0:3]
        alpha = cv_img[:, :, 3]
    else:
        bgr = cv_img
        alpha = None

    # Chuẩn bị tham số cho hàm convertScaleAbs
    # Contrast tương ứng với alpha (độ dốc), Brightness tương ứng với beta (độ dời)
    alpha_param = (contrast + 100.0) / 100.0 # Chuẩn hóa về khoảng [0.0, 2.0]...
    beta_param = brightness

    # convertScaleAbs tự động tính toán và cắt giá trị về [0, 255]
    processed_bgr = cv2.convertScaleAbs(bgr, alpha=alpha_param, beta=beta_param)
    
    if alpha is not None:
        return cv2.merge([processed_bgr, alpha])
    else:
        return processed_bgr

def rotate_90(cv_image):
    """Xoay ảnh 90 độ theo chiều kim đồng hồ"""
    return cv2.rotate(cv_image, cv2.ROTATE_90_CLOCKWISE)

def resize_image(cv_image, new_width, new_height):
    """Thay đổi kích thước ảnh (Resize)"""
    current_h, current_w = cv_image.shape[:2]
    
    # Chọn thuật toán nội suy (Interpolation) phù hợp
    # INTER_AREA: Tốt khi thu nhỏ ảnh (giảm nhiễu, tránh vỡ hạt)
    # INTER_LINEAR: Tốt và nhanh khi phóng to ảnh
    if new_width < current_w or new_height < current_h:
        interpolation = cv2.INTER_AREA
    else:
        interpolation = cv2.INTER_LINEAR
        
    return cv2.resize(cv_image, (new_width, new_height), interpolation=interpolation)

def grabcut_remove_background(cv_image, rect_q):
    """
    Tách nền thông minh bằng thuật toán GrabCut.
    Input: Ảnh gốc + Vùng hình chữ nhật (rect_q) chứa vật thể.
    Output: Ảnh BGRA với nền được chuyển thành trong suốt.
    """
    # GrabCut chỉ hoạt động trên ảnh 3 kênh (BGR)
    if cv_image.shape[2] == 4:
        cv_bgr = cv_image[:, :, 0:3]
    else:
        cv_bgr = cv_image

    # Khởi tạo mặt nạ và các mô hình nền/tiền cảnh (yêu cầu của OpenCV)
    mask = np.zeros(cv_bgr.shape[:2], np.uint8)
    bgdModel = np.zeros((1, 65), np.float64)
    fgdModel = np.zeros((1, 65), np.float64)
    
    # Lấy tọa độ vùng chọn từ QRect
    rect = (rect_q.x(), rect_q.y(), rect_q.width(), rect_q.height())
    
    if rect[2] == 0 or rect[3] == 0:
        print("Lỗi GrabCut: Vùng chọn rỗng.")
        return cv_image 
        
    try:
        # Chạy thuật toán GrabCut (lặp 5 lần)
        cv2.grabCut(cv_bgr, mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT)
    except Exception as e:
        print(f"Lỗi GrabCut: {e}")
        return cv_image 

    # Xử lý kết quả Mask:
    # GrabCut trả về: 0 (Nền chắc chắn), 2 (Nền có thể), 1 (Vật thể chắc chắn), 3 (Vật thể có thể)
    # Ta giữ lại 1 và 3, loại bỏ 0 và 2.
    # Tạo kênh Alpha: Chỗ nào là nền thì Alpha = 0 (trong suốt), vật thể thì 255 (hiện)
    alpha_mask = np.where((mask == 2) | (mask == 0), 0, 255).astype('uint8')
    
    # G ghép kênh Alpha vào ảnh gốc
    final_bgra = cv2.merge([cv_bgr, alpha_mask])
    return final_bgra

def invert_colors(cv_image):
    """Đảo ngược màu (Hiệu ứng Âm bản)"""
    if cv_image.shape[2] == 4:
        bgr = cv_image[:, :, 0:3]
        alpha = cv_image[:, :, 3]
        # Bitwise NOT: Trắng -> Đen, Xanh -> Vàng, v.v.
        inverted_bgr = cv2.bitwise_not(bgr)
        return cv2.merge([inverted_bgr, alpha])
    else:
        return cv2.bitwise_not(cv_image)

def sharpen_image(cv_image):
    """Làm sắc nét ảnh bằng phép tích chập (Convolution)"""
    # Ma trận hạt nhân (Kernel) dùng để làm nét
    # Nguyên lý: Tăng sự khác biệt giữa điểm ảnh trung tâm (5) và xung quanh (-1)
    kernel = np.array([[ 0, -1,  0],
                       [-1,  5, -1],
                       [ 0, -1,  0]])
                        
    if cv_image.shape[2] == 4:
        bgr = cv_image[:, :, 0:3]
        alpha = cv_image[:, :, 3]
        # filter2D áp dụng kernel lên ảnh
        sharpened_bgr = cv2.filter2D(bgr, -1, kernel)
        return cv2.merge([sharpened_bgr, alpha])
    else:
        return cv2.filter2D(cv_image, -1, kernel)

def crop_image(cv_image, rect_q):
    """
    Cắt ảnh (Crop) theo vùng chọn.
    """
    x, y, w, h = rect_q.x(), rect_q.y(), rect_q.width(), rect_q.height()
    
    img_h, img_w = cv_image.shape[:2]
    
    # Kiểm tra biên (Boundary check) để tránh lỗi index out of range
    # Đảm bảo tọa độ không âm và không vượt quá kích thước ảnh
    x = max(0, x)
    y = max(0, y)
    w = min(w, img_w - x)
    h = min(h, img_h - y)
    
    # Cắt mảng numpy: [hàng_bắt_đầu : hàng_kết_thúc, cột_bắt_đầu : cột_kết_thúc]
    # .copy() để tạo bản sao bộ nhớ mới, tránh ảnh hưởng ảnh gốc
    return cv_image[y:y+h, x:x+w].copy()