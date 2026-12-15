
import os
import json
import re
from datetime import datetime
from pathlib import Path
from google import genai

# إعداد Gemini
client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

def research_topics():
    prompt = """
أنت الباحث الرئيسي لقناة يوتيوب عربية اسمها عالم العجائب.

مهمتك اقتراح موضوعين لفيديوهات وثائقية مشوقة.

مجالات القناة:
- عجائب الكون والفضاء
- أسرار البحار والمحيطات
- الحيوانات الغريبة
- الأماكن الغامضة
- الظواهر الطبيعية
- الاكتشافات العلمية والتاريخية

الشروط:
1. اختر موضوعين مختلفين ومثيرين.
2. تجنب المعلومات الخيالية والخرافات.
3. لا تخترع حقائق أو مصادر.
4. اقترح عنواناً جذاباً لكل فيديو.
5. اكتب ملخصاً للفكرة.
6. حدد الكلمات المفتاحية.
7. اكتب باللغة العربية الفصحى.

أرجع JSON فقط بهذا الشكل:

{
  "videos": [
    {
      "title": "عنوان الفيديو",
      "topic": "الموضوع",
      "summary": "ملخص الفكرة",
      "keywords": ["كلمة1", "كلمة2"],
      "research_notes": "حقائق تحتاج إلى التحقق قبل النشر"
    }
  ]
}
"""

    response = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt,
        store=False
    )

    result = response.output_text.strip()
    result = re.sub(r"^```json\s*|\s*```$", "", result)

    data = json.loads(result)

    if len(data["videos"]) != 2:
        raise ValueError("Expected exactly 2 video ideas")

    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)

    today = datetime.now().strftime("%Y-%m-%d")
    filename = output_dir / f"topics_{today}.json"

    filename.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("Research Agent completed successfully!")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    research_topics()
  
