import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add JWT automatically
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// -------------------------
// Types
// -------------------------
export interface LoginData {
  email: string;
  password: string;
}

export interface RegisterData {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
}

export interface Conversation {
  id: string;
  title: string;
  updated_at: string;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
}

// -------------------------
// Auth API
// -------------------------
export const authApi = {
  login: async (data: LoginData): Promise<TokenResponse> => {
    const response = await api.post('/auth/login', data);
    return response.data;
  },

  register: async (data: RegisterData): Promise<TokenResponse> => {
    const response = await api.post('/auth/register', data);
    return response.data;
  },

  refresh: async (refreshToken: string): Promise<TokenResponse> => {
    const response = await api.post('/auth/refresh', {
      refresh_token: refreshToken,
    });
    return response.data;
  },
};

// -------------------------
// Chats API
// -------------------------
export const chatsApi = {
  list: async (): Promise<Conversation[]> => {
    const response = await api.get('/chats/');
    return response.data;
  },

  // Backend ignores title, so we don't send it
  create: async (): Promise<Conversation> => {
    const response = await api.post('/chats/');
    return response.data;
  },

  getMessages: async (conversationId: string): Promise<Message[]> => {
    const response = await api.get(`/chats/${conversationId}/messages`);
    return response.data;
  },

  sendMessage: async (
    conversationId: string,
    content: string
  ): Promise<{ answer: string; message_id: string }> => {
    const response = await api.post(`/chats/${conversationId}/ask`, {
      content,
    });
    return response.data;
  },

  updateTitle: async (conversationId: string, title: string): Promise<Conversation> => {
    const response = await api.patch(`/chats/${conversationId}`, { title });
    return response.data;
  },

  delete: async (conversationId: string): Promise<{ status: string; id: string }> => {
    const response = await api.delete(`/chats/${conversationId}`);
    return response.data;
  },
};
