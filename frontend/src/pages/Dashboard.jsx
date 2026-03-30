import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { format, addDays, subDays } from 'date-fns';

const DIFFICULTY_COLOR = {
  low:    '#22c55e',
  medium: '#f59e0b',
  high:   '#ef4444',
};

function difficultyLabel(d) {
  if (d <= 0.8)  return { label: 'Easy',   color: '#22c55e' };
  if (d <= 1.3)  return { label: 'Medium', color: '#f59e0b' };
  if (d <= 1.8)  return { label: 'Hard',   color: '#ef4444' };
  return               { label: 'Very Hard', color: '#7c3aed' };
}

export default function Dashboard() {
  const [currentDate, setCurrentDate] = useState(new Date());
  const [schedule, setSchedule]       = useState([]);
  const [availableHours, setAvailableHours] = useState(2);
  const [loading, setLoading]         = useState(false);

  const fetchSchedule = async (date) => {
    try {
      setLoading(true);
      const formattedDate = format(date, 'yyyy-MM-dd');
      const res = await api.get(`/schedule/?date=${formattedDate}`);
      setSchedule(res.data.schedule);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSchedule(currentDate);
  }, [currentDate]);

  const generateSchedule = async (e) => {
    e.preventDefault();
    try {
      setLoading(true);
      const formattedDate = format(currentDate, 'yyyy-MM-dd');
      const res = await api.post('/schedule/generate', { 
        available_hours: Number(availableHours),
        date: formattedDate
      });
      setSchedule(res.data.schedule);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const markComplete = async (sessionId, completed) => {
    try {
      await api.post(`/schedule/${sessionId}/complete`, { completed });
      fetchSchedule(currentDate);
    } catch (err) {
      console.error(err);
    }
  };

  const resetSchedule = async () => {
    if (!window.confirm('Delete every study session generated so far? This cannot be undone.')) return;
    try {
      setLoading(true);
      await api.delete('/schedule/');
      setSchedule([]);
      alert('Schedule cleared. You can now delete subjects if needed.');
    } catch (err) {
      console.error(err);
      alert('Failed to reset schedule');
    } finally {
      setLoading(false);
    }
  };


  return (
    <div className="container">
      {/* Header row */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <h2>Daily Study Plan</h2>
        <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <button className="btn btn-secondary" onClick={() => setCurrentDate(subDays(currentDate, 1))}>← Prev</button>
          <h3 style={{ margin: 0, width: '150px', textAlign: 'center' }}>{format(currentDate, 'MMM dd, yyyy')}</h3>
          <button className="btn btn-secondary" onClick={() => setCurrentDate(addDays(currentDate, 1))}>Next →</button>
        </div>
      </div>

      {/* Generate form */}
      <div className="card" style={{ marginBottom: '2rem' }}>
        <h3>Distribute Academic Load</h3>
        <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem', fontSize: '0.875rem' }}>
          Enter your available study hours. The system will pick the most important subjects based on difficulty &amp; urgency, and show you exactly which topics to cover.
        </p>
        <form onSubmit={generateSchedule} style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
          <div className="input-group" style={{ marginBottom: 0, flex: 1 }}>
            <label>Available Hours Today</label>
            <input 
              type="number" 
              step="0.5" 
              min="0.5"
              max="24"
              value={availableHours} 
              onChange={(e) => setAvailableHours(e.target.value)} 
              required 
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={loading} style={{ width: 'auto' }}>
            {loading ? 'Generating...' : 'Generate Plan'}
          </button>
          <button type="button" onClick={resetSchedule} className="btn btn-secondary" disabled={loading} style={{ width: 'auto', color: 'var(--danger-color)', borderColor: 'var(--danger-color)' }}>
            Reset Entire Schedule
          </button>
        </form>

      </div>

      {/* Schedule cards */}
      <div className="card">
        <h3>Today's Timetable</h3>
        {schedule.length === 0 ? (
          <p style={{ color: 'var(--text-secondary)', marginTop: '1rem' }}>
            No study sessions scheduled. Generate a plan above.
          </p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '1.5rem' }}>
            {schedule.map(session => {
              const diff = difficultyLabel(session.difficulty || 1.0);
              const topicProgress = session.total_topics > 0
                ? `Topic ${session.topic_start_index + 1}${session.topics_count > 1 ? `–${Math.min(session.topic_start_index + session.topics_count, session.total_topics)}` : ''} of ${session.total_topics}`
                : null;

              return (
                <div
                  key={session.id}
                  style={{
                    border: `1px solid ${session.completed ? '#bbf7d0' : 'var(--border-color)'}`,
                    borderRadius: '10px',
                    backgroundColor: session.completed ? '#f0fdf4' : '#fff',
                    padding: '1.25rem 1.5rem',
                    transition: 'all 0.2s',
                  }}
                >
                  {/* Top row: subject name + badges */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.75rem' }}>
                    <div>
                      <h4 style={{
                        margin: 0,
                        fontSize: '1.1rem',
                        color: session.completed ? 'var(--success-color)' : 'var(--text-primary)',
                        textDecoration: session.completed ? 'line-through' : 'none'
                      }}>
                        {session.subject_title}
                      </h4>
                      <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.4rem', flexWrap: 'wrap' }}>
                        <span style={{
                          backgroundColor: diff.color + '22',
                          color: diff.color,
                          border: `1px solid ${diff.color}`,
                          padding: '0.15rem 0.5rem',
                          borderRadius: '20px',
                          fontSize: '0.7rem',
                          fontWeight: '700',
                          letterSpacing: '0.03em'
                        }}>
                          {diff.label}
                        </span>
                        <span style={{
                          backgroundColor: '#e0f2fe',
                          color: '#0369a1',
                          padding: '0.15rem 0.5rem',
                          borderRadius: '20px',
                          fontSize: '0.7rem',
                          fontWeight: '600'
                        }}>
                          {session.subject_type}
                        </span>
                        <span style={{
                          backgroundColor: '#f3f4f6',
                          color: '#4b5563',
                          padding: '0.15rem 0.5rem',
                          borderRadius: '20px',
                          fontSize: '0.7rem',
                          fontWeight: '600'
                        }}>
                          ⏱ {session.allocated_hours}h
                        </span>
                      </div>
                    </div>

                    <button
                      className={`btn ${session.completed ? 'btn-secondary' : 'btn-success'}`}
                      style={{ width: 'auto', padding: '0.45rem 1rem', fontSize: '0.85rem', flexShrink: 0 }}
                      onClick={() => markComplete(session.id, !session.completed)}
                    >
                      {session.completed ? 'Undo' : '✓ Done'}
                    </button>
                  </div>

                  {/* Topic to study */}
                  <div style={{
                    backgroundColor: '#fafafa',
                    border: '1px solid #e5e7eb',
                    borderRadius: '8px',
                    padding: '0.75rem 1rem',
                  }}>
                    <div style={{ fontSize: '0.7rem', fontWeight: '700', color: '#6b7280', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '0.35rem' }}>
                      📖 Study Today
                      {topicProgress && (
                        <span style={{ marginLeft: '0.5rem', fontWeight: '500', textTransform: 'none', letterSpacing: 0, color: '#9ca3af' }}>
                          ({topicProgress})
                        </span>
                      )}
                    </div>
                    <div style={{ fontSize: '0.95rem', color: 'var(--text-primary)', fontWeight: '500', lineHeight: '1.5' }}>
                      {session.topic_to_study}
                    </div>
                  </div>

                  {/* Progress bar */}
                  {session.total_topics > 0 && (
                    <div style={{ marginTop: '0.75rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', color: '#9ca3af', marginBottom: '0.25rem' }}>
                        <span>Progress</span>
                        <span>{session.completed_topics} / {session.total_topics} topics done</span>
                      </div>
                      <div style={{ height: '4px', backgroundColor: '#e5e7eb', borderRadius: '2px', overflow: 'hidden' }}>
                        <div style={{
                          height: '100%',
                          width: `${Math.min(100, (session.completed_topics / session.total_topics) * 100)}%`,
                          backgroundColor: 'var(--primary-color)',
                          borderRadius: '2px',
                          transition: 'width 0.4s ease'
                        }} />
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
