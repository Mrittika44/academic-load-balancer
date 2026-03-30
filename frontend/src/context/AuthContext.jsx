import React, { createContext, useState, useEffect } from 'react';
import api from '../services/api';

export const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchMe = async () => {
      try {
        const token = localStorage.getItem('token');
        if (token) {
          const res = await api.get('/auth/me');
          setUser(res.data.user);
          localStorage.setItem('user', JSON.stringify(res.data.user));
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchMe();
  }, []);

  const login = async (username, password) => {
    const res = await api.post('/auth/login', { username, password });
    const { token } = res.data;
    localStorage.setItem('token', token);
    
    // Fetch full user profile
    const profileRes = await api.get('/auth/me', { headers: { Authorization: `Bearer ${token}` } });
    const fullUser = profileRes.data.user;
    
    localStorage.setItem('user', JSON.stringify(fullUser));
    setUser(fullUser);
    return fullUser;
  };

  const register = async (username, password) => {
    await api.post('/auth/register', { username, password });
    return login(username, password);
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUser(null);
  };

  const updateExamDate = async (dateStr) => {
    await api.post('/auth/me', { tentative_exam_date: dateStr });
    const res = await api.get('/auth/me');
    setUser(res.data.user);
    localStorage.setItem('user', JSON.stringify(res.data.user));
  };

  const confirmSubjects = async () => {
    await api.post('/auth/confirm');
    const res = await api.get('/auth/me');
    setUser(res.data.user);
    localStorage.setItem('user', JSON.stringify(res.data.user));
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, updateExamDate, confirmSubjects, loading }}>
      {!loading && children}
    </AuthContext.Provider>
  );
};
