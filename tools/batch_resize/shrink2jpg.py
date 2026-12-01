#!/usr/bin/env python3
"""
批量处理图片：宽度 > 800 的等比缩到 800，其余保持原尺寸；统一转成 JPG 存到输出目录。

用法:
    python shrink2jpg.py ./input ./output
    python shrink2jpg.py ./input ./output --recursive --quality 85
"""

import argparse
from pathlib import Path

from PIL import Image, ImageOps

MAX_WIDTH = 800
JPEG_QUALITY = 90
# 支持的输入扩展名（HEIC/AVIF 需要额外安装 pillow-heif 等）
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff",
            ".webp", ".ppm", ".pgm", ".pnm"}


def to_rgb(im: Image.Image) -> Image.Image:
    """把任意模式转成 RGB，透明区域用白底填充。"""
    has_alpha = im.mode in ("RGBA", "LA") or (
        im.mode == "P" and "transparency" in im.info
    )
    if has_alpha:
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[-1])
        return bg
    if im.mode != "RGB":
        return im.convert("RGB")
    return im


def convert_one(src: Path, dst: Path, max_width: int, quality: int) -> None:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)      # 按 EXIF 方向摆正（手机照片）
        im.load()                              # GIF 等多帧图只取第一帧

        # 只在超宽时缩放，等比计算高度
        if im.width > max_width:
            new_h = max(1, round(im.height * max_width / im.width))
            im = im.resize((max_width, new_h), Image.LANCZOS)

        im = to_rgb(im)

        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)


def unique_path(path: Path) -> Path:
    """避免重名覆盖：a.jpg 已存在就变成 a_1.jpg。"""
    if not path.exists():
        return path
    i = 1
    while True:
        cand = path.with_name(f"{path.stem}_{i}.jpg")
        if not cand.exists():
            return cand
        i += 1


def main():
    ap = argparse.ArgumentParser(description="批量缩放并转 JPG")
    ap.add_argument("src_dir", type=Path, help="源目录")
    ap.add_argument("dst_dir", type=Path, help="输出目录")
    ap.add_argument("-w", "--width", type=int, default=MAX_WIDTH,
                    help=f"最大宽度（默认 {MAX_WIDTH}）")
    ap.add_argument("-q", "--quality", type=int, default=JPEG_QUALITY,
                    help=f"JPEG 质量 1-100（默认 {JPEG_QUALITY}）")
    ap.add_argument("-r", "--recursive", action="store_true",
                    help="递归处理子目录，并保持相对目录结构")
    args = ap.parse_args()

    src_dir: Path = args.src_dir
    dst_dir: Path = args.dst_dir
    if not src_dir.is_dir():
        ap.error(f"源目录不存在: {src_dir}")

    pattern = "**/*" if args.recursive else "*"
    files = sorted(p for p in src_dir.glob(pattern)
                   if p.is_file() and p.suffix.lower() in IMG_EXTS)

    if not files:
        print("没有找到图片文件。")
        return

    ok = fail = 0
    for src in files:
        rel = src.relative_to(src_dir)
        dst = unique_path(dst_dir / rel.with_suffix(".jpg"))
        try:
            convert_one(src, dst, args.width, args.quality)
            print(f"✓ {src}  ->  {dst}")
            ok += 1
        except Exception as e:
            print(f"✗ {src}: {e}")
            fail += 1

    print(f"\n完成：成功 {ok} 个，失败 {fail} 个。")


if __name__ == "__main__":
    main()