import cv2
import numpy as np

def apply_grayscale(cv_image):
    """Chuyển ảnh sang Đen Trắng"""
    if cv_image.shape[2] == 4:
        cv_image = cv2.cvtColor(cv_image, cv2.COLOR_BGRA2BGR)
        
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

def apply_blur(cv_image, kernel_size=21):
    """Làm mờ (Blur)"""
    k = kernel_size if kernel_size % 2 == 1 else kernel_size + 1
    
    if cv_image.shape[2] == 4:
        bgr = cv_image[:, :, 0:3]
        alpha = cv_image[:, :, 3]
        blurred_bgr = cv2.GaussianBlur(bgr, (k, k), 0)
        return cv2.merge([blurred_bgr, alpha])
    else:
        return cv2.GaussianBlur(cv_image, (k, k), 0)

def adjust_brightness_contrast(cv_img, brightness=0, contrast=0):
    """Điều chỉnh Sáng/Tối"""
    if cv_img.shape[2] == 4:
        bgr = cv_img[:, :, 0:3]
        alpha = cv_img[:, :, 3]
    else:
        bgr = cv_img
        alpha = None

    alpha_param = (contrast + 100.0) / 100.0
    beta_param = brightness
    processed_bgr = cv2.convertScaleAbs(bgr, alpha=alpha_param, beta=beta_param)
    
    if alpha is not None:
        return cv2.merge([processed_bgr, alpha])
    else:
        return processed_bgr

def rotate_90(cv_image):
    """Xoay ảnh 90 độ"""
    return cv2.rotate(cv_image, cv2.ROTATE_90_CLOCKWISE)

def resize_image(cv_image, new_width, new_height):
    """Thay đổi kích thước"""
    current_h, current_w = cv_image.shape[:2]
    if new_width < current_w or new_height < current_h:
        interpolation = cv2.INTER_AREA
    else:
        interpolation = cv2.INTER_LINEAR
    return cv2.resize(cv_image, (new_width, new_height), interpolation=interpolation)

def grabcut_remove_background(cv_image, rect_q):
    """Tách nền GrabCut (trả về BGRA)"""
    if cv_image.shape[2] == 4:
        cv_bgr = cv_image[:, :, 0:3]
    else:
        cv_bgr = cv_image

    mask = np.zeros(cv_bgr.shape[:2], np.uint8)
    bgdModel = np.zeros((1, 65), np.float64)
    fgdModel = np.zeros((1, 65), np.float64)
    rect = (rect_q.x(), rect_q.y(), rect_q.width(), rect_q.height())
    if rect[2] == 0 or rect[3] == 0:
        print("Lỗi GrabCut: Vùng chọn rỗng.")
        return cv_image 
    try:
        cv2.grabCut(cv_bgr, mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT)
    except Exception as e:
        print(f"Lỗi GrabCut: {e}")
        return cv_image 

    alpha_mask = np.where((mask == 2) | (mask == 0), 0, 255).astype('uint8')
    final_bgra = cv2.merge([cv_bgr, alpha_mask])
    return final_bgra

def invert_colors(cv_image):
    """Đảo ngược màu (Âm bản)"""
    if cv_image.shape[2] == 4:
        bgr = cv_image[:, :, 0:3]
        alpha = cv_image[:, :, 3]
        inverted_bgr = cv2.bitwise_not(bgr)
        return cv2.merge([inverted_bgr, alpha])
    else:
        return cv2.bitwise_not(cv_image)

def sharpen_image(cv_image):
    """Làm sắc nét ảnh"""
    kernel = np.array([[ 0, -1,  0],
                       [-1,  5, -1],
                       [ 0, -1,  0]])
                       
    if cv_image.shape[2] == 4:
        bgr = cv_image[:, :, 0:3]
        alpha = cv_image[:, :, 3]
        sharpened_bgr = cv2.filter2D(bgr, -1, kernel)
        return cv2.merge([sharpened_bgr, alpha])
    else:
        return cv2.filter2D(cv_image, -1, kernel)