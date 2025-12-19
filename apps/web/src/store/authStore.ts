import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { authApi, LoginData, RegisterData } from '@/lib/api';

// ✅ Import chat store to reset it after login/register
import { useChatStore } from '@/store/chatStore';

interface AuthState {
  token: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  email: string | null;
  login: (data: LoginData) => Promise<void>;
  register: (data: RegisterData) => Promise<void>;
  logout: () => void;
  setEmail: (email: string) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      refreshToken: null,
      isAuthenticated: false,
      email: null,

      // -------------------------------------------
      // LOGIN
      // -------------------------------------------
      login: async (data: LoginData) => {
        const response = await authApi.login(data);

        // Save token
        localStorage.setItem('token', response.access_token);

        // Reset chat state when logging in as a new user
        useChatStore.getState().resetChatStore();

        set({
          token: response.access_token,
          refreshToken: response.refresh_token,
          isAuthenticated: true,
          email: data.email,
        });
      },

      // -------------------------------------------
      // REGISTER
      // -------------------------------------------
      register: async (data: RegisterData) => {
        const response = await authApi.register(data);

        // Save token
        localStorage.setItem('token', response.access_token);

        // 🧹 Reset chat state when registering a new user
        useChatStore.getState().resetChatStore();

        set({
          token: response.access_token,
          refreshToken: response.refresh_token,
          isAuthenticated: true,
          email: data.email,
        });
      },

      // -------------------------------------------
      // LOGOUT
      // -------------------------------------------
      logout: () => {
        localStorage.removeItem('token');

        // 🧹 Clear chat store on logout too
        useChatStore.getState().resetChatStore();

        set({
          token: null,
          refreshToken: null,
          isAuthenticated: false,
          email: null,
        });
      },

      setEmail: (email: string) => {
        set({ email });
      },
    }),
    {
      name: 'auth-storage',
    }
  )
);
