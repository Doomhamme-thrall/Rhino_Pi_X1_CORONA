import serial
import time

# 配置串口参数
ser = serial.Serial('/dev/ttyHS1', 9600, timeout=1)  # 1秒超时

def send_data(data):
    ser.write(data.encode())

def receive_data():
    if ser.in_waiting > 0:
        return ser.read(ser.in_waiting).decode()
    return None

try:
    while True:
        # 发送数据
        send_data('aaaa')
       # print('Data sent!')
        
        # 从串口接收数据
        if ser.in_waiting > 0:
            data_from_serial = ser.read(ser.in_waiting)
            print("接收到的消息(来自串口): ", data_from_serial)
       
        

except KeyboardInterrupt:
    print("Program interrupted")

finally:
    ser.close()