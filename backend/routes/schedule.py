from flask import Blueprint, request, jsonify
from models import db, StudySession, Subject
from routes.auth import token_required
from services.scheduler import generate_schedule
import datetime
import json

schedule_bp = Blueprint('schedule', __name__)

@schedule_bp.route('/', methods=['GET'])
@token_required
def get_today_schedule(current_user):
    target_date = datetime.date.today()
    
    date_str = request.args.get('date')
    if date_str:
        try:
            target_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        except Exception:
            pass
            
    sessions = StudySession.query.filter_by(user_id=current_user.id, date=target_date).all()
    
    output = []
    for s in sessions:
        subject = s.subject
        try:
            topics = json.loads(subject.topics_json) if subject.topics_json else []
        except Exception:
            topics = []

        total_topics = len(topics)
        completed_topics = subject.current_topic_index

        output.append({
            'id': s.id,
            'subject_id': s.subject_id,
            'subject_title': subject.title,
            'subject_type': subject.subject_type,
            'difficulty': subject.difficulty,
            'allocated_hours': s.allocated_hours,
            'completed': s.completed,
            'topic_to_study': s.topic_to_study or 'General study',
            'topics_count': s.topics_count or 1,
            'topic_start_index': s.topic_start_index or 0,
            'total_topics': total_topics,
            'completed_topics': completed_topics,
        })
        
    return jsonify({'date': target_date.isoformat(), 'schedule': output})

@schedule_bp.route('/generate', methods=['POST'])
@token_required
def build_schedule(current_user):
    data = request.get_json() or {}
    available_hours = float(data.get('available_hours', 4.0))
    
    target_date = datetime.date.today()
    if data.get('date'):
        try:
            target_date = datetime.datetime.strptime(data['date'], "%Y-%m-%d").date()
        except Exception:
            pass
        
    sessions = generate_schedule(current_user.id, target_date, available_hours)
    
    output = []
    for s in sessions:
        subject = s.subject
        try:
            topics = json.loads(subject.topics_json) if subject.topics_json else []
        except Exception:
            topics = []

        output.append({
            'id': s.id,
            'subject_id': s.subject_id,
            'subject_title': subject.title,
            'subject_type': subject.subject_type,
            'difficulty': subject.difficulty,
            'allocated_hours': s.allocated_hours,
            'completed': s.completed,
            'topic_to_study': s.topic_to_study or 'General study',
            'topics_count': s.topics_count or 1,
            'topic_start_index': s.topic_start_index or 0,
            'total_topics': len(topics),
            'completed_topics': subject.current_topic_index,
        })
        
    return jsonify({'message': 'Schedule generated', 'date': target_date.isoformat(), 'schedule': output})

@schedule_bp.route('/', methods=['DELETE'])
@token_required
def clear_schedule(current_user):
    StudySession.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    return jsonify({'message': 'Schedule cleared successfully'})


@schedule_bp.route('/<int:session_id>/complete', methods=['POST'])

@token_required
def mark_complete(current_user, session_id):
    session = StudySession.query.filter_by(id=session_id, user_id=current_user.id).first()
    if not session:
        return jsonify({'message': 'Session not found'}), 404
        
    data = request.get_json() or {}
    is_completed = data.get('completed', True)
    
    subject = session.subject

    if not session.completed and is_completed:
        # Advance the topic pointer by how many topics this session covered
        advance_by = session.topics_count or 1
        subject.current_topic_index = min(
            subject.current_topic_index + advance_by,
            _total_topics(subject)
        )
        # Also tick completed_units for legacy compatibility
        try:
            topics = json.loads(subject.topics_json) if subject.topics_json else []
        except Exception:
            topics = []
        
        if topics:
            # Use proportional unit completion based on topic progress
            topics_per_unit = max(1, len(topics) / max(subject.units, 1))
            subject.completed_units = min(
                int(subject.current_topic_index / topics_per_unit),
                subject.units
            )
        else:
            subject.completed_units = min(subject.completed_units + 1, subject.units)

    elif session.completed and not is_completed:
        # Undo: rewind topic pointer
        advance_by = session.topics_count or 1
        subject.current_topic_index = max(0, subject.current_topic_index - advance_by)
        try:
            topics = json.loads(subject.topics_json) if subject.topics_json else []
        except Exception:
            topics = []
        
        if topics:
            topics_per_unit = max(1, len(topics) / max(subject.units, 1))
            subject.completed_units = min(
                int(subject.current_topic_index / topics_per_unit),
                subject.units
            )
        else:
            subject.completed_units = max(0, subject.completed_units - 1)

    session.completed = is_completed
    db.session.commit()
    
    return jsonify({
        'message': 'Session updated',
        'completed': session.completed,
        'new_topic_index': subject.current_topic_index
    })


def _total_topics(subject):
    """Return total number of topics for a subject."""
    try:
        topics = json.loads(subject.topics_json) if subject.topics_json else []
        return len(topics) if topics else subject.units
    except Exception:
        return subject.units
