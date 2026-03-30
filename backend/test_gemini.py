import google.generativeai as genai
import os
import sys
from dotenv import load_dotenv

load_dotenv()

def log(msg):
    with open("debug_gemini.txt", "a") as f:
        f.write(str(msg) + "\n")
    print(msg)

api_key = os.environ.get("GEMINI_API_KEY")
log(f"Key exists: {bool(api_key)}")
if api_key:
    genai.configure(api_key=api_key)
    try:
        log("Listing models...")
        for m in genai.list_models():
            log(f"Model: {m.name} supported_methods: {m.supported_generation_methods}")
        
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content("Say hello")
        log(f"Response: {response.text}")
    except Exception as e:
        import traceback
        log(f"Error: {e}")
        log(traceback.format_exc())
else:
    log("No API key")



