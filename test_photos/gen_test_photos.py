"""生成模拟旅游照片的测试图片"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random
import math

W, H = 1920, 1080  # 横屏拍摄的照片

SCENES = [
    {"name": "海边日落", "sky": (255, 140, 60), "ground": (30, 80, 160), "accent": (255, 200, 80)},
    {"name": "古镇小巷", "sky": (180, 200, 220), "ground": (120, 90, 70), "accent": (200, 60, 40)},
    {"name": "山间云海", "sky": (100, 150, 220), "ground": (50, 120, 60), "accent": (255, 255, 255)},
    {"name": "夜市灯火", "sky": (20, 15, 40), "ground": (60, 40, 30), "accent": (255, 180, 50)},
    {"name": "樱花小路", "sky": (200, 220, 255), "ground": (80, 130, 60), "accent": (255, 180, 200)},
]


def lerp_color(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def draw_scene(scene, idx):
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)

    sky = scene["sky"]
    ground = scene["ground"]
    accent = scene["accent"]

    # 渐变天空
    for y in range(H // 2):
        t = y / (H // 2)
        lighter = lerp_color((240, 240, 255), sky, t)
        draw.line([(0, y), (W, y)], fill=lighter)

    # 渐变地面
    for y in range(H // 2, H):
        t = (y - H // 2) / (H // 2)
        c = lerp_color(ground, lerp_color(ground, (30, 30, 30), 0.5), t)
        draw.line([(0, y), (W, y)], fill=c)

    # 随机装饰元素
    random.seed(idx * 42)
    for _ in range(random.randint(5, 15)):
        x = random.randint(0, W)
        y = random.randint(0, H)
        r = random.randint(10, 80)
        alpha_color = lerp_color(accent, sky, random.random() * 0.5)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=alpha_color)

    # 地平线上的剪影
    for _ in range(random.randint(3, 8)):
        x = random.randint(100, W - 100)
        bw = random.randint(30, 100)
        bh = random.randint(40, 200)
        y = H // 2 - bh
        dark = lerp_color(ground, (0, 0, 0), 0.7)
        draw.rectangle([x, y, x + bw, y + bh], fill=dark)

    # 轻微模糊让它更像照片
    img = img.filter(ImageFilter.GaussianBlur(radius=2))

    return img


def main():
    for i, scene in enumerate(SCENES):
        img = draw_scene(scene, i)
        fname = f"photo_{i+1:02d}_{scene['name']}.jpg"
        img.save(fname, "JPEG", quality=90)
        print(f"  生成: {fname}")

    print(f"\n共生成 {len(SCENES)} 张测试照片")


if __name__ == "__main__":
    main()
