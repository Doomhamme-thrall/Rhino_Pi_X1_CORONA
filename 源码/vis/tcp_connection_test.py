import socket

def test_tcp_connection(host, port):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(10)  # 设置超时时间
            s.connect((host, port))
            print("连接成功")
            return True
    except socket.error as e:
        print(f"连接失败: {e}")
        return False

# 示例使用
host = "192.168.66.98"  # 目标主机IP地址
port = 5000         # 目标端口号
test_tcp_connection(host, port)