
import asyncio
import json
from pathlib import Path
import edge_tts

VOICE = "ar-SA-HamedNeural"

async def generate_audio(text, output_file):
    communicate = edge_tts.Communicate(
        text=text,
        voice=VOICE,
        rate="-5%",
        pitch="-2Hz"
    )
    await communicate.save(str(output_file))

async def main():
    output = Path("output")
    audio_dir = output / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(output.glob("scripts_*.json"))
    if not files:
        raise FileNotFoundError("No scripts found")

    data = json.loads(files[-1].read_text(encoding="utf-8"))

    for index, script in enumerate(data["scripts"], start=1):
        parts = [script.get("hook", "")]

        for scene in script.get("scenes", []):
            parts.append(scene.get("voiceover", ""))

        full_text = " ".join(p for p in parts if p.strip())

        filename = audio_dir / f"video_{index}.mp3"

        print(f"Generating Arabic voice {index}...")
        await generate_audio(full_text, filename)
        print(f"Saved: {filename}")

    print("Voice Agent completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
