# 源码

本目录包含机器人控制与视觉重建相关代码，按功能分为上位机、下位机和视觉模块。

## 1. 模块结构

| 目录 | 模块定位 | 主要语言/平台 |
|------|----------|---------------|
| SGA_twe/ | STM32 下位机固件 | C / Keil MDK |
| 上位机/ | 手柄控制与通信界面 | C# / Windows Forms |
| vis/ | 视频流到点云重建 | Python / COLMAP / OpenMVS |

## 2. 环境依赖

### 上位机（上位机/）

- Windows 10/11
- Visual Studio 2019/2022
- .NET Framework 4.8
- NuGet 依赖：SharpDX、SharpDX.XInput

### 下位机（SGA_twe/）

- Keil MDK（支持 .uvprojx）
- 对应 STM32 调试下载器（ST-Link/J-Link）
- 串口调试工具（可选）

### 视觉模块（vis/）

- Python 3.8+
- ffmpeg
- COLMAP（命令行可调用）
- OpenMVS（InterfaceCOLMAP、DensifyPointCloud 可调用）
- pip 依赖：见 vis/requirements.txt

