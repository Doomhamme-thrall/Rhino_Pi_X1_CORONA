# SGA_twe — STM32 工程源码

本目录为 STM32 下位机固件源码，工程使用 Keil MDK 项目文件（`.uvprojx` / `.uvoptx`）。

## 目录结构说明

| 目录 | 说明 |
|------|------|
| Apply/ | 应用层（任务实现、业务逻辑） |
| Bsp/ | 板级支持层（驱动封装、外设抽象） |
| Driver/ | 设备驱动 |
| Hardware/ | MCU HAL 与引脚配置 |
| Doc/ | 工程文档、维护记录 |
| Project/ | Keil 工程文件、编译产物、链接脚本 |

## 环境与依赖

- Keil MDK（推荐版本与工程兼容的 UVision5/UVision4）
- ARM 工具链（随 Keil 安装）
- 调试器： ST-Link（按 `Project/` 中 JLinkSettings.ini 或配置使用）

## 构建与下载（最小步骤）

1. 在 Windows 上打开 Keil uVision，加载 `Project/STM32.uvprojx`（或工作区文件）。
2. 检查目标芯片型号与时钟设置是否与硬件一致。
3. 构建（Build）工程，生成 `.hex` 或 `.bin`。
4. 使用 ST-Link 将固件下载到开发板并开始调试（Debug -> Start/Stop Debug Session）。


## 调试与排障建议

1. 下载失败或无法连接调试器
	- 检查 JTAG/SWD 接线，关闭占用串口的其他程序，确认驱动已安装。
2. 固件运行异常（死机/重启）
	- 先打开串口日志（若有），观察异常输出；在 Keil 中开启 semihost 或 RTT 日志便于跟踪。
3. 外设不工作
	- 检查 HAL 初始化返回值，确认引脚与原理图一致。


