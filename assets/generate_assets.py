from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).resolve().parent
ORANGE = (255, 116, 28)
AMBER = (255, 154, 82)
WHITE = (244, 241, 238)
MUTED = (153, 153, 153)


def load_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        candidates = [
            Path(r"C:\Windows\Fonts\CascadiaMono.ttf"),
            Path(r"C:\Windows\Fonts\consola.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
        ]
    else:
        candidates = [
            Path(r"C:\Windows\Fonts\bahnschrift.ttf"),
            Path(r"C:\Windows\Fonts\arial.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ]

    for candidate in candidates:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default(size=size)


def add_glow(
    image: Image.Image,
    bounds: tuple[int, int, int, int],
    color: tuple[int, int, int],
    blur: int,
    alpha: int,
) -> None:
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(bounds, fill=(*color, alpha))
    image.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))


def make_background(width: int, height: int, seed: int) -> Image.Image:
    image = Image.new("RGBA", (width, height), (8, 8, 8, 255))
    add_glow(image, (width * 0.48, height * 0.02, width * 0.98, height * 0.98),
             (110, 38, 9), 110, 85)

    grid = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(grid)
    for x in range(24, width, 80):
        draw.line((x, 0, x, height), fill=(255, 116, 28, 7), width=1)
    draw.line((0, height - 38, width, height - 38),
              fill=(255, 116, 28, 22), width=1)
    image.alpha_composite(grid)

    rng = random.Random(seed)
    stars = Image.new("RGBA", image.size, (0, 0, 0, 0))
    star_draw = ImageDraw.Draw(stars)
    for _ in range(72):
        x = rng.randint(8, width - 8)
        y = rng.randint(8, height - 8)
        radius = rng.choice((1, 1, 1, 2))
        star_draw.ellipse((x - radius, y - radius, x + radius, y + radius),
                          fill=(255, 196, 146, rng.randint(18, 74)))
    image.alpha_composite(stars)
    return image


def make_orb(radius: int, phase: float) -> Image.Image:
    diameter = radius * 2 + 1
    orb = Image.new("RGBA", (diameter, diameter), (0, 0, 0, 0))
    pixels = orb.load()
    light = (-0.44, -0.51, 0.74)
    half_length = math.sqrt(light[0] ** 2 + light[1] ** 2 + (light[2] + 1) ** 2)
    half = (light[0] / half_length, light[1] / half_length,
            (light[2] + 1) / half_length)

    for py in range(diameter):
        ny = (py - radius) / radius
        for px in range(diameter):
            nx = (px - radius) / radius
            distance = nx * nx + ny * ny
            if distance >= 1:
                continue

            nz = math.sqrt(1 - distance)
            diffuse = max(0.0, nx * light[0] + ny * light[1] + nz * light[2])
            specular = max(
                0.0, nx * half[0] + ny * half[1] + nz * half[2]
            ) ** 34
            bands = max(
                0.0,
                math.cos((nx * math.cos(phase) + ny * 0.58
                          + nx * math.sin(phase) * 0.34) * 11),
            ) ** 16
            rim = (1 - nz) ** 3

            red = min(255, int(25 + diffuse * 173 + specular * 218
                               + bands * 72 + rim * 44))
            green = min(255, int(7 + diffuse * 56 + specular * 166
                                 + bands * 45 + rim * 15))
            blue = min(255, int(3 + diffuse * 17 + specular * 107
                                + bands * 12 + rim * 5))
            pixels[px, py] = (red, green, blue, 255)
    return orb


def draw_hero_frame(frame_index: int, total_frames: int) -> Image.Image:
    width, height = 1200, 480
    phase = 2 * math.pi * frame_index / total_frames
    image = make_background(width, height, 641)
    cx = int(932 + math.sin(phase) * 12)
    cy = int(234 + math.cos(phase * 2) * 4)
    ring_box = (cx - 248, cy - 84, cx + 248, cy + 84)

    glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse(ring_box, outline=(255, 88, 18, 80), width=8)
    glow_draw.ellipse((cx - 225, cy - 73, cx + 225, cy + 73),
                      outline=(255, 155, 64, 40), width=2)
    image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(9)))
    image.alpha_composite(glow)

    orb_radius = 149
    add_glow(image, (cx - orb_radius - 22, cy - orb_radius - 22,
                     cx + orb_radius + 22, cy + orb_radius + 22),
             (255, 82, 17), 27, 105)
    image.alpha_composite(make_orb(orb_radius, phase),
                          (cx - orb_radius, cy - orb_radius))

    orbit_front = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(orbit_front).arc(
        ring_box, start=195 + math.sin(phase) * 4, end=345 + math.sin(phase) * 4,
        fill=(255, 154, 82, 205), width=3,
    )
    image.alpha_composite(orbit_front)

    particle_layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    particle_draw = ImageDraw.Draw(particle_layer)
    for index in range(7):
        angle = phase + index * (2 * math.pi / 7)
        x = cx + math.cos(angle) * 248
        y = cy + math.sin(angle) * 84
        radius = 2 if index % 2 else 3
        particle_draw.ellipse((x - radius, y - radius, x + radius, y + radius),
                              fill=(255, 183, 118, 205))
    image.alpha_composite(particle_layer.filter(ImageFilter.GaussianBlur(7)))
    image.alpha_composite(particle_layer)

    draw = ImageDraw.Draw(image)
    mono = load_font(15, mono=True)
    subtitle = load_font(18, mono=True)
    title = load_font(58)
    small = load_font(12, mono=True)

    draw.text((76, 82), "K / 01     SOFTWARE  ·  SYSTEMS  ·  INTERACTION",
              font=mono, fill=(*ORANGE, 225))

    title_layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(title_layer).text((72, 173), "KARTHIK PRABHU", font=title,
                                     fill=(255, 116, 28, 125))
    image.alpha_composite(title_layer.filter(ImageFilter.GaussianBlur(14)))
    draw = ImageDraw.Draw(image)
    draw.text((72, 173), "KARTHIK PRABHU", font=title, fill=(*WHITE, 255))

    draw.rounded_rectangle((76, 264, 112, 267), radius=2, fill=(*ORANGE, 255))
    draw.text((76, 282), "DIGITAL ARCHITECT", font=subtitle, fill=(*AMBER, 255))
    draw.text((76, 316), "STUDENT DEVELOPER", font=mono, fill=(*MUTED, 255))
    draw.text((76, 385), "BUILDING BEYOND LIMITS", font=small,
              fill=(*ORANGE, 230))
    draw.text((76, 438), "KARTHIKPRABHU641-CREATOR  /  EST. IN CURIOSITY",
              font=small, fill=(153, 153, 153, 155))

    sweep_x = int(82 + (frame_index % 24) * 17)
    draw.line((sweep_x, 170, sweep_x, 240), fill=(255, 116, 28, 32), width=1)
    return image.convert("RGB")


def terminal_frame(lines: list[tuple[str, bool]], typing_text: str,
                   cursor_on: bool) -> Image.Image:
    width, height = 1100, 430
    image = Image.new("RGBA", (width, height), (8, 8, 8, 255))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((14, 14, width - 14, height - 14), radius=16,
                           fill=(12, 12, 12, 255), outline=(81, 45, 25, 255),
                           width=2)
    draw.rounded_rectangle((15, 15, width - 15, 67), radius=15,
                           fill=(21, 19, 18, 255))
    draw.rectangle((15, 52, width - 15, 68), fill=(21, 19, 18, 255))

    for index, color in enumerate(((255, 90, 50), (255, 166, 56), (92, 83, 75))):
        x = 40 + index * 22
        draw.ellipse((x, 35, x + 10, 45), fill=(*color, 230))

    font = load_font(18, mono=True)
    body = load_font(21, mono=True)
    muted = load_font(14, mono=True)
    draw.text((width - 348, 31), "K / TERMINAL   ·   PROFILE.SYS",
              font=muted, fill=(185, 140, 108, 255))
    draw.line((38, 82, 38, 375), fill=(117, 55, 22, 130), width=2)
    draw.text((60, 82), "SESSION 001  /  LOCAL ENVIRONMENT",
              font=muted, fill=(153, 111, 81, 220))

    y = 108
    for text, is_command in lines:
        color = ORANGE if is_command else WHITE
        draw.text((64, y), text, font=body, fill=(*color, 255))
        y += 30

    current_y = y
    cursor_x = 64
    if typing_text:
        color = ORANGE if typing_text.startswith("$") else WHITE
        draw.text((64, current_y), typing_text, font=body, fill=(*color, 255))
        cursor_x += draw.textlength(typing_text, font=body) + 3
    if cursor_on:
        draw.rounded_rectangle((cursor_x, current_y + 3, cursor_x + 10,
                                current_y + 26), radius=2, fill=(*ORANGE, 255))

    draw.text((64, 385), "TTY: CONNECTED", font=muted,
              fill=(117, 117, 117, 220))
    draw.text((width - 238, 385), "BUILD  /  IN PROGRESS",
              font=muted, fill=(*ORANGE, 230))
    return image.convert("RGB")


def make_terminal_frames() -> list[Image.Image]:
    script = [
        ("$ whoami", True),
        ("Karthik Prabhu", False),
        ("$ cat developer-profile.txt", True),
        ("Engineering Student", False),
        ("Software Developer", False),
        ("Creative Thinker", False),
        ("$ echo Building the future...", True),
        ("BUILDING THE FUTURE...", False),
    ]
    frames: list[Image.Image] = []
    completed: list[tuple[str, bool]] = []
    frame_index = 0

    for text, is_command in script:
        step = 2 if is_command else 4
        for length in range(step, len(text) + step, step):
            visible = text[:length]
            frames.append(terminal_frame(completed, visible, frame_index % 2 == 0))
            frame_index += 1
        completed.append((text, is_command))
        for _ in range(2 if is_command else 1):
            frames.append(terminal_frame(completed, "", frame_index % 2 == 0))
            frame_index += 1

    for _ in range(12):
        frames.append(terminal_frame(completed, "", frame_index % 2 == 0))
        frame_index += 1
    return frames


def save_gif(frames: list[Image.Image], path: Path, duration: int) -> None:
    if not frames:
        raise ValueError(f"No frames were generated for {path.name}")

    def compact(frame: Image.Image) -> Image.Image:
        if frame.width > 1000:
            height = round(frame.height * 1000 / frame.width)
            return frame.resize((1000, height), Image.Resampling.LANCZOS)
        return frame

    frames = [compact(frame) for frame in frames]
    palette = frames[0].convert("P", palette=Image.Palette.ADAPTIVE, colors=96)
    quantized = [palette]
    quantized.extend(
        frame.quantize(palette=palette, dither=Image.Dither.NONE)
        for frame in frames[1:]
    )
    quantized[0].save(
        path,
        save_all=True,
        append_images=quantized[1:],
        duration=duration,
        loop=0,
        optimize=True,
        disposal=1,
    )


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    hero_frames = [draw_hero_frame(index, 36) for index in range(36)]
    save_gif(hero_frames, ASSETS / "hero.gif", duration=90)
    save_gif(make_terminal_frames(), ASSETS / "terminal.gif", duration=70)
    print(f"Generated {ASSETS / 'hero.gif'}")
    print(f"Generated {ASSETS / 'terminal.gif'}")


if __name__ == "__main__":
    main()
