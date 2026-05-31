"""命令行接口模块 —— 提供从视频流到稠密点云的完整重建流程入口。

本模块负责：
1. 解析命令行参数（输入源、工作空间、质量预设等）
2. 编排视频帧提取 → COLMAP 稀疏重建 → OpenMVS 稠密重建的完整流水线
3. 统一错误处理与退出码管理
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from .constants import QUALITY_PRESETS
from .pipeline import run_colmap
from .utils import ensure_tools
from .video import extract_frames


def parse_args():
    """解析命令行参数。

    Returns:
        argparse.Namespace: 包含所有命令行选项的命名空间对象。

    支持的参数包括：
        --input          : 视频输入源（本地文件/RTSP/HTTP/摄像头设备）
        --workspace      : 中间文件工作目录
        --output-ply     : 输出 PLY 文件路径
        --fps            : 从输入流中采样的帧率
        --capture-seconds: 流捕获时长（秒）
        --max-frames     : 最大采样帧数
        --quality        : 重建质量预设（fast/balanced/dense/ultra）
        --use-gpu        : 是否启用 GPU 加速
        --single-camera  : 单相机假设（视频推荐开启）
        --matcher        : 特征匹配策略（sequential/exhaustive）
        --sequential-overlap: 顺序匹配器的帧重叠数
        --keep-images    : 是否复用已有提取帧
    """
    parser = argparse.ArgumentParser(
        description="Video stream to dense PLY point cloud using COLMAP"
    )
    # 必选参数：视频输入源
    parser.add_argument(
        "--input",
        required=True,
        help="Video source: file path, RTSP URL, HTTP URL, camera device, etc.",
    )
    # 工作空间目录，存放中间文件（图像、数据库、稀疏模型等）
    parser.add_argument(
        "--workspace",
        default="workspace_run",
        help="Workspace directory for intermediate files",
    )
    # 最终输出的 PLY 点云文件路径
    parser.add_argument(
        "--output-ply",
        default="dense_pointcloud.ply",
        help="Output PLY file path",
    )
    # 帧采样率：每秒从视频中提取多少帧
    parser.add_argument(
        "--fps",
        type=float,
        default=2.0,
        help="Frame sampling FPS from input stream",
    )
    # 从实时流中捕获的秒数（对本地文件无效）
    parser.add_argument(
        "--capture-seconds",
        type=int,
        default=90,
        help="How long to capture from stream (seconds)",
    )
    # 最多提取的帧数，防止内存溢出
    parser.add_argument(
        "--max-frames",
        type=int,
        default=300,
        help="Maximum sampled frames",
    )
    # 重建质量预设，影响 SIFT 特征数、PatchMatch 迭代次数等
    parser.add_argument(
        "--quality",
        choices=sorted(QUALITY_PRESETS.keys()),
        default="dense",
        help="Reconstruction quality preset",
    )
    # 是否使用 GPU 加速 SIFT 提取和特征匹配
    parser.add_argument(
        "--use-gpu",
        action="store_true",
        help="Use GPU in COLMAP SIFT and matching if available",
    )
    # 单相机模式：假设所有帧来自同一相机，共享内参（视频场景强烈推荐）
    parser.add_argument(
        "--single-camera",
        dest="single_camera",
        action="store_true",
        default=True,
        help="Treat all frames as from one camera (recommended for video)",
    )
    # 关闭单相机假设
    parser.add_argument(
        "--no-single-camera",
        dest="single_camera",
        action="store_false",
        help="Disable single-camera assumption",
    )
    # 特征匹配策略：sequential 适合视频（相邻帧匹配），exhaustive 适合离散照片
    parser.add_argument(
        "--matcher",
        choices=["sequential", "exhaustive"],
        default="sequential",
        help="Matcher type (sequential recommended for video)",
    )
    # 顺序匹配器中每帧与前后多少帧进行匹配
    parser.add_argument(
        "--sequential-overlap",
        type=int,
        default=12,
        help="Frame overlap for sequential matcher",
    )
    # 复用已有帧图像，跳过重复提取
    parser.add_argument(
        "--keep-images",
        action="store_true",
        help="Keep extracted images if they already exist in workspace/images",
    )
    return parser.parse_args()


def run_pipeline(args):
    """执行完整的点云重建流水线。

    流程步骤：
    1. 检查外部工具依赖（ffmpeg, pycolmap 等）
    2. 创建工作空间目录
    3. 从视频源提取帧图像（或复用已有帧）
    4. 调用 COLMAP + OpenMVS 进行稀疏/稠密重建
    5. 输出最终 PLY 点云文件

    Args:
        args: parse_args() 返回的命令行参数命名空间。
    """
    # 检查 ffmpeg、pycolmap 等必要工具是否可用
    ensure_tools()

    # 解析并创建工作空间路径
    workspace = Path(args.workspace).resolve()
    images_dir = workspace / "images"  # 帧图像存放目录
    output_ply = Path(args.output_ply).resolve()  # 最终输出 PLY 路径

    # 确保工作空间目录存在
    workspace.mkdir(parents=True, exist_ok=True)

    # 判断是否复用已有帧图像
    if images_dir.exists() and any(images_dir.glob("*.jpg")) and args.keep_images:
        print(f"[INFO] Reusing existing images in: {images_dir}")
    else:
        # 不复用时，清空旧帧目录后重新提取
        if images_dir.exists():
            shutil.rmtree(images_dir)
        extract_frames(
            input_uri=args.input,
            frames_dir=images_dir,
            fps=args.fps,
            capture_seconds=args.capture_seconds,
            max_frames=args.max_frames,
        )

    # 执行 COLMAP 稀疏重建 + OpenMVS 稠密重建流水线
    run_colmap(
        work_dir=workspace,
        output_ply=output_ply,
        quality=args.quality,
        use_gpu=args.use_gpu,
        single_camera=args.single_camera,
        matcher=args.matcher,
        sequential_overlap=args.sequential_overlap,
    )

    # 输出成功信息
    print("\n[SUCCESS] Dense point cloud exported to:")
    print(output_ply)


def main():
    """程序主入口，包含顶层异常处理。

    捕获 subprocess.CalledProcessError（子进程失败）和其他异常，
    分别返回对应的退出码。
    """
    try:
        args = parse_args()
        run_pipeline(args)
    except subprocess.CalledProcessError as e:
        # 子进程执行失败，返回其退出码
        print(f"\n[ERROR] Command failed with code {e.returncode}: {' '.join(e.cmd)}")
        sys.exit(e.returncode)
    except Exception as e:
        # 其他未预期错误，返回通用退出码 1
        print(f"\n[ERROR] {e}")
        sys.exit(1)
