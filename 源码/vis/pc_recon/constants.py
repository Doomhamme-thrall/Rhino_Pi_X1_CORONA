"""重建质量预设常量定义。

本模块定义了四种质量预设（fast / balanced / dense / ultra），
每种预设包含 SIFT 特征提取和 PatchMatch 稠密重建的关键参数。

参数说明：
    sift_max_features      : SIFT 提取的最大特征点数量，越多越精确但越慢
    sift_num_octaves       : SIFT 高斯金字塔的层数，越多可检测越大尺度的特征
    patch_match_max_image_size : PatchMatch 稠密匹配的最大图像尺寸（像素），-1 表示不缩放
    patch_match_num_iterations : PatchMatch 传播/滤波迭代次数，越多结果越稳定
    patch_match_window_radius  : PatchMatch 采样窗口半径，影响匹配邻域大小
    fusion_min_pixels      : 稠密融合时每个点最少需被多少像素观测到，越小点云越密但噪声越多
"""

# 质量预设字典：键为预设名称，值为对应参数配置
QUALITY_PRESETS = {
    # 快速预设：牺牲精度换取速度，适合预览和调试
    "fast": {
        "sift_max_features": 8000,       # 较少的特征点
        "sift_num_octaves": 4,           # 标准金字塔层数
        "patch_match_max_image_size": 1600,  # 图像缩放至 1600px
        "patch_match_num_iterations": 3,     # 最少迭代次数
        "patch_match_window_radius": 3,      # 较小采样窗口
        "fusion_min_pixels": 6,              # 较高置信度阈值，过滤更多噪声
    },
    # 均衡预设：精度与速度的折中
    "balanced": {
        "sift_max_features": 12000,
        "sift_num_octaves": 4,
        "patch_match_max_image_size": 2400,
        "patch_match_num_iterations": 5,
        "patch_match_window_radius": 5,
        "fusion_min_pixels": 4,
    },
    # 稠密预设（默认）：高精度，适合最终产出
    "dense": {
        "sift_max_features": 18000,      # 更多特征点
        "sift_num_octaves": 5,           # 增加金字塔层数以捕获更大尺度
        "patch_match_max_image_size": 3200,  # 保留较高分辨率
        "patch_match_num_iterations": 7,     # 更多迭代提升稳定性
        "patch_match_window_radius": 5,
        "fusion_min_pixels": 3,              # 较低阈值保留更多点
    },
    # 极致预设：最高精度，耗时最长，-1 表示不缩放图像
    "ultra": {
        "sift_max_features": 24000,      # 最多特征点
        "sift_num_octaves": 6,           # 最深金字塔
        "patch_match_max_image_size": -1,    # 不缩放，保留原始分辨率
        "patch_match_num_iterations": 9,     # 最多迭代次数
        "patch_match_window_radius": 7,      # 最大采样窗口
        "fusion_min_pixels": 3,
    },
}
