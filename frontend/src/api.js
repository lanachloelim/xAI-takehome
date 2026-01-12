import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const searchPosts = async (query, filters = {}, sortBy = 'relevance', limit = 20, offset = 0) => {
  const response = await api.post('/search', {
    query,
    filters,
    sort_by: sortBy,
    limit,
    offset,
  });
  return response.data;
};

export const quickSearch = async (query) => {
  const response = await api.get('/search/quick', { params: { q: query } });
  return response.data;
};

export const understandQuery = async (query) => {
  const response = await api.post('/search/understand', null, { params: { query } });
  return response.data;
};

export const getAccounts = async () => {
  const response = await api.get('/accounts');
  return response.data;
};

export const getPosts = async (skip = 0, limit = 20, sortBy = 'date') => {
  const response = await api.get('/posts', { params: { skip, limit, sort_by: sortBy } });
  return response.data;
};

export const scrapeAccount = async (username, maxPosts = 10) => {
  const response = await api.post('/accounts/scrape', null, {
    params: { username, max_posts: maxPosts },
  });
  return response.data;
};

export const seedDatabase = async () => {
  const response = await api.post('/seed');
  return response.data;
};

export const getStats = async () => {
  const response = await api.get('/stats');
  return response.data;
};

export default api;
