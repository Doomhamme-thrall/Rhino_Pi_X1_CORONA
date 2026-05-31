"""视频帧提取模块。

使用 ffmpeg 从各种视频源中按指定帧率提取图像帧，
支持本地文件、RTSP/HTTP 流和摄像头设备等输入源。
提取的帧将作为后续三维重建的输入图像。
"""

from pathlib import Path

from .utils import run_cmd


def extract_frames(input_uri, frames_dir, fps, capture_seconds, max_frames):
    """从视频源中提取图像帧。

    使用 ffmpeg 按指定帧率从输入源中采样帧，并保存为 JPEG 格式。
    支持限制捕获时长和最大帧数。

    Args:
        input_uri: 视频输入源，支持以下格式：
            - 本地文件路径（如 "video.mp4"）
            - RTSP 流地址（如 "rtsp://..."）
            - HTTP 视频地址
            - 摄像头设备（如 "/dev/video0" 或 "0"）
        frames_dir: 帧图像输出目录
        fps: 采样帧率（每秒提取多少帧）
        capture_seconds: 从流中捕获的秒数，None 表示不限制
        max_frames: 最大提取帧数，None 表示不限制

    Raises:
        RuntimeError: 当提取帧数过少（<10）时抛出，
            提示用户增加捕获时长或帧率
    """
    # 确保输出目录存在
    frames_dir.mkdir(parents=True, exist_ok=True)
    # 帧文件命名模式：frame_000001.jpg, frame_000002.jpg, ...
    frame_pattern = str(frames_dir / "frame_%06d.jpg")

    # 构建 ffmpeg 命令基础参数
    cmd = [
        "ffmpeg",
        "-y",              # 覆盖已存在文件
        "-i", input_uri,   # 输入源
    ]

    # 限制捕获时长（主要用于实时流，对本地文件也可用）
    if capture_seconds is not None:
        cmd.extend(["-t", str(capture_seconds)])

    # 构建视频滤镜链：
    # 1. fps={fps} —— 按指定帧率采样
    # 2. select='lte(n, max_frames-1)' —— 仅保留前 max_frames 帧
    vf = f"fps={fps}"
    if max_frames is not None:
        vf += f",select='lte(n\\,{max_frames - 1})'"

    cmd.extend([
        "-vf", vf,         # 应用视频滤镜
        "-q:v", "2",       # JPEG 质量（2=高质量，范围 1-31）
        "-vsync", "vfr",   # 可变帧率时间戳模式
        frame_pattern,     # 输出文件模式
    ])

    run_cmd(cmd)

    # 检查提取结果，帧数过少会导致重建失败
    frames = sorted(Path(frames_dir).glob("*.jpg"))
    if len(frames) < 10:
        raise RuntimeError(
            f"Too few frames extracted ({len(frames)}). Increase --capture-seconds or --fps."
        )
    print(f"[INFO] Extracted {len(frames)} frames into: {frames_dir}")
