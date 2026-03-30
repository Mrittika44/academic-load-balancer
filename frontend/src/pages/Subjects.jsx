import React, { useState, useEffect, useContext } from 'react';
import api from '../services/api';
import { AuthContext } from '../context/AuthContext';

const DIFFICULTY_COLOR = { easy: '#22c55e', medium: '#f59e0b', hard: '#ef4444' };

function SubjectCard({ s, onDelete, locked }) {
  const [expanded, setExpanded] = useState(false);

  const topicsLeft = s.total_topics - s.completed_topics;
  const pct = s.total_topics > 0
    ? Math.round((s.completed_topics / s.total_topics) * 100)
    : 0;

  const diffLabel = s.difficulty <= 0.8 ? 'Easy'
    : s.difficulty <= 1.3 ? 'Medium'
    : s.difficulty <= 1.8 ? 'Hard' : 'Very Hard';
  const diffColor = s.difficulty <= 0.8 ? '#22c55e'
    : s.difficulty <= 1.3 ? '#f59e0b'
    : s.difficulty <= 1.8 ? '#ef4444' : '#7c3aed';

  return (
    <div className="card" style={{ padding: '1.5rem' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <h3 style={{ margin: 0, fontSize: '1.05rem' }}>{s.title}</h3>
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <span style={{
            backgroundColor: diffColor + '22', color: diffColor,
            border: `1px solid ${diffColor}`,
            padding: '0.2rem 0.55rem', borderRadius: '20px',
            fontSize: '0.7rem', fontWeight: '700'
          }}>
            {diffLabel} ({s.difficulty})
          </span>
          {!locked && (
            <button onClick={() => onDelete(s.id)}
              style={{ color: 'var(--danger-color)', background: 'none', border: 'none', cursor: 'pointer', fontSize: '1.2rem' }}>
              &times;
            </button>
          )}
        </div>
      </div>

      {/* Meta grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.4rem', marginTop: '0.9rem', fontSize: '0.82rem', color: 'var(--text-secondary)' }}>
        <div>Type: <strong style={{ color: 'var(--text-primary)' }}>{s.subject_type}</strong></div>
        <div>Credits: <strong style={{ color: 'var(--text-primary)' }}>{s.credits}</strong></div>
        <div>Units: <strong style={{ color: 'var(--text-primary)' }}>{s.units}</strong></div>
      </div>

      {/* Topic progress */}
      {s.total_topics > 0 && (
        <div style={{ marginTop: '0.9rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: '#6b7280', marginBottom: '0.3rem' }}>
            <span>Topics studied</span>
            <span>{s.completed_topics} / {s.total_topics} ({pct}%)</span>
          </div>
          <div style={{ height: '5px', backgroundColor: '#e5e7eb', borderRadius: '3px', overflow: 'hidden' }}>
            <div style={{
              height: '100%', width: `${pct}%`,
              backgroundColor: 'var(--primary-color)', borderRadius: '3px',
              transition: 'width 0.4s ease'
            }} />
          </div>
          <p style={{ fontSize: '0.78rem', color: '#6b7280', marginTop: '0.4rem' }}>
            {topicsLeft > 0 ? `${topicsLeft} topics remaining` : '✅ All topics covered!'}
          </p>
        </div>
      )}

      {/* Topic list accordion */}
      {s.topics && s.topics.length > 0 && (
        <div style={{ marginTop: '0.75rem' }}>
          <button
            onClick={() => setExpanded(!expanded)}
            style={{
              background: 'none', border: 'none', cursor: 'pointer',
              fontSize: '0.8rem', color: 'var(--primary-color)', fontWeight: '600',
              padding: 0, display: 'flex', alignItems: 'center', gap: '0.25rem'
            }}
          >
            {expanded ? '▾' : '▸'} {expanded ? 'Hide' : 'Show'} topics ({s.topics.length})
          </button>
          {expanded && (
            <ol style={{
              marginTop: '0.6rem', paddingLeft: '1.4rem',
              fontSize: '0.8rem', color: 'var(--text-secondary)',
              lineHeight: '1.7', maxHeight: '200px', overflowY: 'auto'
            }}>
              {s.topics.map((t, i) => {
                const rating = s.topic_difficulties?.[t] || 'medium';
                const studied = i < s.completed_topics;
                return (
                  <li key={i} style={{
                    color: studied ? '#9ca3af' : 'var(--text-primary)',
                    textDecoration: studied ? 'line-through' : 'none',
                    display: 'flex', gap: '0.4rem', alignItems: 'flex-start'
                  }}>
                    <span style={{ color: DIFFICULTY_COLOR[rating], fontSize: '0.65rem', marginTop: '3px', flexShrink: 0 }}>●</span>
                    {t}
                  </li>
                );
              })}
            </ol>
          )}
        </div>
      )}
    </div>
  );
}

export default function Subjects() {
  const { user, updateExamDate, confirmSubjects } = useContext(AuthContext);
  const [subjects, setSubjects]         = useState([]);
  const [loading, setLoading]           = useState(true);
  const [adding, setAdding]             = useState(false);
  const [parseResult, setParseResult]   = useState(null);  // show feedback after upload
  const [title, setTitle]               = useState('');
  const [file, setFile]                 = useState(null);
  const [localExamStr, setLocalExamStr] = useState(user?.tentative_exam_date || '');

  useEffect(() => { fetchSubjects(); }, []);

  const fetchSubjects = async () => {
    try {
      const res = await api.get('/subjects/');
      setSubjects(res.data.subjects);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleAddSubject = async (e) => {
    e.preventDefault();
    setAdding(true);
    setParseResult(null);
    
    const formData = new FormData();
    formData.append('title', title);
    if (file) formData.append('syllabus', file);
    
    try {
      const res = await api.post('/subjects/', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setParseResult(res.data.parsed_data);
      fetchSubjects();
      setTitle('');
      setFile(null);
      e.target.reset();
    } catch (err) {
      console.error(err);
      alert(err.response?.data?.message || 'Error adding subject');
    } finally {
      setAdding(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this subject?')) return;
    try {
      await api.delete(`/subjects/${id}`);
      fetchSubjects();
    } catch (e) {
      alert('Failed to delete subject');
    }
  };

  const handleUpdateExamDate = async () => {
    if (!localExamStr) return;
    try {
      await updateExamDate(localExamStr);
      alert('Exam date updated');
    } catch (e) {
      alert('Failed to update exam date');
    }
  };

  const handleConfirm = async () => {
    if (subjects.length === 0) return alert('Add subjects first!');
    if (!window.confirm('Are you sure? This locks your subject list permanently.')) return;
    try {
      await confirmSubjects();
      alert('Subjects confirmed!');
    } catch (e) {
      alert('Failed to confirm');
    }
  };

  return (
    <div className="container">
      {/* Exam date row */}
      <div className="card" style={{ marginBottom: '2rem', display: 'flex', alignItems: 'flex-end', gap: '1rem' }}>
        <div className="input-group" style={{ marginBottom: 0, flex: 1 }}>
          <label>Tentative First Exam Date</label>
          <input type="date" value={localExamStr} onChange={(e) => setLocalExamStr(e.target.value)} />
        </div>
        <button className="btn btn-secondary" onClick={handleUpdateExamDate} style={{ width: 'auto' }}>
          Save Date
        </button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) minmax(0, 1fr)', gap: '2rem' }}>

        {/* Subjects list */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
            <h2 style={{ margin: 0 }}>My Subjects</h2>
            {!user?.subjects_confirmed && subjects.length > 0 && (
              <button className="btn btn-success" onClick={handleConfirm} style={{ width: 'auto', padding: '0.5rem 1rem' }}>
                Confirm All
              </button>
            )}
            {user?.subjects_confirmed && (
              <span style={{ color: 'var(--success-color)', fontWeight: 'bold' }}>✓ Locked</span>
            )}
          </div>

          {loading ? <p>Loading...</p> : subjects.length === 0 ? (
            <div className="card">
              <p style={{ color: 'var(--text-secondary)' }}>You haven't added any subjects yet.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {subjects.map(s => (
                <SubjectCard
                  key={s.id}
                  s={s}
                  onDelete={handleDelete}
                  locked={user?.subjects_confirmed}
                />
              ))}
            </div>
          )}
        </div>

        {/* Add subject form */}
        <div>
          <h2 style={{ marginBottom: '1.5rem' }}>Add Subject</h2>
          {user?.subjects_confirmed ? (
            <div className="card">
              <p style={{ color: 'var(--text-secondary)' }}>
                You have confirmed your subjects for this semester. No more changes allowed.
              </p>
            </div>
          ) : (
            <div className="card">
              <p style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem', fontSize: '0.875rem' }}>
                Upload your syllabus (PDF/Image). The system will extract the exact credits, units, subject type, and the complete list of topics — verbatim from your document.
              </p>
              <form onSubmit={handleAddSubject}>
                <div className="input-group">
                  <label>Subject Title</label>
                  <input
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    required
                    placeholder="e.g. Data Structures & Algorithms"
                  />
                </div>
                <div className="input-group">
                  <label>Syllabus File (PDF or Image)</label>
                  <input
                    type="file"
                    accept=".pdf,image/*"
                    onChange={(e) => setFile(e.target.files[0])}
                    style={{ border: '1px dashed var(--border-color)', backgroundColor: 'transparent' }}
                  />
                </div>
                <button type="submit" className="btn btn-primary" disabled={adding}>
                  {adding ? '🔍 Analyzing Syllabus...' : 'Add Subject & Process Syllabus'}
                </button>
              </form>

              {/* Parse result feedback */}
              {parseResult && (
                <div style={{
                  marginTop: '1.25rem',
                  backgroundColor: '#f0fdf4',
                  border: '1px solid #bbf7d0',
                  borderRadius: '8px',
                  padding: '1rem',
                  fontSize: '0.82rem'
                }}>
                  <strong style={{ color: '#166534' }}>✅ Extracted from syllabus:</strong>
                  <div style={{ marginTop: '0.5rem', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.25rem 1rem', color: '#374151' }}>
                    <div>Credits: <strong>{parseResult.credits ?? 'Not found'}</strong></div>
                    <div>Units: <strong>{parseResult.units ?? 'Not found'}</strong></div>
                    <div>Type: <strong>{parseResult.subject_type}</strong></div>
                    <div>Difficulty: <strong>{parseResult.difficulty}</strong></div>
                    <div style={{ gridColumn: '1/-1' }}>Topics found: <strong>{parseResult.topics_count}</strong></div>
                  </div>
                  {parseResult.topics_preview?.length > 0 && (
                    <div style={{ marginTop: '0.5rem' }}>
                      <em style={{ color: '#6b7280' }}>Preview: {parseResult.topics_preview.join(' · ')}</em>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
