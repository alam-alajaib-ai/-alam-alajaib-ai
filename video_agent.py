
import os
import json
import time
import hashlib
import urllib.parse
import urllib.request
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

API_KEY = os.environ["PIXABAY_API_KEY"]

OUT = Path("output")
CACHE = OUT / "pixabay_cache"
VIDEOS = OUT / "videos"
TEMP = OUT / "video_temp"

for folder in (CACHE, VIDEOS, TEMP):
    folder.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
FONT = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"

MARIANA = [
    "underwater ocean",
    "deep sea ocean trench",
    "deep sea creatures",
    "underwater submarine",
    "deep ocean darkness"
]

SPACE = [
    "outer space stars",
    "nebula space telescope",
    "galaxy stars",
    "universe planets",
    "space nebula"
]


def run(cmd):
    subprocess.run(cmd, check=True)


def pixabay_search(query):
    key = hashlib.md5(query.encode()).hexdigest()
    cache_file = CACHE / f"{key}.json"

    # Respect Pixabay's 24-hour search cache requirement.
    if cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        if time.time() - cached["time"] < 86400:
            return cached["hits"]

    params = urllib.parse.urlencode({
        "key": API_KEY,
        "q": query,
        "lang": "en",
        "safesearch": "true",
        "order": "popular",
        "per_page": 5
    })

    url = "https://pixabay.com/api/videos/?" + params
    request = urllib.request.Request(
        url, headers={"User-Agent": "AlamAlajaibVideoAgent/1.0"}
    )

    with urllib.request.urlopen(request, timeout=40) as response:
        data = json.loads(response.read().decode("utf-8"))

    hits = data.get("hits", [])

    cache_file.write_text(json.dumps({
        "time": time.time(),
        "hits": hits
    }), encoding="utf-8")

    return hits


def choose_query(title, index):
    title = title.lower()

    if "ماريانا" in title or "الخندق" in title:
        return MARIANA[min(index, len(MARIANA) - 1)]

    if "الكون" in title or "النجوم" in title or "تلسكوب" in title:
        return SPACE[min(index, len(SPACE) - 1)]

    if "الحيوان" in title or "الحيوانات" in title:
        return "wildlife animals nature documentary"

    return "nature documentary cinematic landscape"


def download_clip(query, index):
    hits = pixabay_search(query)

    if not hits:
        raise RuntimeError(
            f"No Pixabay video found for: {query}"
        )

    hit = hits[0]
    video_info = hit["videos"]

    selected = video_info.get("medium") or video_info.get("small")
    url = selected.get("url") if selected else None

    if not url:
        raise RuntimeError(f"No downloadable video for {query}")

    filename = CACHE / f"clip_{hit['id']}.mp4"

    if not filename.exists():
        request = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(request, timeout=90) as response:
            filename.write_bytes(response.read())

    return filename, hit


def make_overlay(text, title, number, filename):
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    font = ImageFont.truetype(FONT, 65)
    small = ImageFont.truetype(FONT, 38)

    # Dark transparent subtitle panel.
    draw.rounded_rectangle(
        (120, 770, 1800, 1000),
        radius=35,
        fill=(0, 0, 0, 175),
        outline=(255, 255, 255, 80),
        width=2
    )

    draw.text(
        (W // 2, 850),
        text[:90],
        font=font,
        fill="white",
        anchor="mm",
        direction="rtl",
        stroke_width=2,
        stroke_fill=(0, 0, 0, 200)
    )

    draw.text(
        (W // 2, 140),
        title[:65],
        font=small,
        fill=(255, 255, 255, 230),
        anchor="mm",
        direction="rtl"
    )

    image.save(filename)


def duration_of(audio):
    result = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio)
    ])
    return float(result.decode().strip())


def create_segment(clip, overlay, duration, output):
    run([
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-i", str(clip),
        "-loop", "1",
        "-i", str(overlay),
        "-t", str(duration),
        "-filter_complex",
        "[0:v]scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,setsar=1[bg];"
        "[bg][1:v]overlay=0:0,format=yuv420p[v]",
        "-map", "[v]",
        "-an",
        "-r", "30",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        str(output)
    ])


def create_video(script, audio, index):
    scenes = script.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes in script")

    total_audio = duration_of(audio)

    weights = [
        max(1, len(scene.get("voiceover", "")))
        for scene in scenes
    ]
    total_weight = sum(weights)

    segment_files = []
    credits = []

    for i, scene in enumerate(scenes):
        query = choose_query(script["title"], i)

        print(f"Searching Pixabay: {query}")
        clip, hit = download_clip(query, i)

        credits.append({
            "scene": i + 1,
            "query": query,
            "creator": hit.get("user", ""),
            "source": hit.get("pageURL", "")
        })

        overlay = TEMP / f"overlay_{index}_{i}.png"
        segment = TEMP / f"segment_{index}_{i}.mp4"

        make_overlay(
            scene.get("screen_text", ""),
            script["title"],
            i + 1,
            overlay
        )

        duration = total_audio * weights[i] / total_weight

        print(f"Rendering scene {i + 1}/{len(scenes)}")
        create_segment(clip, overlay, duration, segment)

        segment_files.append(segment)

    concat_file = TEMP / f"concat_{index}.txt"

    concat_file.write_text(
        "\n".join(
            f"file '{p.resolve()}'" for p in segment_files
        ),
        encoding="utf-8"
    )

    final_video = VIDEOS / f"video_{index}.mp4"

    run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-i", str(audio),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(final_video)
    ])

    credit_file = VIDEOS / f"credits_{index}.json"
    credit_file.write_text(
        json.dumps(credits, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Created:", final_video)


def main():
    scripts = sorted(OUT.glob("scripts_*.json"))

    if not scripts:
        raise FileNotFoundError("No scripts found")

    data = json.loads(
        scripts[-1].read_text(encoding="utf-8")
    )

    for index, script in enumerate(data["scripts"], start=1):
        audio = OUT / "audio" / f"video_{index}.mp3"

        if not audio.exists():
            raise FileNotFoundError(f"Missing audio: {audio}")

        create_video(script, audio, index)

    print("Real footage Video Agent completed!")


if __name__ == "__main__":
    main()
