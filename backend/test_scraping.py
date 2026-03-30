import os, json
from services.parser import parse_syllabus
from app import create_app
from dotenv import load_dotenv

load_dotenv()

def test_scraping():
    file_path = "c:\\Users\\KIIT\\.gemini\\antigravity\\scratch\\academic-load-balancer\\dummy_syllabus.png"
    if not os.path.exists(file_path):
        print("File not found")
        return

    with open(file_path, "rb") as f:
        file_bytes = f.read()

    print(f"Parsing {file_path}...")
    result = parse_syllabus(file_bytes, "dummy_syllabus.png")
    print("Result:")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        test_scraping()
