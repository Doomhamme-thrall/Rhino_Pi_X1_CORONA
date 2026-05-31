import serial

# 配置串口参数
try:
    ser = serial.Serial('/dev/ttyHS1', 9600, timeout=1)  # 根据实际情况修改端口
except serial.SerialException as e:
    print(f"无法打开串口: {e}")
    exit()

i = 0
try:
    while True:
        # 增加计数器
        i += 1

        # 每当i到达20时发送LED1
        if i == 20:
            ser.write(b'LED1\n')
            print('LED1')
            i = 0  # 重置计数器
except KeyboardInterrupt:
    print("程序被用户中断")
finally:
    # 关闭串口
    ser.close()
    print("串口已关闭")