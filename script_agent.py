
import os
import json
import re
from pathlib import Path
from datetime import datetime
from google import genai, types

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

def clean_json(text):
    text = text.strip()
    text = re.sub(r"^```json\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text)

def write_script(video):
    prompt = f"""
أنت كاتب سيناريو محترف لقناة يوتيوب عربية اسمها عالم العجائب.

اكتب سيناريو وثائقي مشوق اعتماداً على الفكرة التالية:

العنوان: {video['title']}
الموضوع: {video['topic']}
الملخص: {video['summary']}
ملاحظات البحث: {video.get('research_notes', '')}

الشروط:
- اللغة العربية الفصحى.
- أسلوب مشوق وغامض لكن موثوق.
- مقدمة قوية تجذب المشاهد.
- مدة الفيديو المستهدفة 3 إلى 5 دقائق.
- قسّم السيناريو إلى مشاهد، كل مشهد حوالي 5 ثوان.
- اجعل التعليق الصوتي مناسباً لمدة المشهد.
- اكتب نصاً قصيراً يظهر على الشاشة.
- لا تخترع حقائق أو أرقاماً أو مصادر.
- إذا كانت معلومة غير مؤكدة، ضع علامة تحتاج إلى تحقق.
- اختم بدعوة للاشتراك في قناة عالم العجائب.

أرجع JSON فقط بهذا الشكل:

{{
  "title": "عنوان الفيديو",
  "hook": "المقدمة",
  "scenes": [
    {{
      "scene_number": 1,
      "duration_seconds": 5,
      "visual_description": "وصف المشهد البصري",
      "voiceover": "التعليق الصوتي",
      "screen_text": "النص الظاهر على الشاشة"
    }}
  ],
  "ending": "الخاتمة",
  "verification_notes": ["معلومات تحتاج إلى التحقق"]
}}
"""

    
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.7
    )
)

if not response.text:
    raise ValueError("Gemini returned an empty response")

try:
    return json.loads(response.text)
except json.JSONDecodeError as e:
    print("Invalid JSON returned by Gemini:")
    print(response.text)
    raise ValueError(
        f"Invalid JSON at line {e.lineno}, column {e.colno}"
    ) from e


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
