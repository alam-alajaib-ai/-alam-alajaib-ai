
import os
import json
import re
import time
from datetime import datetime
from pathlib import Path
from groq import Groq

# إعداد Groq
api_key = os.environ.get("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing!")

client = Groq(api_key=api_key)

MODEL = "openai/gpt-oss-20b"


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
8. اجعل الموضوعين مختلفين تماماً.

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

    # إعادة المحاولة عند حدوث خطأ مؤقت
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.7,
                max_completion_tokens=3000
            )

            result = response.choices[0].message.content.strip()
            result = re.sub(
                r"^```json\s*|\s*```$",
                "",
                result
            )

            data = json.loads(result)

            if "videos" not in data:
                raise ValueError("Missing videos field")

            if len(data["videos"]) != 2:
                raise ValueError("Expected exactly 2 video ideas")

            for video in data["videos"]:
                required = [
                    "title",
                    "topic",
                    "summary",
                    "keywords",
                    "research_notes"
                ]

                for field in required:
                    if field not in video:
                        raise ValueError(
                            f"Missing field: {field}"
                        )

            output_dir = Path("output")
            output_dir.mkdir(exist_ok=True)

            today = datetime.now().strftime("%Y-%m-%d")
            filename = output_dir / f"topics_{today}.json"

            filename.write_text(
                json.dumps(
                    data,
                    ensure_ascii=False,
                    indent=2
                ),
                encoding="utf-8"
            )

            print("Research Agent completed successfully!")
            print(json.dumps(data, ensure_ascii=False, indent=2))

            return

        except Exception as error:
            print(f"Attempt {attempt + 1} failed: {error}")

            if attempt == 2:
                raise

            time.sleep(10 * (attempt + 1))


if __name__ == "__main__":
    research_topics()
