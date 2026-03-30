import datetime
import json
from models import db, Subject, StudySession

# Minutes-per-topic estimates based on difficulty rating
TOPIC_TIME = {
    'easy':   0.4,   # hours: ~24 min each, can cover 2-3 per hour
    'medium': 0.75,  # hours: ~45 min each
    'hard':   1.0,   # hours: ~60 min each — 1 topic gets the full hour slot
}

def _get_topics(subject):
    """Return (topics_list, topic_difficulties_dict) for a subject."""
    try:
        topics = json.loads(subject.topics_json) if subject.topics_json else []
    except Exception:
        topics = []
    try:
        difficulties = json.loads(subject.topic_difficulties_json) if subject.topic_difficulties_json else {}
    except Exception:
        difficulties = {}
    return topics, difficulties


def _topics_remaining(subject):
    """Return the number of topics not yet studied."""
    topics, _ = _get_topics(subject)
    if not topics:
        # Fallback: treat remaining units as remaining "topics"
        return max(0, subject.units - subject.completed_units)
    return max(0, len(topics) - subject.current_topic_index)


def _pick_topics_for_hours(hours_available, topics_list, difficulties, start_index):
    """
    Given hours available for a subject session, pick as many topics as fit
    starting from start_index.
    Returns: (list_of_topic_strings, count)
    
    Rules:
    - hard topic: takes the full hour slot  → 1 topic max
    - medium topic: ~0.75h each             → fit as many as hours allow
    - easy topic:  ~0.4h each              → fit as many as hours allow
    """
    picked = []
    budget = hours_available

    for i in range(start_index, len(topics_list)):
        topic = topics_list[i]
        rating = difficulties.get(topic, 'medium')
        cost = TOPIC_TIME.get(rating, 0.75)

        if not picked:
            # Always pick at least 1 topic regardless of budget
            picked.append(topic)
            budget -= cost
            # Hard topic: stop here even if budget remains
            if rating == 'hard':
                break
        else:
            if budget >= cost * 0.75:  # allow slight under-budget fit
                picked.append(topic)
                budget -= cost
            else:
                break  # no more time

    return picked


def generate_schedule(user_id, date, available_hours):
    """
    Distribute available daily hours among subjects, limited to 1-3 subjects
    based on how many hours are available. Assigns specific topics to study from
    the syllabus (serial order, verbatim from PDF extraction).
    """
    subjects = Subject.query.filter_by(user_id=user_id).all()
    if not subjects:
        return []

    # --- Step 1: Filter subjects that still have remaining work ---
    eligible = []
    for s in subjects:
        remaining = _topics_remaining(s)
        if remaining > 0:
            eligible.append(s)

    if not eligible:
        return []

    # --- Step 2: Score subjects by difficulty × urgency ---
    scored = []
    for s in eligible:
        score = s.difficulty  # base: 0.5 – 2.5

        if s.user.tentative_exam_date:
            days_left = (s.user.tentative_exam_date - date).days
            if days_left <= 0:
                days_left = 1
            # Urgency bonus: more urgent = higher score
            score += min(5.0 / days_left, 3.0)

        # Subjects with more remaining topics are more urgent
        remaining = _topics_remaining(s)
        score += min(remaining * 0.05, 0.5)

        scored.append((score, s))

    # Sort descending by score (most urgent/hard first)
    scored.sort(key=lambda x: x[0], reverse=True)

    # --- Step 3: Limit number of subjects based on available hours ---
    if available_hours <= 1.5:
        max_subjects = 1
    elif available_hours <= 3.0:
        max_subjects = 2
    else:
        max_subjects = 3

    selected = scored[:max_subjects]
    total_score = sum(sc for sc, _ in selected)

    # --- Step 4: Clear unfilled sessions for today to regenerate ---
    StudySession.query.filter_by(user_id=user_id, date=date, completed=False).delete()

    # --- Step 5: Allocate time and assign topics ---
    sessions_created = []
    for score, s in selected:
        # Proportional time based on priority score
        if total_score > 0:
            alloc_hours = round(available_hours * (score / total_score), 2)
        else:
            alloc_hours = round(available_hours / len(selected), 2)

        alloc_hours = max(alloc_hours, 0.5)  # minimum 30 min per session

        topics_list, difficulties = _get_topics(s)

        if topics_list:
            start_idx = s.current_topic_index
            picked_topics = _pick_topics_for_hours(alloc_hours, topics_list, difficulties, start_idx)
            topic_to_study = ", ".join(picked_topics) if picked_topics else "Review previous topics"
            topics_count = len(picked_topics)
        else:
            # No topics scraped — fall back to generic unit-level guidance
            unit_idx = s.completed_units + 1
            topic_to_study = f"Unit {unit_idx} — Study your notes"
            topics_count = 1

        new_session = StudySession(
            user_id=user_id,
            subject_id=s.id,
            date=date,
            allocated_hours=alloc_hours,
            topic_to_study=topic_to_study,
            topics_count=topics_count,
            topic_start_index=s.current_topic_index
        )
        db.session.add(new_session)
        sessions_created.append(new_session)

    db.session.commit()
    return sessions_created
