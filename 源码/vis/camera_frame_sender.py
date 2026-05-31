import cv2
import socket
import struct
import pickle
from threading import Thread
import queue


cap = cv2.VideoCapture(0)
#cap.set(3,1280)
#cap.set(4,480)
cap.set(3,1280)
cap.set(4,480)

# 创建TCP套接字并连接
client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client_socket.connect(('172.20.9.4', 8486))  
frameQueue = queue.Queue()
encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 90]  

def captureFrames():
    while cap.isOpened():
        ret, frame = cap.read()
        #frame = cv2.resize(frame, (910, 350), interpolation=cv2.INTER_LINEAR)
        if ret:
            frameQueue.put(frame)
        else:
            break

def sendFrames():
    while True:
        if not frameQueue.empty():
            frame = frameQueue.get()
            _, encoded_frame = cv2.imencode('.jpg', frame, encode_param)
            data = pickle.dumps(encoded_frame, 0)
            size = len(data)
            try:
                client_socket.sendall(struct.pack(">L", size) + data)
            except:
                break

captureThread = Thread(target=captureFrames)
sendThread = Thread(target=sendFrames)

captureThread.start()
sendThread.start()

captureThread.join()
sendThread.join()

cap.release()
client_socket.close()