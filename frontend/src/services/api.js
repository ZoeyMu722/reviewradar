import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export async function getMetadata() {
  const response = await api.get('/metadata')
  return response.data
}

export async function searchRestaurants(payload) {
  const response = await api.post('/search', payload)
  return response.data
}

export default api
export async function compareRestaurants(payload) {
  const response = await api.post(
    "/compare",
    payload,
    {
      timeout: 180000,
    }
  );

  return response.data;
}