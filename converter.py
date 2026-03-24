# -*- coding: utf-8 -*-
"""YOLO (normalized cxcywh) <-> Pascal VOC XML 互转核心逻辑。"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable

from PIL import Image


def load_classes(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return [ln.strip() for ln in lines if ln.strip()]


def class_name_from_id(class_id: int, classes: list[str] | None) -> str:
    """有 classes 时按列表映射；缺省或越界时用数字字符串作 VOC 的 <name>。"""
    if classes and 0 <= class_id < len(classes):
        return classes[class_id]
    return str(class_id)


def class_id_from_name(name: str, name_to_id: dict[str, int]) -> int:
    if name not in name_to_id:
        raise KeyError(f"未知类别: {name!r}（请检查 classes.txt 是否包含全部类别）")
    return name_to_id[name]


def clip_box(xmin: int, ymin: int, xmax: int, ymax: int, w: int, h: int) -> tuple[int, int, int, int]:
    xmin = max(0, min(w - 1, xmin))
    ymin = max(0, min(h - 1, ymin))
    xmax = max(0, min(w - 1, xmax))
    ymax = max(0, min(h - 1, ymax))
    if xmax < xmin:
        xmin, xmax = xmax, xmin
    if ymax < ymin:
        ymin, ymax = ymax, ymin
    return xmin, ymin, xmax, ymax


def yolo_txt_to_boxes(
    txt_path: Path, img_w: int, img_h: int
) -> list[tuple[int, float, float, float, float]]:
    """解析 YOLO 行: class cx cy w h（均为相对 0~1）。"""
    out: list[tuple[int, float, float, float, float]] = []
    text = txt_path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return out
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 5:
            continue
        cid = int(float(parts[0]))
        cx, cy, bw, bh = map(float, parts[1:5])
        out.append((cid, cx, cy, bw, bh))
    return out


def yolo_norm_to_voc_pixel(
    cx: float, cy: float, bw: float, bh: float, img_w: int, img_h: int
) -> tuple[int, int, int, int]:
    px_w, px_h = float(img_w), float(img_h)
    cx_px = cx * px_w
    cy_px = cy * px_h
    w_px = bw * px_w
    h_px = bh * px_h
    xmin = int(round(cx_px - w_px / 2))
    ymin = int(round(cy_px - h_px / 2))
    xmax = int(round(cx_px + w_px / 2))
    ymax = int(round(cy_px + h_px / 2))
    return clip_box(xmin, ymin, xmax, ymax, img_w, img_h)


def voc_pixel_to_yolo_norm(
    xmin: int, ymin: int, xmax: int, ymax: int, img_w: int, img_h: int
) -> tuple[float, float, float, float]:
    xmin, ymin, xmax, ymax = clip_box(xmin, ymin, xmax, ymax, img_w, img_h)
    w = xmax - xmin
    h = ymax - ymin
    if w <= 0 or h <= 0:
        return 0.0, 0.0, 0.0, 0.0
    cx = (xmin + xmax) / 2.0 / img_w
    cy = (ymin + ymax) / 2.0 / img_h
    nw = w / img_w
    nh = h / img_h
    return cx, cy, nw, nh


def write_voc_xml(
    out_path: Path,
    filename: str,
    width: int,
    height: int,
    depth: int,
    objects: list[tuple[str, int, int, int, int]],
) -> None:
    root = ET.Element("annotation")
    ET.SubElement(root, "folder").text = "images"
    ET.SubElement(root, "filename").text = filename
    ET.SubElement(root, "path").text = filename
    src = ET.SubElement(root, "source")
    ET.SubElement(src, "database").text = "Unknown"
    size = ET.SubElement(root, "size")
    ET.SubElement(size, "width").text = str(width)
    ET.SubElement(size, "height").text = str(height)
    ET.SubElement(size, "depth").text = str(depth)
    ET.SubElement(root, "segmented").text = "0"
    for name, xmin, ymin, xmax, ymax in objects:
        obj = ET.SubElement(root, "object")
        ET.SubElement(obj, "name").text = name
        ET.SubElement(obj, "pose").text = "Unspecified"
        ET.SubElement(obj, "truncated").text = "0"
        ET.SubElement(obj, "difficult").text = "0"
        box = ET.SubElement(obj, "bndbox")
        ET.SubElement(box, "xmin").text = str(xmin)
        ET.SubElement(box, "ymin").text = str(ymin)
        ET.SubElement(box, "xmax").text = str(xmax)
        ET.SubElement(box, "ymax").text = str(ymax)
    tree = ET.ElementTree(root)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)


def parse_voc_xml(path: Path) -> tuple[str, int, int, int, list[tuple[str, int, int, int, int]]]:
    tree = ET.parse(path)
    root = tree.getroot()
    fn_el = root.find("filename")
    filename = (fn_el.text or "").strip() if fn_el is not None else path.stem + ".jpg"
    size = root.find("size")
    if size is None:
        raise ValueError(f"缺少 <size>: {path}")
    w = int(size.findtext("width", "0"))
    h = int(size.findtext("height", "0"))
    d = int(size.findtext("depth", "3"))
    objs: list[tuple[str, int, int, int, int]] = []
    for obj in root.findall("object"):
        name_el = obj.find("name")
        name = (name_el.text or "").strip() if name_el is not None else ""
        box = obj.find("bndbox")
        if not name or box is None:
            continue
        xmin = int(float(box.findtext("xmin", "0")))
        ymin = int(float(box.findtext("ymin", "0")))
        xmax = int(float(box.findtext("xmax", "0")))
        ymax = int(float(box.findtext("ymax", "0")))
        objs.append((name, xmin, ymin, xmax, ymax))
    return filename, w, h, d, objs


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def find_image_for_stem(images_dir: Path, stem: str) -> Path | None:
    for ext in IMAGE_EXTS:
        p = images_dir / f"{stem}{ext}"
        if p.is_file():
            return p
    for p in images_dir.iterdir():
        if p.is_file() and p.stem.lower() == stem.lower() and p.suffix.lower() in IMAGE_EXTS:
            return p
    return None


def convert_yolo_dir_to_voc(
    images_dir: Path,
    labels_dir: Path,
    out_ann_dir: Path,
    classes: list[str] | None,
    log: Callable[[str], None],
) -> tuple[int, int]:
    ok, skip = 0, 0
    for txt in sorted(labels_dir.glob("*.txt")):
        stem = txt.stem
        img_path = find_image_for_stem(images_dir, stem)
        if not img_path:
            log(f"[跳过] 无对应图片: {stem}")
            skip += 1
            continue
        try:
            with Image.open(img_path) as im:
                iw, ih = im.size
                mode = im.mode
            depth = 3 if mode != "L" else 1
            rows = yolo_txt_to_boxes(txt, iw, ih)
            objects: list[tuple[str, int, int, int, int]] = []
            for cid, cx, cy, bw, bh in rows:
                name = class_name_from_id(cid, classes)
                x1, y1, x2, y2 = yolo_norm_to_voc_pixel(cx, cy, bw, bh, iw, ih)
                objects.append((name, x1, y1, x2, y2))
            out_xml = out_ann_dir / f"{stem}.xml"
            write_voc_xml(out_xml, img_path.name, iw, ih, depth, objects)
            ok += 1
        except Exception as e:  # noqa: BLE001
            log(f"[错误] {txt.name}: {e}")
            skip += 1
    return ok, skip


def infer_voc_name_to_id(ann_dir: Path) -> tuple[dict[str, int], str]:
    """无 classes.txt 时：若 <name> 均为非负整数字符串则直接作 id，否则按名称排序分配 0..n-1。"""
    names: set[str] = set()
    for xml_path in ann_dir.glob("*.xml"):
        try:
            _, _, _, _, objs = parse_voc_xml(xml_path)
            for name, *_ in objs:
                if name:
                    names.add(name)
        except Exception:
            continue
    if not names:
        return {}, "无 classes.txt：未在 XML 中发现类别名"
    if all(n.isdigit() for n in names):
        return {n: int(n) for n in names}, "无 classes.txt：VOC <name> 为数字，直接作为 YOLO 类别 id"
    ordered = sorted(names)
    m = {n: i for i, n in enumerate(ordered)}
    return m, f"无 classes.txt：按名称排序分配 id（共 {len(ordered)} 类）"


def convert_voc_dir_to_yolo(
    ann_dir: Path,
    images_dir: Path,
    out_labels_dir: Path,
    classes: list[str] | None,
    log: Callable[[str], None],
) -> tuple[int, int]:
    if classes:
        name_to_id: dict[str, int] = {n: i for i, n in enumerate(classes)}
    else:
        name_to_id, hint = infer_voc_name_to_id(ann_dir)
        log(hint)
    ok, skip = 0, 0
    for xml_path in sorted(ann_dir.glob("*.xml")):
        try:
            filename, iw, ih, _d, objs = parse_voc_xml(xml_path)
            stem = Path(filename).stem
            img_path = find_image_for_stem(images_dir, stem)
            if img_path:
                with Image.open(img_path) as im:
                    iw, ih = im.size
            lines: list[str] = []
            for name, xmin, ymin, xmax, ymax in objs:
                cid = class_id_from_name(name, name_to_id)
                cx, cy, nw, nh = voc_pixel_to_yolo_norm(xmin, ymin, xmax, ymax, iw, ih)
                if nw <= 0 or nh <= 0:
                    continue
                lines.append(f"{cid} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")
            out_txt = out_labels_dir / f"{stem}.txt"
            out_txt.parent.mkdir(parents=True, exist_ok=True)
            out_txt.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
            ok += 1
        except Exception as e:  # noqa: BLE001
            log(f"[错误] {xml_path.name}: {e}")
            skip += 1
    return ok, skip


def collect_voc_class_names(ann_dir: Path) -> list[str]:
    names: set[str] = set()
    for xml_path in ann_dir.glob("*.xml"):
        try:
            _, _, _, _, objs = parse_voc_xml(xml_path)
            for name, *_ in objs:
                if name:
                    names.add(name)
        except Exception:
            continue
    return sorted(names)
