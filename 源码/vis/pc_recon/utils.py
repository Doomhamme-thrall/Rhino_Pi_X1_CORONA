"""通用工具函数模块。

提供流水线中各模块共用的基础工具：
- run_cmd: 执行外部命令行程序
- run_pycolmap: 兼容多版本的 pycolmap 函数调用封装
- set_option_attrs: 安全设置 pycolmap 选项对象属性
- ensure_tools: 检查必要外部工具和 Python 包是否可用
"""

import importlib
import importlib.util
import shutil
import subprocess


def run_cmd(cmd):
    """执行外部命令行程序并打印执行信息。

    Args:
        cmd: 命令及参数列表，例如 ["ffmpeg", "-i", "input.mp4"]

    Raises:
        subprocess.CalledProcessError: 当命令返回非零退出码时抛出
    """
    print("\n[RUN]", " ".join(cmd))
    subprocess.run(cmd, check=True)


def run_pycolmap(func_name, call_variants):
    """调用 pycolmap 函数，兼容不同版本的 API 签名。

    由于 pycolmap 不同版本的函数签名可能存在差异，
    本函数依次尝试 call_variants 中的每组参数，直到成功调用。
    这样可以在不修改业务代码的情况下适配多个 pycolmap 版本。

    Args:
        func_name: pycolmap 中的函数名，如 "extract_features"
        call_variants: 参数字典列表，每个字典为一组可能的调用参数

    Returns:
        函数调用的返回值

    Raises:
        RuntimeError: 当函数不存在或所有参数组合均失败时抛出
    """
    pycolmap = importlib.import_module("pycolmap")
    func = getattr(pycolmap, func_name, None)
    if func is None:
        raise RuntimeError(f"pycolmap has no function: {func_name}")

    errors = []
    for kwargs in call_variants:
        try:
            print(f"\n[RUN] pycolmap.{func_name}({kwargs})")
            return func(**kwargs)
        except TypeError as e:
            # 当前参数签名不匹配，记录错误并尝试下一组
            errors.append(str(e))

    # 所有参数组合均失败，抛出详细错误信息
    raise RuntimeError(
        f"Unable to call pycolmap.{func_name} with known signatures. "
        f"Last errors: {' | '.join(errors[-3:])}"
    )


def set_option_attrs(option_obj, values):
    """安全地设置 pycolmap 选项对象的属性。

    仅当属性存在于选项对象中时才进行设置，避免因版本差异
    导致的 AttributeError。

    Args:
        option_obj: pycolmap 选项对象（如 FeatureExtractionOptions）
        values: 需要设置的属性字典 {属性名: 属性值}
    """
    for key, value in values.items():
        if hasattr(option_obj, key):
            setattr(option_obj, key, value)


def ensure_tools():
    """检查运行流水线所需的外部工具和 Python 包是否可用。

    检查项：
    - ffmpeg: 视频帧提取所必需的命令行工具
    - pycolmap: COLMAP 的 Python 绑定包

    Raises:
        RuntimeError: 当任何必要工具或包缺失时抛出
    """
    # 检查命令行工具
    missing = []
    for tool in ["ffmpeg"]:
        if shutil.which(tool) is None:
            missing.append(tool)
    if missing:
        raise RuntimeError(f"Missing required tools: {', '.join(missing)}")

    # 检查 Python 包（使用 find_spec 避免实际导入）
    if importlib.util.find_spec("pycolmap") is None:
        raise RuntimeError(
            "pycolmap is required but not installed. "
            "Please install pycolmap built against your COLMAP version."
        )
