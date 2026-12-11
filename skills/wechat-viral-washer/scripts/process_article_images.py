import argparse
import os
import re
import shutil
import urllib.parse
import urllib.request
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation


def find_circle_exact(arr, x0, x1, y0, y1):
    if y0 >= y1:
        return None
    sub = arr[y0:y1, x0:x1]
    diff = np.max(np.abs(sub - [34, 34, 38]), axis=-1)
    ys, xs = np.where(diff > 18)
    if len(xs) < 150:
        return None
    xmin, xmax = np.percentile(xs, 1), np.percentile(xs, 99)
    ymin, ymax = np.percentile(ys, 1), np.percentile(ys, 99)
    cx = (xmin + xmax) / 2.0 + x0
    cy = (ymin + ymax) / 2.0 + y0
    rad = ((xmax - xmin) + (ymax - ymin)) / 4.0
    return (cx, cy, rad)


def find_top_meta_y(arr):
    h, w, _ = arr.shape
    for y in range(130, h - 140):
        row_left = arr[y - 5 : y + 5, 188:350]
        row_gap = arr[y - 5 : y + 5, 675:775]
        row_icon = arr[y - 5 : y + 5, 995:1042]
        left_active = np.sum(np.max(np.abs(row_left - [34, 34, 38]), axis=-1) > 25)
        gap_active = np.sum(np.max(np.abs(row_gap - [34, 34, 38]), axis=-1) > 25)
        icon_active = np.sum(np.max(np.abs(row_icon - [34, 34, 38]), axis=-1) > 30)
        if left_active > 50 and gap_active == 0 and icon_active > 20:
            return y + 12
    return None


def is_dark_mode_image(arr):
    # Check median border/background luminance
    h, w, _ = arr.shape
    sample = arr[:40, :40]
    return np.median(sample) < 65


def convert_img(src_path, dst_path, remove_wm=True, clean_dislike_patch=None):
    im = Image.open(src_path).convert("RGB")
    w, h = im.size
    arr = np.array(im, dtype=np.float32)

    if not is_dark_mode_image(arr):
        # Light card (e.g. cover card or WeChat light chat): only remove bottom-right watermark if requested
        if remove_wm:
            bg_color = np.median(arr[max(0, h - 80) : max(1, h - 50), max(0, w - 200) : max(1, w - 20)], axis=(0, 1))
            arr[h - 45 :, w - 165 :] = bg_color
        Image.fromarray(arr.astype(np.uint8)).save(dst_path, quality=95)
        return None

    orig_arr = arr.copy()
    has_left_avatar = find_circle_exact(orig_arr, 30, 170, 15, min(h - 10, 165)) is not None
    top_meta_y = find_top_meta_y(orig_arr) if (has_left_avatar and h > 350) else None

    if remove_wm:
        arr[h - 34 :, 933:1068] = [31, 31, 35]

    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    sat = max_c - min_c
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Threshold at lum=44.0 so all dark background maps to pure white 255.0
    t = np.clip((lum - 44.0) / (220.0 - 44.0), 0.0, 1.0)
    inv_lum = 255.0 - t * (255.0 - 38.0)
    out = np.stack([inv_lum, inv_lum, inv_lum], axis=-1)

    yy, xx = np.ogrid[:h, :w]

    # 1. '作者' red pill
    red_pill_zone = (xx > 280) & (xx < 520) & (r - g > 14) & (r > 50)
    red_pill_dilated = binary_dilation(red_pill_zone, iterations=6) if np.sum(red_pill_zone) > 200 else red_pill_zone
    if np.sum(red_pill_zone) > 200:
        alpha_text = np.clip((r - 72.0) / (215.0 - 72.0), 0.0, 1.0)
        pill_r = np.full_like(r, 255.0)
        pill_g = 236.0 * (1.0 - alpha_text) + 36.0 * alpha_text
        pill_b = 240.0 * (1.0 - alpha_text) + 66.0 * alpha_text
        pill_rgb = np.stack([pill_r, pill_g, pill_b], axis=-1)
        out[red_pill_zone] = pill_rgb[red_pill_zone]

    # 2. Inline emojis & red wavy underlines
    is_colorful = (sat > 28) & (~red_pill_dilated) & (xx > 280 if has_left_avatar else xx > 0)
    if np.any(is_colorful):
        if has_left_avatar:
            emoji_zone = binary_dilation(is_colorful, iterations=10) & (~red_pill_dilated) & (lum > 46)
            out[emoji_zone] = orig_arr[emoji_zone]
        else:
            c_weight = np.clip((sat - 20.0) / 25.0, 0.0, 1.0)[..., None]
            out = out * (1.0 - c_weight) + arr * c_weight

    # 3. Restore circular avatars
    if has_left_avatar:
        avatars = []
        c1 = find_circle_exact(orig_arr, 30, 170, 15, min(h - 10, 165))
        if c1:
            avatars.append(c1)
        if top_meta_y is not None:
            c2 = find_circle_exact(orig_arr, 184, 272, top_meta_y + 45, min(h - 40, top_meta_y + 165))
            if c2:
                avatars.append(c2)
        for cx, cy, rad in avatars:
            dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            bg_dist = np.max(np.abs(orig_arr - [35, 35, 39]), axis=-1)
            edge_alpha = np.clip((bg_dist - 14.0) / 20.0, 0.0, 1.0)
            circle_alpha = np.where(
                dist < rad - 2.2,
                1.0,
                np.where(dist <= rad + 1.5, edge_alpha * np.clip((rad + 1.5 - dist) / 3.7, 0.0, 1.0), 0.0),
            )[..., None]
            out = out * (1.0 - circle_alpha) + orig_arr * circle_alpha

    # 4. Repair bottom-right dislike icon if needed
    if remove_wm and clean_dislike_patch is not None and has_left_avatar:
        bottom_strip = out[max(0, h - 95) : h, 770:920, 0]
        hy_rel, hx_rel = np.where(bottom_strip < 200)
        if len(hy_rel) > 20:
            heart_cy = int((np.min(hy_rel) + np.max(hy_rel)) / 2.0) + max(0, h - 95)
            ph, pw, _ = clean_dislike_patch.shape
            y0 = heart_cy - ph // 2
            x0 = 1014 - pw // 2
            if y0 >= 0 and y0 + ph <= h and x0 >= 0 and x0 + pw <= w:
                out[y0 : y0 + ph, x0 : x0 + pw] = clean_dislike_patch

    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(dst_path, quality=95)
    return out


def generate_covers(out_dir):
    cw, ch = 1410, 600
    p1 = os.path.join(out_dir, "01.jpg")
    p2 = os.path.join(out_dir, "02.jpg")
    if os.path.exists(p1):
        im1 = Image.open(p1).convert("RGB")
        bg = im1.getpixel((20, 20))
        canvas1 = Image.new("RGB", (cw, ch), bg)
        new_h = 560
        new_w = int(im1.width * (new_h / im1.height))
        res1 = im1.resize((new_w, new_h), Image.LANCZOS)
        canvas1.paste(res1, ((cw - new_w) // 2, (ch - new_h) // 2))
        canvas1.save(os.path.join(out_dir, "封面_01_原帖大字卡.jpg"), quality=95)

    if os.path.exists(p2):
        im2 = Image.open(p2).convert("RGB")
        bg2 = im2.getpixel((20, 20))
        canvas2 = Image.new("RGB", (cw, ch), bg2)
        new_h2 = 560
        new_w2 = int(im2.width * (new_h2 / im2.height))
        if new_w2 > cw - 40:
            new_w2 = cw - 40
            new_h2 = int(im2.height * (new_w2 / im2.width))
        res2 = im2.resize((new_w2, new_h2), Image.LANCZOS)
        canvas2.paste(res2, ((cw - new_w2) // 2, (ch - new_h2) // 2))
        canvas2.save(os.path.join(out_dir, "封面_02_红线细节版.jpg"), quality=95)

    p3 = os.path.join(out_dir, "03.jpg")
    p7 = os.path.join(out_dir, "07.jpg") if os.path.exists(os.path.join(out_dir, "07.jpg")) else p3
    if os.path.exists(p1) and os.path.exists(p3):
        im1 = Image.open(p1).convert("RGB")
        im3 = Image.open(p3).convert("RGB")
        im7 = Image.open(p7).convert("RGB")
        canvas3 = Image.new("RGB", (cw, ch), (245, 245, 247))
        card_left = im1.resize((540, 560), Image.LANCZOS)
        canvas3.paste(card_left, (40, 20))
        r_top = im3.resize((770, min(280, int(im3.height * 770 / im3.width))), Image.LANCZOS)
        r_bot = im7.resize((770, min(270, int(im7.height * 770 / im7.width))), Image.LANCZOS)
        canvas3.paste(r_top, (600, 20))
        canvas3.paste(r_bot, (600, 315))
        canvas3.save(os.path.join(out_dir, "封面_03_双拼高赞神评版.jpg"), quality=95)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="NetEase article URL")
    parser.add_argument("--out", required=True, help="Output project folder")
    parser.add_argument("--order", default="", help="Comma-separated 1-based indices for final ordering")
    args = parser.parse_args()

    out_dir = args.out
    cn_raw_dir = os.path.join(out_dir, "01_原图")
    white_keep_wm_dir = os.path.join(out_dir, "02_白底保留水印_供手动去水印")
    temp_dir = os.path.join(out_dir, "_temp_raw")
    for d in [out_dir, cn_raw_dir, white_keep_wm_dir, temp_dir]:
        os.makedirs(d, exist_ok=True)

    html = urllib.request.urlopen(
        urllib.request.Request(args.url, headers={"User-Agent": "Mozilla/5.0"}), timeout=10
    ).read().decode("utf-8", "ignore")
    body = html.split("post_body")[1].split("post_statement")[0]
    raw_urls = re.findall(r'https?://nimg\.ws\.126\.net/\?url=([^\x22\x27&]+)', body)

    n = len(raw_urls)
    for i, ru in enumerate(raw_urls, start=1):
        real_u = urllib.parse.unquote(ru)
        urllib.request.urlretrieve(real_u, os.path.join(temp_dir, f"raw_{i:02d}.jpg"))

    if args.order.strip():
        order = [int(x.strip()) for x in args.order.split(",") if x.strip()]
    else:
        order = list(range(1, n + 1))

    # Extract clean dislike patch from the first multi-comment dark image
    clean_patch = None
    for idx in range(1, n + 1):
        p = os.path.join(temp_dir, f"raw_{idx:02d}.jpg")
        out_arr = convert_img(p, os.path.join(temp_dir, "probe.jpg"), remove_wm=True)
        if out_arr is not None and out_arr.shape[0] > 450:
            sub = out_arr[150:260, 984:1044]
            ys_d, xs_d = np.where(sub[:, :, 0] < 200)
            if len(ys_d) > 25:
                cy_d = int((np.min(ys_d) + np.max(ys_d)) / 2) + 150
                cx_d = int((np.min(xs_d) + np.max(xs_d)) / 2) + 984
                clean_patch = out_arr[cy_d - 26 : cy_d + 26, cx_d - 26 : cx_d + 26].copy()
                break

    for new_idx, old_idx in enumerate(order, start=1):
        src = os.path.join(temp_dir, f"raw_{old_idx:02d}.jpg")
        shutil.copy2(src, os.path.join(cn_raw_dir, f"{new_idx:02d}.jpg"))
        convert_img(src, os.path.join(white_keep_wm_dir, f"{new_idx:02d}.jpg"), remove_wm=False)
        convert_img(src, os.path.join(out_dir, f"{new_idx:02d}.jpg"), remove_wm=True, clean_dislike_patch=clean_patch)

    shutil.rmtree(temp_dir, ignore_errors=True)
    generate_covers(out_dir)
    print(f"Successfully processed {len(order)} images and 3 covers in {out_dir}")


if __name__ == "__main__":
    main()
