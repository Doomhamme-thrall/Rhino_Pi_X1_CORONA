"""OpenMVS 稠密点云重建模块。

本模块封装了 OpenMVS 的稠密点云重建流程，主要步骤：
1. 检测 OpenMVS 所需的可执行文件（colmap, InterfaceCOLMAP, DensifyPointCloud）
2. 准备 OpenMVS 工作目录结构
3. 执行图像去畸变 → 场景格式转换 → 点云稠密化 → 结果导出

OpenMVS 是一个开源的多视图立体（MVS）库，用于从稀疏重建结果
生成高密度点云或网格模型。
"""

import shutil
from pathlib import Path

from .utils import run_cmd


# OpenMVS 流水线所需的可执行文件列表
OPENMVS_REQUIRED_BINS = [
    "colmap",              # COLMAP 工具（用于图像去畸变）
    "InterfaceCOLMAP",     # 将 COLMAP 输出转换为 OpenMVS 场景格式
    "DensifyPointCloud",   # OpenMVS 稠密点云生成
]

# 质量预设到 OpenMVS 分辨率等级的映射
# 分辨率等级越高，图像缩放越大（速度更快但精度更低）
OPENMVS_QUALITY_TO_RESOLUTION_LEVEL = {
    "fast": 2,        # 高度缩放，速度最快
    "balanced": 1,    # 中等缩放
    "dense": 0,       # 不缩放，最高精度
    "ultra": 0,       # 不缩放，最高精度
}


def detect_openmvs_binaries():
    """检测系统 PATH 中是否存在 OpenMVS 所需的可执行文件。

    Returns:
        tuple: (resolved, missing)
            - resolved (dict): 已找到的工具名 → 绝对路径映射
            - missing (list): 未找到的工具名列表
    """
    resolved = {}
    missing = []
    for name in OPENMVS_REQUIRED_BINS:
        path = shutil.which(name)
        if path:
            resolved[name] = path
        else:
            missing.append(name)
    return resolved, missing


def prepare_openmvs_workspace(work_dir, images_dir, sparse_model_dir):
    """准备 OpenMVS 工作目录并生成文件路径规划。

    创建 openmvs 子目录，并规划各阶段输入/输出文件的路径。

    Args:
        work_dir: 主工作目录路径
        images_dir: 原始图像目录路径
        sparse_model_dir: COLMAP 稀疏模型目录路径

    Returns:
        dict: 包含所有工作路径的字典，键包括：
            workspace    - OpenMVS 工作目录
            images       - 图像目录
            sparse_model - 稀疏模型目录
            undistorted  - 去畸变输出目录
            scene_mvs    - OpenMVS 场景文件 (.mvs)
            dense_mvs    - 稠密场景文件 (.mvs)
            dense_ply    - 稠密点云文件 (.ply)
            dense_ply_alt - 备选稠密点云文件路径
    """
    openmvs_dir = Path(work_dir) / "openmvs"
    openmvs_dir.mkdir(parents=True, exist_ok=True)

    # 规划 OpenMVS 各阶段的文件路径
    plan = {
        "workspace": str(openmvs_dir),
        "images": str(Path(images_dir)),
        "sparse_model": str(Path(sparse_model_dir)),
        "undistorted": str(openmvs_dir / "undistorted"),     # 去畸变后图像目录
        "scene_mvs": str(openmvs_dir / "scene.mvs"),         # 转换后的场景文件
        "dense_mvs": str(openmvs_dir / "scene_dense.mvs"),   # 稠密化后的场景文件
        "dense_ply": str(openmvs_dir / "scene_dense.ply"),   # 稠密点云输出
        "dense_ply_alt": str(openmvs_dir / "scene.ply"),     # 备选点云输出路径
    }
    return plan


def run_openmvs_pipeline(work_dir, images_dir, sparse_model_dir, output_ply, quality):
    """执行完整的 OpenMVS 稠密重建流水线。

    步骤：
    1. 准备工作目录和路径规划
    2. 检测必要的可执行文件
    3. 使用 COLMAP 进行图像去畸变
    4. 使用 InterfaceCOLMAP 将 COLMAP 输出转为 OpenMVS 格式
    5. 使用 DensifyPointCloud 进行稠密点云生成
    6. 将结果 PLY 文件复制到用户指定路径

    Args:
        work_dir: 主工作目录
        images_dir: 原始图像目录
        sparse_model_dir: COLMAP 稀疏模型目录
        output_ply: 最终输出 PLY 文件路径
        quality: 质量预设名称（fast/balanced/dense/ultra）

    Raises:
        RuntimeError: 当必要工具缺失或稠密点云未生成时抛出
    """
    plan = prepare_openmvs_workspace(work_dir, images_dir, sparse_model_dir)

    # 检测 OpenMVS 可执行文件
    bins, missing = detect_openmvs_binaries()
    if missing:
        raise RuntimeError(
            "OpenMVS backend requested but binaries are missing: "
            f"{', '.join(missing)}"
        )

    # 根据质量预设确定分辨率等级
    resolution_level = OPENMVS_QUALITY_TO_RESOLUTION_LEVEL.get(quality, 0)

    # 步骤 1: 使用 COLMAP 对图像进行去畸变处理
    # 去畸变是稠密重建的必要预处理，消除镜头畸变对匹配的影响
    undistort_cmd = [
        bins["colmap"],
        "image_undistorter",
        "--image_path", plan["images"],
        "--input_path", plan["sparse_model"],
        "--output_path", plan["undistorted"],
        "--output_type", "COLMAP",
        "--copy_policy", "COPY",  # 直接复制图像而非符号链接
    ]
    run_cmd(undistort_cmd)

    # 步骤 2: 将 COLMAP 的去畸变结果转换为 OpenMVS 场景格式 (.mvs)
    interface_cmd = [
        bins["InterfaceCOLMAP"],
        "-i", plan["undistorted"],
        "-o", plan["scene_mvs"],
        "-w", plan["workspace"],
        "--image-folder", str(Path(plan["undistorted"]) / "images"),
    ]
    run_cmd(interface_cmd)

    # 步骤 3: 执行稠密点云生成
    # DensifyPointCloud 使用 PatchMatch 算法进行多视图深度估计和融合
    densify_cmd = [
        bins["DensifyPointCloud"],
        plan["scene_mvs"],
        "-o", plan["dense_mvs"],
        "-w", plan["workspace"],
        "--resolution-level", str(resolution_level),  # 图像缩放等级
    ]
    run_cmd(densify_cmd)

    # 查找生成的稠密点云 PLY 文件（可能在两个备选路径之一）
    output_ply = Path(output_ply)
    dense_ply_candidates = [
        Path(plan["dense_ply"]),      # 首选路径: scene_dense.ply
        Path(plan["dense_ply_alt"]),  # 备选路径: scene.ply
    ]
    dense_ply = next((p for p in dense_ply_candidates if p.exists()), None)
    if dense_ply is None:
        raise RuntimeError(
            "OpenMVS finished but no dense PLY was generated. "
            f"Checked: {', '.join(str(p) for p in dense_ply_candidates)}"
        )

    # 将稠密点云复制到用户指定的输出路径
    output_ply.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dense_ply, output_ply)
