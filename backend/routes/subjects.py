from flask import Blueprint, request, jsonify
from models import db, Subject
from routes.auth import token_required
from services.parser import parse_syllabus, calculate_difficulty
import datetime
import json
from dateutil.parser import parse as parse_date

subjects_bp = Blueprint('subjects', __name__)

@subjects_bp.route('/', methods=['GET'])
@token_required
def get_subjects(current_user):
    subjects = Subject.query.filter_by(user_id=current_user.id).all()
    output = []
    for s in subjects:
        try:
            topics = json.loads(s.topics_json) if s.topics_json else []
        except Exception:
            topics = []
        try:
            topic_difficulties = json.loads(s.topic_difficulties_json) if s.topic_difficulties_json else {}
        except Exception:
            topic_difficulties = {}

        total_topics = len(topics)
        completed_topics = s.current_topic_index

        output.append({
            'id': s.id,
            'title': s.title,
            'credits': s.credits,
            'subject_type': s.subject_type,
            'units': s.units,
            'difficulty': s.difficulty,
            'completed_units': s.completed_units,
            'topics': topics,
            'topic_difficulties': topic_difficulties,
            'total_topics': total_topics,
            'completed_topics': completed_topics,
            'current_topic_index': s.current_topic_index,
        })
    return jsonify({'subjects': output})

@subjects_bp.route('/<int:subject_id>', methods=['DELETE'])
@token_required
def delete_subject(current_user, subject_id):
    if current_user.subjects_confirmed:
        return jsonify({'message': 'Subjects are locked'}), 400
        
    subject = Subject.query.filter_by(id=subject_id, user_id=current_user.id).first()
    if not subject:
        return jsonify({'message': 'Subject not found'}), 404
        
    # Check for linked study sessions
    if subject.sessions:
        return jsonify({
            'message': 'Cannot delete subject because it has active study sessions. Please delete your current schedule (from the Dashboard) first if you want to remove this subject.'
        }), 400

    db.session.delete(subject)
    db.session.commit()
    return jsonify({'message': 'Subject deleted'})


@subjects_bp.route('/', methods=['POST'])
@token_required
def add_subject(current_user):
    if current_user.subjects_confirmed:
        return jsonify({'message': 'Subjects are locked'}), 400
        
    data = request.form
    if 'title' not in data:
        return jsonify({'message': 'Title is required'}), 400
        
    syllabus_file = request.files.get('syllabus')
    
    # Start with None — we want real extracted values, not fabricated defaults
    credits = None
    units = None
    subject_type = 'theory'
    topics = []
    topic_difficulties = {}
    difficulty = 1.0

    if syllabus_file:
        filename = syllabus_file.filename
        file_bytes = syllabus_file.read()
        parsed_data = parse_syllabus(file_bytes, filename)
        
        credits      = parsed_data.get('credits')          # may be None if not found
        units        = parsed_data.get('units')             # may be None if not found
        subject_type = parsed_data.get('subject_type', 'theory')
        topics       = parsed_data.get('topics', [])
        topic_difficulties = parsed_data.get('topic_difficulties', {})
        difficulty   = parsed_data.get('difficulty', 1.0)

    # Allow manual override from form fields
    if 'credits' in data and data['credits']:
        credits = float(data['credits'])
    if 'units' in data and data['units']:
        units = int(data['units'])
    if 'subject_type' in data and data['subject_type']:
        subject_type = data['subject_type']

    # If no syllabus and no manual values — use sensible defaults
    if credits is None:
        credits = 3.0
    if units is None:
        # Use number of topics as unit fallback if topics were found
        units = max(1, round(len(topics) / 5)) if topics else 5

    # Recalculate difficulty if no topics found (legacy formula)
    if not topics:
        difficulty = calculate_difficulty(credits, subject_type)

    new_sub = Subject(
        user_id=current_user.id,
        title=data['title'],
        credits=credits,
        subject_type=subject_type,
        units=units,
        difficulty=difficulty,
        topics_json=json.dumps(topics) if topics else None,
        topic_difficulties_json=json.dumps(topic_difficulties) if topic_difficulties else None,
        current_topic_index=0,
    )
    
    db.session.add(new_sub)
    db.session.commit()
    
    return jsonify({
        'message': 'Subject added successfully', 
        'subject_id': new_sub.id,
        'parsed_data': {
            'credits': credits,
            'units': units,
            'subject_type': subject_type,
            'difficulty': round(difficulty, 2),
            'topics_count': len(topics),
            'topics_preview': topics[:5],  # first 5 topics as preview
        }
    })
