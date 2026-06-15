import os
import json
import requests
from google import genai
from google.genai import types
from pydantic import BaseModel  # <-- เพิ่มการ import ตัวนี้เข้ามา

# ปรับคลาสให้สืบทอดจาก BaseModel
class IssueSchema(BaseModel):
    title: str
    body: str

# 1. โหลดค่าคอนฟิกูเรชันจาก Environment Variables (เพื่อความปลอดภัย)
# ก่อนรันต้อง export หรือตั้งค่าตัวแปรเหล่านี้ในระบบก่อน
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
REPO_OWNER = os.getenv("REPO_OWNER")    # เช่น "username_ของคุณ"
REPO_NAME = os.getenv("REPO_NAME")      # เช่น "ชื่อ_repository"

def extract_issue_details_with_ai(user_raw_message: str) -> dict:
    """
    ใช้ Gemini API (Structured Outputs) ในการสกัดข้อความดิบให้เป็น JSON object
    """
    # ใช้คีย์ที่คุณ Hardcode ไว้ด้านบน
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"Analyze this user bug report/request and extract a tight title and a markdown body: {user_raw_message}"

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            # เรียกใช้ IssueSchema ที่อยู่ด้านนอกได้ทันที
            response_schema=IssueSchema,
            temperature=0.2
        ),
    )

    return json.loads(response.text)

def create_github_issue(title: str, body: str) -> requests.Response:
    """
    ส่งคำขอไปยัง GitHub API เพื่อสร้าง Issue ใหม่
    """
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/issues"
    headers = {
        "Authorization": f"token {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    payload = {
        "title": title,
        "body": f"{body}\n\n---\n*🤖 Reported automatically by AI Assistant*",
        "assignees": ["moremeng"],
        "labels": ["bug"]  # คุณสามารถปรับเปลี่ยนหรือเพิ่ม labels ได้ตามต้องการ
    }

    response = requests.post(url, json=payload, headers=headers)
    return response

# --- ทดสอบระบบ (Execution & Verification) ---
if __name__ == "__main__":
    # ข้อความสมมติที่รับมาจากผู้ใช้งานผ่านช่องทางแชท
    user_input = "ortho refer พี่ download excel แล้วมัน error ค่ะ มันขึ้นว่า พยามกู้คืนไฟล์ที่เสียหาย แต่ก็ไม่สำเร็จค่ะ"

    print("⏳ ขั้นตอนที่ 1: กำลังให้ AI วิเคราะห์และสกัดข้อมูล...")
    try:
        issue_data = extract_issue_details_with_ai(user_input)
        print(f"✅ AI สกัดข้อมูลสำเร็จ!")
        print(f"📌 Title: {issue_data['title']}")
        print(f"📝 Body:\n{issue_data['body']}\n")

        print("⏳ ขั้นตอนที่ 2: กำลังส่งข้อมูลไปเปิด Issue บน GitHub...")
        response = create_github_issue(issue_data['title'], issue_data['body'])

        if response.status_code == 201:
            issue_url = response.json().get("html_url")
            print(f"🚀 เปิด GitHub Issue สำเร็จแล้ว! สามารถดูได้ที่ลิงก์นี้: {issue_url}")
        else:
            print(f"❌ เกิดข้อผิดพลาดจาก GitHub API (Status {response.status_code}): {response.text}")

    except Exception as e:
        print(f"💥 เกิดข้อผิดพลาดในระบบ: {e}")