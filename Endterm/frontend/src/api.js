const TOKEN_KEY = 'astralite_token';
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (token) => token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY);

function errorMessage(data) {
  if (typeof data === 'string') return data;
  if (Array.isArray(data)) return data.map(errorMessage).join(' ');
  if (data && typeof data === 'object') return Object.entries(data).map(([key,value]) => (key === 'detail' || key === 'non_field_errors' ? '' : key + ': ') + errorMessage(value)).join(' ');
  return 'Something went wrong.';
}
async function request(path, options = {}) {
  const token = getToken();
  const headers = { Accept: 'application/json' };
  if (token) headers.Authorization = 'Token ' + token;
  if (options.body !== undefined) headers['Content-Type'] = 'application/json';
  const response = await fetch('/api/' + path, {method: options.method || 'GET', headers, body: options.body === undefined ? undefined : JSON.stringify(options.body)});
  if (response.status === 204) return null;
  const content = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(errorMessage(content || response.statusText));
    error.status = response.status;
    throw error;
  }
  return content;
}
const collection = (name) => ({
  list: (params = '') => request(name + '/' + (params ? '?' + params : '')),
  detail: id => request(name + '/' + id + '/'),
  create: body => request(name + '/', {method: 'POST', body}),
  update: (id, body) => request(name + '/' + id + '/', {method: 'PATCH', body}),
  remove: id => request(name + '/' + id + '/', {method: 'DELETE'})
});
export const api = {
  signup: body => request('auth/signup/', {method:'POST',body}),
  login: body => request('auth/login/', {method:'POST',body}),
  logout: () => request('auth/logout/', {method:'POST'}),
  profile: () => request('profile/'),
  updateProfile: body => request('profile/', {method:'PATCH',body}),
  signs: {list: collection('signs').list, detail: collection('signs').detail},
  moods: {...collection('moods'), summary: () => request('moods/summary/')},
  journal: collection('journal'),
};
