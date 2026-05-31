import cv2
import time

# 初始化摄像头
camera = cv2.VideoCapture(0)

# 检查摄像头是否打开
if not camera.isOpened():
    print("无法打开摄像头")
    exit()

# 每2秒拍一张照片
for i in range(10):
    ret, frame = camera.read()
    
    if ret:
        filename = f'photo{i + 1}.jpg'
        cv2.imwrite(filename, frame)
        print(f"照片已保存为 '{filename}'")
    else:
        print("无法获取图像")
    
    time.sleep(2)

# 释放摄像头
camera.release()
cv2.destroyAllWindows()