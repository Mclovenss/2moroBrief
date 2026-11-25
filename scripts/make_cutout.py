import argparse
from pathlib import Path
from PIL import Image, ImageFilter
from rembg import remove, new_session


def _defringe_alpha(img: Image.Image) -> Image.Image:
    """Clean thin matte fringes and semi-transparent background spill on cutout contours."""
    rgba = img.convert("RGBA")
    r, g, b, a = rgba.split()
    # Suppress low-alpha background haze (< 18) and crisp up soft halos
    clean_a = a.point(lambda v: 0 if v < 18 else (255 if v > 235 else round((v - 18) * 255 / 217)))
    # Slight 1px inward choke on extreme fringe noise while keeping smooth antialiasing
    eroded = clean_a.filter(ImageFilter.MinFilter(3))
    blended_a = Image.blend(clean_a, eroded, 0.35)
    return Image.merge("RGBA", (r, g, b, blended_a))


def process_cutout(input_image_path: Path, output_png_path: Path, target_size: int = 1024):
    print(f"Processing cutout from {input_image_path} to {output_png_path}")
    img = Image.open(input_image_path)

    # Prefer higher-precision BiRefNet / ISNet general session when cached, fallback cleanly to u2net
    cutout = None
    for model_name in ("isnet-general-use", "u2net"):
        try:
            session = new_session(model_name)
            cutout = remove(img, session=session, post_process_mask=True)
            break
        except Exception:
            continue
    if cutout is None:
        cutout = remove(img)

    cutout = _defringe_alpha(cutout)

    w, h = cutout.size
    if min(w, h) < target_size:
        scale = target_size / min(w, h)
        new_w, new_h = int(w * scale), int(h * scale)
        cutout = cutout.resize((new_w, new_h), Image.Resampling.LANCZOS)

    alpha = cutout.getchannel("A")
    bbox = alpha.point(lambda v: 255 if v >= 16 else 0).getbbox()
    if bbox:
        bw = bbox[2] - bbox[0]
        bh = bbox[3] - bbox[1]
        canvas_dim = max(cutout.width, cutout.height, target_size)
        pad_dim = int(max(bw, bh) * 1.25)
        final_dim = max(canvas_dim, pad_dim, 1024)

        canvas = Image.new("RGBA", (final_dim, final_dim), (0, 0, 0, 0))
        paste_x = (final_dim - cutout.width) // 2
        paste_y = (final_dim - cutout.height) // 2
        canvas.paste(cutout, (paste_x, paste_y), cutout)
        cutout = canvas

    output_png_path.parent.mkdir(parents=True, exist_ok=True)
    cutout.save(output_png_path, "PNG")

    alpha = cutout.getchannel("A")
    hist = alpha.histogram()
    pixels = cutout.width * cutout.height
    trans_ratio = hist[0] / pixels
    solid_ratio = sum(hist[128:]) / pixels
    bbox = alpha.getbbox()

    print(f"Cutout saved: {cutout.size}, trans_ratio={trans_ratio:.2f}, solid_ratio={solid_ratio:.2f}, bbox={bbox}")
    assert trans_ratio >= 0.1, f"Transparency ratio too low: {trans_ratio:.2f} < 0.1"
    assert solid_ratio >= 0.05, f"Solid ratio too low: {solid_ratio:.2f} < 0.05"
    assert min(cutout.size) >= 1024, f"Min dimension < 1024: {cutout.size}"
    if bbox:
        assert bbox[0] > 0 and bbox[1] > 0 and bbox[2] < cutout.width and bbox[3] < cutout.height, "Cutout touches edge!"
    print("Cutout validation PASSED!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    process_cutout(args.input, args.output)
