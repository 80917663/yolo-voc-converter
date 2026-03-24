# YOLO-VOC 标注格式互转工具

这是一个用于在 YOLO 格式和 Pascal VOC 格式之间相互转换标注文件的工具，支持图形用户界面操作。

## 功能特性

- ✅ YOLO 格式（.txt）转 Pascal VOC 格式（.xml）
- ✅ Pascal VOC 格式（.xml）转 YOLO 格式（.txt）
- ✅ 支持通过 classes.txt 定义类别映射
- ✅ 从 VOC 标注中自动生成 classes.txt
- ✅ 图形用户界面，操作简单直观
- ✅ 批量转换，处理整个目录
- ✅ 自动处理图像尺寸信息
- ✅ 错误处理和日志输出

## 安装说明

### 1. 环境要求

- Python 3.7 或更高版本
- Pillow 库（用于读取图像尺寸）

### 2. 安装步骤

1. 克隆或下载本项目到本地
2. 安装依赖：

```bash
pip install -r requirements.txt
```

## 使用方法

### 图形用户界面（GUI）

1. 运行应用程序：

```bash
python app.py
```

2. 操作步骤：

   - **选择转换方向**：
     - YOLO → VOC（将 .txt 文件转换为 .xml 文件）
     - VOC → YOLO（将 .xml 文件转换为 .txt 文件）

   - **设置目录**：
     - 图片文件夹：包含原始图像的目录
     - 标签文件夹：包含标注文件的目录（.txt 或 .xml）
     - 输出文件夹：保存转换结果的目录

   - **设置 classes.txt（可选）**：
     - 浏览：选择现有的 classes.txt 文件
     - 从 VOC 生成：从 VOC 标注文件中自动生成 classes.txt

   - **点击「开始转换」按钮**：
     - 转换过程会在日志区域显示
     - 完成后会显示成功和失败的数量

### 命令行使用

如果需要在脚本中使用转换功能，可以直接调用 `converter.py` 中的函数：

```python
from pathlib import Path
from converter import convert_yolo_dir_to_voc, convert_voc_dir_to_yolo, load_classes

# 加载类别
classes = load_classes(Path("classes.txt")) if Path("classes.txt").exists() else None

# YOLO → VOC
convert_yolo_dir_to_voc(
    images_dir=Path("images"),
    labels_dir=Path("labels"),
    out_ann_dir=Path("output/Annotations"),
    classes=classes,
    log=print
)

# VOC → YOLO
convert_voc_dir_to_yolo(
    ann_dir=Path("Annotations"),
    images_dir=Path("images"),
    out_labels_dir=Path("output/labels"),
    classes=classes,
    log=print
)
```

## 格式说明

### YOLO 格式

- 文件扩展名：.txt
- 每个对象一行
- 每行格式：`class_id center_x center_y width height`
- 坐标为相对值（0-1 之间）
- 例如：`0 0.5 0.5 0.4 0.3`

### Pascal VOC 格式

- 文件扩展名：.xml
- XML 格式，包含图像信息和对象边界框
- 边界框使用像素坐标：`xmin ymin xmax ymax`

### classes.txt 格式

- 每行一个类别名称
- 类别顺序对应 YOLO 格式中的 class_id
- 例如：
  ```
  person
  car
  dog
  ```
  对应 class_id 0=person, 1=car, 2=dog

## 处理逻辑

### YOLO → VOC 转换

1. 读取 YOLO 格式的 .txt 文件
2. 读取对应的图像文件获取尺寸
3. 将 YOLO 的归一化坐标转换为 VOC 的像素坐标
4. 生成 VOC 格式的 .xml 文件
5. 保存到输出目录的 Annotations 子目录

### VOC → YOLO 转换

1. 读取 VOC 格式的 .xml 文件
2. 读取对应的图像文件获取尺寸（如果存在）
3. 将 VOC 的像素坐标转换为 YOLO 的归一化坐标
4. 生成 YOLO 格式的 .txt 文件
5. 保存到输出目录的 labels 子目录

### 类别处理

- 如果提供了 classes.txt：
  - YOLO → VOC：使用 classes.txt 中的名称
  - VOC → YOLO：根据 classes.txt 映射类别名称到 ID

- 如果未提供 classes.txt：
  - YOLO → VOC：使用数字作为类别名称
  - VOC → YOLO：
    - 如果 VOC 中的类别名称都是数字，直接使用这些数字作为 ID
    - 否则，按类别名称排序分配 ID（0, 1, 2, ...）

## 常见问题

1. **转换失败**：
   - 检查图像文件是否存在
   - 检查标注文件格式是否正确
   - 查看日志输出了解具体错误

2. **类别映射错误**：
   - 确保 classes.txt 包含所有需要的类别
   - 检查类别顺序是否正确

3. **坐标错误**：
   - 工具会自动裁剪超出图像边界的坐标
   - 对于面积为 0 的边界框会自动跳过

4. **中文路径问题**：
   - 工具支持中文路径和文件名

## 示例

### 示例 1：YOLO → VOC 转换

输入：
- 图片文件夹：`images/`
- 标签文件夹：`labels/`
  - `labels/cat.txt`：`0 0.5 0.5 0.6 0.8`
- 输出文件夹：`output/`

输出：
- `output/Annotations/cat.xml`：包含转换后的 VOC 格式标注

### 示例 2：VOC → YOLO 转换

输入：
- 图片文件夹：`images/`
- 标签文件夹：`Annotations/`
  - `Annotations/dog.xml`：包含 VOC 格式标注
- 输出文件夹：`output/`

输出：
- `output/labels/dog.txt`：包含转换后的 YOLO 格式标注

## 注意事项

- 确保图像文件和标注文件的文件名（不含扩展名）一致
- 支持的图像格式：.jpg, .jpeg, .png, .bmp, .webp, .tif, .tiff
- 转换过程会自动创建输出目录结构
- 转换过程在后台线程中执行，不会阻塞界面

## 许可证

本项目采用 MIT 许可证。

## 贡献

欢迎提交 Issue 和 Pull Request 来改进这个工具！