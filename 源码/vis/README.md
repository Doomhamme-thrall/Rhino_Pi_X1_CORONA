# COLMAP 视频流到稠密点云（PLY）

这个项目将视频流（本地视频文件 / RTSP / HTTP 流）转换为 COLMAP + OpenMVS 稠密重建点云，并导出为 `.ply`。

部署迁移与踩坑记录请查看 `DEPLOYMENT_GUIDE.md`。

## 代码结构（已解耦）

- `reconstruct_pointcloud.py`: 轻量入口脚本
- `pc_recon/cli.py`: 参数解析与主流程编排
- `pc_recon/video.py`: 视频抽帧逻辑（ffmpeg）
- `pc_recon/pipeline.py`: COLMAP 稀疏重建与 OpenMVS 稠密重建编排
- `pc_recon/openmvs.py`: OpenMVS 调用（COLMAP undistort + InterfaceCOLMAP + DensifyPointCloud）
- `pc_recon/utils.py`: 工具函数（依赖检查、pycolmap 调度）
- `pc_recon/constants.py`: 质量预设参数

## 顶层辅助脚本

| 新文件名 | 说明 |
|---------|------|
| `serial_socket_bridge.py` | Linux 端串口与 TCP 桥接服务，替代旧版 `tx.py` / `tx3.py` / `AUVtx.py` |
| `camera_frame_sender.py` | 摄像头帧 TCP 发送工具 |
| `serial_echo_test.py` | 串口收发回环测试 |
| `tcp_connection_test.py` | TCP 连通性测试工具 |
| `capture_single_photo.py` | 单张拍照工具 |
| `capture_photo_series.py` | 连拍工具 |
| `distance_measurement_tool.py` | 鼠标点选测距工具 |
| `serial_led_pulse.py` | 串口 LED 脉冲测试工具 |

系统前提：

- 已安装 `colmap`（命令行可用）
- 已安装 `pycolmap`（Python 绑定，建议通过 conda/whl 安装，需与 COLMAP 版本匹配）
- 已安装 `ffmpeg`（用于抽帧）
- Python 3.8+

推荐快速安装（Ubuntu / WSL）示例：

```bash
# 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装 pip 依赖
pip install -r requirements.txt

# 确保 colmap 在 PATH 可用（示例 apt 安装或从 release 下载）
```

Windows/conda 示例：

```powershell
conda create -n vis python=3.8 -y
conda activate vis
pip install -r requirements.txt
# 若 pycolmap 无可用 wheel，请参考项目 README 中的构建说明
```

说明：脚本中的 SfM/MVS 由 `pycolmap` + OpenMVS 组成；`ffmpeg` 仍用于抽帧。
如果你的 pip 源中找不到 `pycolmap`，请使用与你本机 COLMAP 版本匹配的构建方式安装（例如官方 wheel、conda-forge 或源码编译）。

当前默认行为：
- 执行 COLMAP 稀疏重建后，直接进入 OpenMVS 稠密重建。
- 需要系统中已有 `colmap`、`InterfaceCOLMAP` 和 `DensifyPointCloud`。

## 快速开始

使用前请先激活 Python 环境并安装依赖（见上）。在项目根目录执行：

```bash
python reconstruct_pointcloud.py \
   --input "your_video.mp4" \
   --workspace ./run1 \
   --output-ply ./run1/dense.ply \
   --quality dense \
   --fps 2 \
   --capture-seconds 120 \
   --max-frames 400 \
   --matcher sequential \
   --sequential-overlap 14
```

RTSP 示例：

```bash
python reconstruct_pointcloud.py \
  --input "rtsp://username:password@camera-ip/stream" \
  --workspace ./run_rtsp \
  --output-ply ./run_rtsp/dense.ply \
  --quality dense \
  --fps 1.5 \
  --capture-seconds 180
```

## 参数说明

- `--input`: 输入视频源（必填）
- `--workspace`: 中间文件目录（抽帧、数据库、稀疏/稠密模型）
- `--output-ply`: 输出 PLY 路径
- `--fps`: 抽帧频率，通常 1~3 对室内移动视频较稳
- `--capture-seconds`: 抓流时长
- `--max-frames`: 最大帧数上限，避免数据过大
- `--quality`: `fast | balanced | dense | ultra`
- `--matcher`: `sequential`（推荐视频）或 `exhaustive`
- `--sequential-overlap`: 时序匹配重叠窗口，越大通常越稳但更慢
- `--keep-images`: 复用已抽帧图像

## 稠密点云建议

如果目标是“尽可能稠密”：

1. 使用 `--quality ultra`（更慢、更吃内存）
2. 适当降低 `--fps`（比如 1~2），同时增加 `--capture-seconds`
3. 提高 `--max-frames`（例如 500~1000）
4. 对视频采集：慢速绕目标移动，保证视角充分覆盖，减少快速抖动和动态物体
5. 画面纹理越丰富、曝光越稳定，重建效果越好

建议先用 `dense` 做一次，确认流程稳定后再切 `ultra`。

## 输出结果

最终点云输出为你指定的 `--output-ply` 路径，例如 `./run1/dense.ply`。

中间结果在 `--workspace` 指定的目录中：

- `images/`: 抽帧图像
- `database.db`: COLMAP 特征数据库
- `sparse/`: 稀疏重建结果
- `dense/`: 稠密重建工作目录

## 常见问题

1. 稀疏模型没生成（`No sparse model generated`）
   - 增加 `--capture-seconds`
   - 增加 `--sequential-overlap`
   - 降低 `--fps` 并延长拍摄时间
   - 提高场景纹理和光照稳定性

2. 点云太稀
   - 使用 `--quality ultra`
   - 增大 `--max-frames`
   - 保证视频覆盖更多角度

3. 速度太慢
   - 改为 `--quality balanced`
   - 降低 `--max-frames`

4. 找不到 `colmap` / `InterfaceCOLMAP` / `DensifyPointCloud`
   - 确认可执行文件在 PATH 中，或在脚本中设置绝对路径调用。

5. `pycolmap` 安装失败
   - 检查 COLMAP 版本与 pycolmap wheel 的匹配，必要时在 conda 中使用预编译的 wheel 或从源码编译。
