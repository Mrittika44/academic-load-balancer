import google.generativeai as genai
import os
import json

def parse_syllabus(file_bytes, filename):
    """
    Given a file (bytes), use Gemini API to extract structured course metadata
    AND the actual topics listed in the syllabus (verbatim — never invented).
    
    Returns: dict with credits, units, subject_type, topics (flat ordered list),
             topic_difficulties (dict: topic -> 'easy'|'medium'|'hard'),
             and difficulty score.
    """
    try:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set.")
            
        genai.configure(api_key=api_key, transport='rest')
        
        # Using gemini-2.5-flash as it is the available flash model in this environment
        model = genai.GenerativeModel(
            "gemini-2.5-flash",
            generation_config={"response_mime_type": "application/json"}
        )

        
        ext = filename.split('.')[-1].lower() if '.' in filename else ''
        
        if ext == 'pdf':
            mime_type = 'application/pdf'
        elif ext in ['jpg', 'jpeg']:
            mime_type = 'image/jpeg'
        elif ext in ['png', 'bmp', 'webp']:
            mime_type = f'image/{ext}'
        else:
            mime_type = 'application/octet-stream'
            
        prompt = """
You are a precise academic syllabus reader. Analyze ONLY the text/content visible in this document.

Extract and return a JSON object with EXACTLY these keys:

1. "credits": The course credit value as a float (e.g., 3.0, 4.0). Look for text like "3 Credits", "Credit Hours: 4", "L-T-P: 3-0-2" (sum L+P for credits). If genuinely not found, use null.

2. "units": Count how many Units/Modules/Chapters are listed in the syllabus structure. Look for "Unit I", "Unit II", "Module 1", "Chapter 1" etc. Return the total count as an integer. If genuinely not found, use null.

3. "subject_type": Categorize as exactly one of "theory", "coding", or "math".
   - "coding" if topics mention programming, algorithms, data structures, software, databases, networking, OS, compilers
   - "math" if topics mention calculus, probability, statistics, linear algebra, discrete math, matrices
   - "theory" for everything else (management, law, biology, history, etc.)

4. "topics": A flat, ORDERED list of topic/subtopic strings, extracted VERBATIM from the document. 
   - Read each unit/module and extract EVERY topic and subtopic listed under it IN ORDER.
   - DO NOT paraphrase, summarize, or invent topics. Copy the exact names as written.
   - Include all levels: main topics and sub-topics.
   - Maintain the sequential order from Unit 1 → Unit 2 → ... → Unit N.
   - Example: ["Introduction to Operating Systems", "Process Management", "CPU Scheduling Algorithms", "Deadlock Detection", ...]

CRITICAL RULES:
- Only extract information that is EXPLICITLY PRESENT in the document.
- Never invent, guess, or hallucinate topics or values.
- If unable to find a value, use null for numbers or [] for the topics list.

Return ONLY the JSON object, nothing else.
"""
        
        response = model.generate_content([
            {"mime_type": mime_type, "data": file_bytes},
            prompt
        ])
        
        parsed_data = json.loads(response.text)
        
        topics = parsed_data.get('topics', [])
        if not isinstance(topics, list):
            topics = []

        credits_val = parsed_data.get('credits')
        units_val = parsed_data.get('units')
        subject_type = parsed_data.get('subject_type', 'theory')
        if subject_type not in ('theory', 'coding', 'math'):
            subject_type = 'theory'

        # Compute difficulty from topics
        topic_difficulties = {}
        difficulty_score = 1.0
        if topics:
            topic_difficulties, difficulty_score = analyze_topic_difficulty(topics, subject_type)

        return {
            'credits': float(credits_val) if credits_val is not None else None,
            'units': int(units_val) if units_val is not None else None,
            'subject_type': subject_type.lower(),
            'topics': topics,
            'topic_difficulties': topic_difficulties,
            'difficulty': difficulty_score,
            'extracted_text_preview': f"Extracted {len(topics)} topics via Gemini AI."
        }

    except Exception as e:
        import traceback
        print(f"Gemini API Error in parse_syllabus: {e}")
        traceback.print_exc()
        return {
            'credits': None,
            'units': None,
            'subject_type': 'theory',
            'topics': [],
            'topic_difficulties': {},
            'difficulty': 1.0,
            'extracted_text_preview': f"Extraction failed: {str(e)}"
        }


def analyze_topic_difficulty(topics, subject_type):
    """
    Given a flat ordered list of topic strings (from the actual syllabus),
    use Gemini to rate each one as 'easy', 'medium', or 'hard'.
    Returns: (topic_difficulties dict, overall_difficulty float)
    """
    try:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not set")
            
        genai.configure(api_key=api_key, transport='rest')
        model = genai.GenerativeModel(
            "gemini-2.5-flash",
            generation_config={"response_mime_type": "application/json"}
        )


        # Truncate to avoid huge prompts
        topics_to_rate = topics[:40]
        topics_json_str = json.dumps(topics_to_rate)

        prompt = f"""
You are an academic difficulty rater. Given a list of course topics from a "{subject_type}" subject, 
rate each topic's difficulty for a student.

Topics to rate:
{topics_json_str}

Return a JSON object where each key is the topic string (exactly as given) and the value is one of: "easy", "medium", or "hard".

Difficulty guide:
- "easy": introductory or definitional topics (Introduction, Overview, Basic concepts, History, Definitions)
- "hard": advanced, mathematical, algorithmic, or complex design topics (Advanced algorithms, Complex proofs, System design, Optimization)
- "medium": everything in between

Return ONLY the JSON object, nothing else.
"""

        response = model.generate_content(prompt)
        print(f"Gemini Difficulty Response: {response.text}")
        topic_difficulties = json.loads(response.text)

        # Ensure all topics have a rating
        difficulty_map = {'easy': 0.5, 'medium': 1.0, 'hard': 1.5}
        valid = {}
        scores = []
        for t in topics:
            rating = topic_difficulties.get(t, 'medium')
            if rating not in difficulty_map:
                rating = 'medium'
            valid[t] = rating
            scores.append(difficulty_map[rating])

        # Overall difficulty: weighted average, clamped to [0.5, 2.5]
        overall = round(sum(scores) / len(scores), 2) if scores else 1.0

        # Type bonus
        if subject_type == 'math':
            overall = round(min(overall + 0.3, 2.5), 2)
        elif subject_type == 'coding':
            overall = round(min(overall + 0.2, 2.5), 2)

        return valid, overall

    except Exception as e:
        import traceback
        print(f"Gemini API Error in analyze_topic_difficulty: {e}")
        traceback.print_exc()
        # Fallback: assign 'medium' to all topics
        fallback = {t: 'medium' for t in topics}
        return fallback, 1.0



def calculate_difficulty(credits, subject_type):
    """Legacy fallback if no topics available."""
    diff = 1.0
    if credits:
        diff += (credits - 3.0) * 0.2
    if subject_type == 'math':
        diff += 0.4
    elif subject_type == 'coding':
        diff += 0.3
    return round(max(0.5, min(diff, 2.5)), 2)
