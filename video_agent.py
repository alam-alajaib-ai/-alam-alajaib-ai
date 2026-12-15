
import json
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1920, 1080
OUTPUT = Path("output")
AUDIO_DIR = OUTPUT / "audio"
VIDEO_DIR = OUTPUT / "videos"

FONT_PATH = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"


def run(command):
    subprocess.run(command, check=True)


def get_audio_duration(path):
    result = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path)
    ])
    return float(result.decode().strip())


def make_background(text, title, number, filename):
    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = image.load()

    for y in range(HEIGHT):
        for x in range(WIDTH):
            shade = int(12 + 25 * (1 - y / HEIGHT))
            pixels[x, y] = (5, shade, shade + 35)

    draw = ImageDraw.Draw(image)

    try:
        font = ImageFont.truetype(FONT_PATH, 85)
        small_font = ImageFont.truetype(FONT_PATH, 42)
    except OSError:
        font = ImageFont.load_default()
        small_font = font

    draw.rounded_rectangle(
        (100, 100, WIDTH - 100, HEIGHT - 100),
        radius=45,
        outline=(45, 130, 165),
        width=4
    )

    draw.text(
        (WIDTH // 2, 260),
        title,
        font=small_font,
        fill=(150, 205, 220),
        anchor="mm",
        direction="rtl"
    )

    lines = textwrap.wrap(text, width=24) or [""]

    # Keep the main text to a maximum of three lines.
    lines = lines[:3]
    y = HEIGHT // 2

    for line in lines:
        draw.text(
            (WIDTH // 2, y),
            line,
            font=font,
            fill=(255, 255, 255),
            anchor="mm",
            direction="rtl"
        )
        y += 115

    draw.text(
        (WIDTH // 2, 900),
        f"ALAM AL AJAIB  |  {number:02d}",
        font=small_font,
        fill=(90, 180, 205),
        anchor="mm"
    )

    image.save(filename)


def create_video(script, audio_path, output_path, index):
    scenes = script.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found")

    audio_duration = get_audio_duration(audio_path)

    weights = [
        max(1, len(scene.get("voiceover", "")))
        for scene in scenes
    ]
    total_weight = sum(weights)

    frames_dir = VIDEO_DIR / f"frames_{index}"
    frames_dir.mkdir(parents=True, exist_ok=True)

    concat_file = frames_dir / "frames.txt"
    lines = []

    for i, scene in enumerate(scenes):
        frame = frames_dir / f"scene_{i:03d}.png"

        make_background(
            scene.get("screen_text", ""),
            script.get("title", "عالم العجائب"),
            i + 1,
            frame
        )

        duration = audio_duration * weights[i] / total_weight

        lines.append(f"file '{frame.resolve()}'")
        lines.append(f"duration {duration:.4f}")

    # Repeat final frame for FFmpeg concat demuxer.
    lines.append(f"file '{frame.resolve()}'")

    concat_file.write_text("\n".join(lines), encoding="utf-8")

    run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-i", str(audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-vf", "scale=1920:1080,format=yuv420p",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(output_path)
    ])


def main():
    OUTPUT.mkdir(exist_ok=True)
    VIDEO_DIR.mkdir(exist_ok=True)

    files = sorted(OUTPUT.glob("scripts_*.json"))

    if not files:
        raise FileNotFoundError("No scripts found")

    data = json.loads(files[-1].read_text(encoding="utf-8"))

    for index, script in enumerate(data["scripts"], start=1):
        audio = AUDIO_DIR / f"video_{index}.mp3"
        video = VIDEO_DIR / f"video_{index}.mp4"

        if not audio.exists():
            raise FileNotFoundError(f"Audio missing: {audio}")

        print("Creating video:", script["title"])
        create_video(script, audio, video, index)
        print("Video created:", video)

    print("Video Agent completed successfully!")


if __name__ == "__main__":
    main()
