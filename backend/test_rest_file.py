import requests, os, json, base64
from dotenv import load_dotenv

load_dotenv()

key = os.environ.get('GEMINI_API_KEY')
url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent'

def test_rest_file():
    file_path = "c:\\Users\\KIIT\\.gemini\\antigravity\\scratch\\academic-load-balancer\\dummy_syllabus.png"
    if not os.path.exists(file_path):
        print(f"Error: File not found at {file_path}")
        return

    with open(file_path, "rb") as f:
        img_data = base64.b64encode(f.read()).decode('utf-8')

    headers = {
        'Content-Type': 'application/json',
        'x-goog-api-key': key
    }

    payload = {
        "contents": [{
            "parts": [
                {"text": "What is written in this image?"},
                {"inline_data": {"mime_type": "image/png", "data": img_data}}
            ]
        }]
    }
    
    r = requests.post(url, json=payload, headers=headers)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        print(f"Response: {r.json().get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text')}")
    else:
        print(f"Error: {r.text}")

if __name__ == "__main__":
    test_rest_file()
