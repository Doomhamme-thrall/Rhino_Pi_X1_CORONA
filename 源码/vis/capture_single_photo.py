import cv2

# 初始化摄像头
camera = cv2.VideoCapture(0)

# 检查摄像头是否打开
if not camera.isOpened():
    print("无法打开摄像头")
    exit()

# 读取一帧图像
ret, frame = camera.read()

# 保存图像
if ret:
    cv2.imwrite('photo1.jpg', frame)
    print("照片已保存为 'photo.jpg'")
else:
    print("无法获取图像")

# 释放摄像头
camera.release()
cv2.destroyAllWindows()