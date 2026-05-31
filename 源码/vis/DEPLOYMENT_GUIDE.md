# COLMAP + OpenMVS 部署迁移指南（含踩坑记录）

本文档整理了本项目在当前环境（Linux aarch64，Conda base）部署时遇到的主要问题和解决方案，目标是帮助你在其它机器上快速迁移。

## 1. 目标部署形态

项目运行链路固定为：

1. ffmpeg 抽帧
2. pycolmap 稀疏重建
3. colmap image_undistorter
4. InterfaceCOLMAP
5. DensifyPointCloud
6. 输出 PLY

## 2. 基础环境要求

安装 pycolmap（示例）：

```bash
conda install -y -c conda-forge pycolmap
```

## 3. OpenMVS 构建与安装（迁移模板）

### 3.1 安装系统依赖

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  build-essential git cmake pkg-config \
  libboost-iostreams-dev libboost-program-options-dev libboost-system-dev libboost-serialization-dev \
  libopencv-dev libeigen3-dev libopenexr-dev libgflags-dev libgoogle-glog-dev \
  libjpeg-dev libpng-dev libtiff-dev libsuitesparse-dev libcgal-dev \
  libglfw3-dev libglew-dev libglu1-mesa-dev freeglut3-dev \
  libnanoflann-dev libceres-dev
```

### 3.2 准备源码

```bash
git clone --recursive https://github.com/cdcseacave/openMVS.git
```

`vcglib` 必须准备好（本次部署中是单独放在项目目录）：

```bash
git clone https://github.com/cnr-isti-vclab/vcglib.git
```

### 3.3 配置与编译（关键参数）

```bash
cd openMVS
mkdir -p _build_vcg
cd _build_vcg
cmake .. \
  -DCMAKE_BUILD_TYPE=Release \
  -DVCG_ROOT=/path/to/vcglib \
  -DOpenMVS_USE_CUDA=OFF \
  -DOpenMVS_BUILD_VIEWER=OFF \
  -DOpenMVS_USE_PYTHON=OFF \
  -DCMAKE_CXX_STANDARD=17
make -j"$(nproc)"
sudo make install
sudo ldconfig
```

说明：

- `OpenMVS_USE_PYTHON=OFF` 是本次环境中避免 conda 库链接冲突的关键。
- `CMAKE_CXX_STANDARD=17` 可规避部分工具链组合下的构建问题。

### 3.4 PATH 可见性处理

本次安装后，OpenMVS 二进制位于：

- `/usr/local/bin/OpenMVS/InterfaceCOLMAP`
- `/usr/local/bin/OpenMVS/DensifyPointCloud`

项目检测使用 `shutil.which`，建议创建软链接：

```bash
sudo ln -sf /usr/local/bin/OpenMVS/InterfaceCOLMAP /usr/local/bin/InterfaceCOLMAP
sudo ln -sf /usr/local/bin/OpenMVS/DensifyPointCloud /usr/local/bin/DensifyPointCloud
```

## 4. 已遇到问题与修复记录


### 问题 A：OpenMVS 编译找不到 VCG

现象：CMake 报 `VCG required, but not found`。

修复：确保 vcglib 源码可访问，并显式传 `-DVCG_ROOT=/path/to/vcglib`。

---


### 问题 B：COLMAP sequential 匹配触发 vocab tree 下载

现象：离线环境卡在下载 `vocab_tree_faiss_flickr100K_words256K.bin`。

修复：关闭 sequential matcher 的 loop detection（项目代码已处理）。

---

### 问题 C：InterfaceCOLMAP 报 `no valid cameras (PINHOLE)`

现象：直接将稀疏模型导入 OpenMVS 时报相机模型不兼容。

修复：先执行 `colmap image_undistorter --output_type COLMAP`，再喂给 InterfaceCOLMAP（项目代码已处理）。

---

### 问题 D：OpenMVS 编译期兼容性问题（不同系统版本可能出现）

本次环境中曾遇到以下兼容问题：

- `nanoflann::SearchParameters` 与系统版本 API 不一致（应为 `SearchParams`）
- CGAL 头文件名版本差异（`AABB_traits_3.h` / `AABB_triangle_primitive_3.h` 在部分系统不存在）
- OpenCV 版本不含 `IMWRITE_JPEGXL_QUALITY` 宏
- Python/conda 库路径导致链接冲突（curl symbol 相关）

建议：

- 优先固定一套可复用的 OpenMVS 源码版本和补丁
- Python 绑定若非必须，构建时关闭：`-DOpenMVS_USE_PYTHON=OFF`

## 5. 部署后验收（必须执行）

```bash
which ffmpeg
which colmap
which InterfaceCOLMAP
which DensifyPointCloud
python - <<'PY'
import pycolmap
print(pycolmap.__version__)
PY
```

然后跑一次端到端：

```bash
python reconstruct_pointcloud.py \
  --input ./test_run_video.mp4 \
  --workspace ./e2e_openmvs_run \
  --output-ply ./e2e_openmvs_run/result.ply \
  --fps 2 \
  --capture-seconds 8 \
  --max-frames 40 \
  --quality fast \
  --matcher exhaustive
```

成功标志：

- 生成 `workspace/openmvs/scene_dense.ply`
- 生成 `--output-ply` 指定文件

## 6. 迁移建议（实践）

- 在新机器优先复用当前机器的 OpenMVS 安装参数：
  - `OpenMVS_USE_PYTHON=OFF`
  - `CMAKE_CXX_STANDARD=17`
  - `VCG_ROOT` 显式指定
- 保持 conda 环境和系统工具链边界清晰：
  - COLMAP/OpenMVS 使用系统库编译
  - Python 层仅负责脚本与 pycolmap 调用
- 保留一份“已验证输入数据”（例如 `test_run_video.mp4`）做冒烟测试，避免因数据本身质量误判部署问题。
