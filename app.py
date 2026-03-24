# -*- coding: utf-8 -*-
"""YOLO / VOC 格式互转 — 简易 tkinter 界面。"""

from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from converter import (
    collect_voc_class_names,
    convert_voc_dir_to_yolo,
    convert_yolo_dir_to_voc,
    load_classes,
)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("YOLO ↔ VOC 标注互转")
        self.minsize(520, 420)
        self.geometry("640x480")

        self.var_mode = tk.StringVar(value="yolo2voc")
        self.var_images = tk.StringVar()
        self.var_labels = tk.StringVar()
        self.var_out = tk.StringVar()
        self.var_classes = tk.StringVar()

        pad = {"padx": 8, "pady": 4}
        f_top = ttk.LabelFrame(self, text="转换方向")
        f_top.pack(fill=tk.X, **pad)
        ttk.Radiobutton(f_top, text="YOLO → VOC（.txt → .xml）", variable=self.var_mode, value="yolo2voc").pack(
            anchor=tk.W, padx=8, pady=2
        )
        ttk.Radiobutton(f_top, text="VOC → YOLO（.xml → .txt）", variable=self.var_mode, value="voc2yolo").pack(
            anchor=tk.W, padx=8, pady=2
        )

        f_dir = ttk.LabelFrame(self, text="目录")
        f_dir.pack(fill=tk.X, **pad)
        self._row(f_dir, "图片文件夹:", self.var_images, self._browse_dir_images)
        self._row(f_dir, "标签文件夹:", self.var_labels, self._browse_dir_labels)
        self._row(f_dir, "输出文件夹:", self.var_out, self._browse_dir_out)

        f_cls = ttk.LabelFrame(
            self,
            text="classes.txt（可选，每行一类=id 顺序）。留空：YOLO→VOC 的 <name> 为 0、1、2…；"
            "VOC→YOLO 若 <name> 全为数字则作 id，否则按名称排序编号",
        )
        f_cls.pack(fill=tk.X, **pad)
        row = ttk.Frame(f_cls)
        row.pack(fill=tk.X, padx=6, pady=4)
        ttk.Entry(row, textvariable=self.var_classes).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(row, text="浏览…", command=self._browse_classes).pack(side=tk.LEFT, padx=(6, 0))
        ttk.Button(row, text="从 VOC 生成", command=self._gen_classes_from_voc).pack(side=tk.LEFT, padx=(6, 0))

        f_act = ttk.Frame(self)
        f_act.pack(fill=tk.X, **pad)
        self.btn_run = ttk.Button(f_act, text="开始转换", command=self._on_run)
        self.btn_run.pack(padx=8, pady=8)

        ttk.Label(self, text="日志").pack(anchor=tk.W, padx=8)
        self.log = scrolledtext.ScrolledText(self, height=12, state=tk.DISABLED, font=("Consolas", 9))
        self.log.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

    def _row(self, parent: ttk.Frame, label: str, var: tk.StringVar, cmd) -> None:
        r = ttk.Frame(parent)
        r.pack(fill=tk.X, padx=6, pady=2)
        ttk.Label(r, text=label, width=12).pack(side=tk.LEFT)
        ttk.Entry(r, textvariable=var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(r, text="浏览…", command=cmd).pack(side=tk.LEFT, padx=(6, 0))

    def _browse_dir_images(self) -> None:
        p = filedialog.askdirectory(title="选择图片文件夹")
        if p:
            self.var_images.set(p)

    def _browse_dir_labels(self) -> None:
        p = filedialog.askdirectory(title="选择标签文件夹")
        if p:
            self.var_labels.set(p)

    def _browse_dir_out(self) -> None:
        p = filedialog.askdirectory(title="选择输出文件夹")
        if p:
            self.var_out.set(p)

    def _browse_classes(self) -> None:
        p = filedialog.askopenfilename(
            title="选择 classes.txt",
            filetypes=[("文本", "*.txt"), ("全部", "*.*")],
        )
        if p:
            self.var_classes.set(p)

    def _gen_classes_from_voc(self) -> None:
        ann = self.var_labels.get().strip()
        if not ann:
            messagebox.showwarning("提示", "请先在「标签文件夹」中选择 VOC 的 Annotations 目录（含 .xml）。")
            return
        ann_path = Path(ann)
        if not ann_path.is_dir():
            messagebox.showerror("错误", "标签文件夹不存在。")
            return
        names = collect_voc_class_names(ann_path)
        if not names:
            messagebox.showinfo("结果", "未从 XML 中解析到任何类别。")
            return
        out = filedialog.asksaveasfilename(
            title="保存 classes.txt",
            defaultextension=".txt",
            filetypes=[("文本", "*.txt")],
        )
        if not out:
            return
        Path(out).write_text("\n".join(names) + "\n", encoding="utf-8")
        self.var_classes.set(out)
        messagebox.showinfo("完成", f"已写入 {len(names)} 个类别到:\n{out}")

    def _append_log(self, s: str) -> None:
        self.log.configure(state=tk.NORMAL)
        self.log.insert(tk.END, s + "\n")
        self.log.see(tk.END)
        self.log.configure(state=tk.DISABLED)

    def _on_run(self) -> None:
        imgs = self.var_images.get().strip()
        lbls = self.var_labels.get().strip()
        out = self.var_out.get().strip()
        cls_path = self.var_classes.get().strip()
        if not imgs or not lbls or not out:
            messagebox.showwarning("提示", "请填写图片文件夹、标签文件夹和输出文件夹。")
            return
        ip, lp, op = Path(imgs), Path(lbls), Path(out)
        if not ip.is_dir() or not lp.is_dir():
            messagebox.showerror("错误", "图片或标签路径不是有效文件夹。")
            return
        classes: list[str] | None = None
        if cls_path:
            cp = Path(cls_path)
            if not cp.is_file():
                messagebox.showerror("错误", "classes.txt 路径不是有效文件。")
                return
            try:
                loaded = load_classes(cp)
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("错误", f"读取 classes.txt 失败: {e}")
                return
            if loaded:
                classes = loaded

        mode = self.var_mode.get()
        self.btn_run.configure(state=tk.DISABLED)

        def work() -> None:
            try:
                if mode == "yolo2voc":
                    ann_out = op / "Annotations"
                    self.after(0, lambda: self._append_log("YOLO → VOC 开始…"))
                    ok, sk = convert_yolo_dir_to_voc(
                        ip, lp, ann_out, classes, lambda m: self.after(0, lambda x=m: self._append_log(x))
                    )
                    self.after(0, lambda: self._append_log(f"完成: 成功 {ok}，跳过/失败 {sk}。XML → {ann_out}"))
                else:
                    labels_out = op / "labels"
                    self.after(0, lambda: self._append_log("VOC → YOLO 开始…"))
                    ok, sk = convert_voc_dir_to_yolo(
                        lp, ip, labels_out, classes, lambda m: self.after(0, lambda x=m: self._append_log(x))
                    )
                    self.after(0, lambda: self._append_log(f"完成: 成功 {ok}，跳过/失败 {sk}。TXT → {labels_out}"))
            finally:
                self.after(0, lambda: self.btn_run.configure(state=tk.NORMAL))

        threading.Thread(target=work, daemon=True).start()


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
