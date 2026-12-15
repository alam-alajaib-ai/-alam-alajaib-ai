import time
from google.genai.errors import ServerError
import os
import json
from pathlib import Path
from datetime import datetime
from google import genai
from google.genai import types

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(
        timeout=120000,
        retry_options=types.HttpRetryOptions(
            attempts=2
        )
    )
)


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

 
    response = None

    for attempt in range(5):
        try:
            print(f"Gemini attempt {attempt + 1}/5")

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.7
                )
            )

            break

        except ServerError as error:
            if getattr(error, "code", None) != 503:
                raise

            if attempt == 4:
                raise

            wait = 10 * (2 ** attempt)
            print(f"Gemini busy. Waiting {wait} seconds...")
            time.sleep(wait)

    if not response or not response.text:
        raise ValueError("Empty Gemini response")

    return json.loads(response.text)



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
