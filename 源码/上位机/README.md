# 上位机

本目录为 Windows 平台上位机程序（C# / WinForms），用于手柄输入采集、界面显示与与下位机通信（串口或 TCP）。

## 快速概览

| 文件/目录 | 说明 |
|----------|------|
| Form1.cs | 主窗体与控制逻辑（手柄、串口、TCP） |
| Program.cs | 程序入口 |
| 实验4.csproj | Visual Studio 工程文件（TargetFramework v4.8） |
| 图片/ | 界面资源 |
| bin/ obj/ | 编译产物（忽略） |

## 环境与依赖

- 操作系统：Windows 10/11
- Visual Studio 2019/2022（支持 .NET Framework 4.8）
- .NET Framework 4.8 运行时
- NuGet 包：SharpDX、SharpDX.XInput（工程中已引用）

## 构建与运行
直接启动exe，或
1. 用 Visual Studio 打开 `实验4.csproj`。
2. 恢复 NuGet 依赖（右键解决方案 -> 恢复 NuGet 包）。
3. 选择 `Debug` 或 `Release`，编译并运行（F5 / Ctrl+F5）。

## 运行前配置

- 手柄：确保系统能识别 Xbox/兼容手柄（可在 Windows 设置 -> 设备 中查看）。
- 串口：选择正确的 COM 端口并配置 `9600,8,None,1`（代码默认值），或在界面中更改。
- TCP：默认目标 IP 为 `192.168.66.2`，端口 `5001`，如需改动请在源码 `Form1.cs` 中调整常量或在界面提供的设置中修改。

## 常见问题与排障

1. 手柄无法识别
	- 检查驱动与 USB 连接；尝试更换 USB 端口或使用无线接收器。
2. 串口打开失败
	- 确认端口未被其他程序占用，波特率与参数与下位机一致。
3. TCP 连接失败
	- 确认目标设备 IP/端口正确、两端在同一网段，且目标设备在监听状态。

## 调试建议

- 使用串口助手（如 PuTTY、Termite）验证下位机串口输出。
- 使用 wireshark/tcpdump 验证 TCP 报文（网络联调时）。
- 若对接树莓派或嵌入式 Linux，先在目标设备上运行一个简易 TCP 服务来接收测试消息。


