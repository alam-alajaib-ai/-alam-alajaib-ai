
import os
import json
import time
from pathlib import Path
from datetime import datetime
from groq import Groq

api_key = os.environ.get("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing")

client = Groq(api_key=api_key)

MODEL = "openai/gpt-oss-20b"


def write_script(video):

    prompt = f"""
أنت كاتب سيناريو محترف لقناة يوتيوب عربية اسمها عالم العجائب.

العنوان: {video['title']}
الموضوع: {video['topic']}
الملخص: {video['summary']}

اكتب سيناريو وثائقي مشوق بالعربية الفصحى.

الشروط:
- مدة الفيديو 3 إلى 5 دقائق.
- مقدمة جذابة.
- مشاهد متتالية، كل مشهد حوالي 5 ثوان.
- تعليق صوتي مناسب لكل مشهد.
- وصف بصري لكل مشهد.
- نص قصير يظهر على الشاشة.
- لا تخترع معلومات.
- اختم بدعوة للاشتراك في قناة عالم العجائب.

أرجع JSON صالحاً فقط بالشكل التالي:

{{
  "title": "عنوان الفيديو",
  "hook": "المقدمة",
  "scenes": [
    {{
      "scene_number": 1,
      "duration_seconds": 5,
      "visual_description": "وصف المشهد",
      "voiceover": "التعليق الصوتي",
      "screen_text": "النص على الشاشة"
    }}
  ],
  "ending": "الخاتمة",
  "verification_notes": []
}}
"""

    for attempt in range(5):
        try:
            print(f"Groq attempt {attempt + 1}/5")

            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "أنت كاتب سيناريو وثائقي. أرجع JSON صالحاً فقط دون أي نص خارجه."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.7,
                max_completion_tokens=10000
            )

            content = response.choices[0].message.content

            if not content:
                raise ValueError("Empty Groq response")

            return json.loads(content)

        except Exception as error:
            if attempt == 4:
                raise

            wait = 10 * (attempt + 1)
            print(f"Groq error: {error}")
            print(f"Retrying in {wait} seconds...")
            time.sleep(wait)


def main():

    output = Path("output")
    output.mkdir(exist_ok=True)

    topic_files = sorted(output.glob("topics_*.json"))

    if not topic_files:
        raise FileNotFoundError("No research topics found")

    topics = json.loads(
        topic_files[-1].read_text(encoding="utf-8")
    )

    scripts = []

    for video in topics["videos"]:
        print("Writing:", video["title"])
        script = write_script(video)
        scripts.append(script)

    result = {"scripts": scripts}

    today = datetime.now().strftime("%Y-%m-%d")

    filename = output / f"scripts_{today}.json"

    filename.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Script Agent completed successfully!")


if __name__ == "__main__":
    main()
