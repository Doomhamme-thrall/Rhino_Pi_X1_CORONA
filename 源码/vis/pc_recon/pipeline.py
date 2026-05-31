"""COLMAP 稀疏重建 + OpenMVS 稠密重建流水线模块。

本模块实现了从图像序列到稠密点云的核心重建流程，包括：
1. SIFT 特征提取 —— 从每帧图像中检测和描述特征点
2. 特征匹配 —— 在帧间建立特征点对应关系（顺序/穷举）
3. 增量式 SfM —— 递增地估计相机位姿和稀疏三维点
4. OpenMVS 稠密重建 —— 从稀疏模型生成高密度点云

依赖：pycolmap（COLMAP 的 Python 绑定）
"""

import importlib

from .constants import QUALITY_PRESETS
from .openmvs import run_openmvs_pipeline
from .utils import run_pycolmap, set_option_attrs


def run_colmap(
    work_dir,
    output_ply,
    quality,
    use_gpu,
    single_camera,
    matcher,
    sequential_overlap,
):
    """执行完整的 COLMAP 稀疏重建并调用 OpenMVS 稠密化。

    流水线步骤：
    1. 特征提取 (extract_features) —— SIFT 检测器
    2. 特征匹配 (match_sequential / match_exhaustive)
    3. 增量式映射 (incremental_mapping) —— SfM 求解相机位姿
    4. 选择最佳重建模型并写入磁盘
    5. 调用 OpenMVS 进行稠密点云生成

    Args:
        work_dir: 工作目录，需包含 images/ 子目录
        output_ply: 最终稠密点云输出路径
        quality: 质量预设名称（fast/balanced/dense/ultra）
        use_gpu: 是否使用 GPU 加速特征提取和匹配
        single_camera: 是否假设所有帧来自同一相机
        matcher: 匹配策略，"sequential" 或 "exhaustive"
        sequential_overlap: 顺序匹配器的帧重叠数

    Raises:
        RuntimeError: 当稀疏模型未生成时抛出
    """
    # 延迟导入 pycolmap，避免在未安装时影响其他模块的导入
    pycolmap = importlib.import_module("pycolmap")

    # 获取当前质量预设的参数配置
    q = QUALITY_PRESETS[quality]

    # 定义关键路径
    images_dir = work_dir / "images"         # 输入图像目录
    database_path = work_dir / "database.db" # COLMAP 特征数据库
    sparse_dir = work_dir / "sparse"         # 稀疏重建输出目录

    # 确保稀疏重建输出目录存在
    sparse_dir.mkdir(parents=True, exist_ok=True)

    # 如果数据库文件已存在则删除，避免残留数据干扰
    if database_path.exists():
        database_path.unlink()

    # 设置计算设备：GPU 或 CPU
    device = pycolmap.Device.cuda if use_gpu else pycolmap.Device.cpu
    # 相机模式：单相机（共享内参）或自动检测
    camera_mode = pycolmap.CameraMode.SINGLE if single_camera else pycolmap.CameraMode.AUTO

    # ---- 步骤 1: SIFT 特征提取 ----
    extraction_options = pycolmap.FeatureExtractionOptions()
    set_option_attrs(
        extraction_options,
        {
            "max_num_features": q["sift_max_features"],  # 最大特征点数
            "num_octaves": q["sift_num_octaves"],         # 高斯金字塔层数
            "estimate_affine_shape": True,                 # 估计仿射形状（提升旋转不变性）
            "domain_size_pooling": True,                   # 域大小池化（提升尺度不变性）
        },
    )

    run_pycolmap(
        "extract_features",
        [
            {
                "database_path": str(database_path),
                "image_path": str(images_dir),
                "camera_mode": camera_mode,
                "extraction_options": extraction_options,
                "device": device,
            }
        ],
    )

    # ---- 步骤 2: 特征匹配 ----
    if matcher == "sequential":
        # 顺序匹配：只匹配相邻帧，适合视频序列（效率高）
        matching_options = pycolmap.FeatureMatchingOptions()
        set_option_attrs(matching_options, {"use_gpu": use_gpu})

        # 顺序配对选项：设置帧重叠数和是否启用回环检测
        pairing_options = pycolmap.SequentialPairingOptions()
        set_option_attrs(
            pairing_options,
            {
                "overlap": sequential_overlap,  # 每帧与前后 overlap 帧匹配
                "loop_detection": False,        # 关闭回环检测（视频序列通常不需要）
            },
        )

        run_pycolmap(
            "match_sequential",
            [
                {
                    "database_path": str(database_path),
                    "matching_options": matching_options,
                    "pairing_options": pairing_options,
                    "device": device,
                },
            ],
        )
    else:
        # 穷举匹配：所有帧两两匹配，适合离散照片集（精度高但耗时）
        matching_options = pycolmap.FeatureMatchingOptions()
        set_option_attrs(matching_options, {"use_gpu": use_gpu})

        run_pycolmap(
            "match_exhaustive",
            [
                {
                    "database_path": str(database_path),
                    "matching_options": matching_options,
                    "device": device,
                },
            ],
        )

    # ---- 步骤 3: 增量式 SfM 映射 ----
    # 通过递增地添加图像和估计相机位姿来构建稀疏三维模型
    mapping_options = pycolmap.IncrementalPipelineOptions()
    set_option_attrs(
        mapping_options,
        {
            "init_min_num_inliers": 80,          # 初始化最小内点数（影响首帧选择）
            "abs_pose_min_num_inliers": 30,      # 绝对位姿估计最小内点数
            "ba_global_max_num_iterations": 100,  # 全局光束平差最大迭代次数
        },
    )

    # 执行增量式映射，可能生成多个独立的重建模型
    maps = run_pycolmap(
        "incremental_mapping",
        [
            {
                "database_path": str(database_path),
                "image_path": str(images_dir),
                "output_path": str(sparse_dir),
                "options": mapping_options,
            },
        ],
    )

    # 选择注册图像数最多的模型作为最佳重建结果
    if maps:
        best_map = max(maps.values(), key=lambda r: r.num_reg_images())
        best_map.write(str(sparse_dir))

    # 检查稀疏模型是否成功生成
    if not sparse_dir.exists():
        raise RuntimeError(
            "No sparse model generated. Try increasing overlap, capture time, or scene texture."
        )

    # ---- 步骤 4: 调用 OpenMVS 进行稠密点云重建 ----
    run_openmvs_pipeline(
        work_dir=work_dir,
        images_dir=images_dir,
        sparse_model_dir=sparse_dir,
        output_ply=output_ply,
        quality=quality,
    )
