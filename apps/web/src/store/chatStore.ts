import { create } from 'zustand';
import { chatsApi, Conversation, Message } from '@/lib/api';

// ----------------------
// Helpers
// ----------------------
function generateTitle(content: string): string {
  const clean = content.trim().replace(/\n/g, ' ');
  return clean.length <= 30 ? clean : clean.substring(0, 30) + '...';
}

async function updateConversationTitle(
  id: string,
  title: string,
  setState: any
) {
  try {
    const result = await chatsApi.updateTitle(id, title);

    // Update local state
    setState((state: any) => ({
      conversations: state.conversations.map((c: any) =>
        c.id === id ? { ...c, title: result.title } : c
      ),
    }));
  } catch (err) {
    console.error('Error updating title:', err);
  }
}

// ----------------------
// Store definition
// ----------------------
interface ChatState {
  conversations: Conversation[];
  currentConversationId: string | null;
  messages: Message[];
  isLoading: boolean;
  error: string | null;

  resetChatStore: () => void;
  
  fetchConversations: () => Promise<void>;
  createConversation: () => Promise<void>;
  selectConversation: (id: string) => Promise<void>;
  sendMessage: (content: string) => Promise<void>;
  clearMessages: () => void;
  deleteConversation: (id: string) => Promise<void>;
  renameConversation: (id: string, title: string) => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  currentConversationId: null,
  messages: [],
  isLoading: false,
  error: null,

  resetChatStore: () => {
    set({
      conversations: [],
      currentConversationId: null,
      messages: [],
      isLoading: false,
      error: null
    });
  },
  // ---------------------------------------
  fetchConversations: async () => {
    try {
      set({ isLoading: true, error: null });
      const data = await chatsApi.list();
      set({ conversations: data, isLoading: false });
    } catch (err: any) {
      set({ error: err.message, isLoading: false });
    }
  },

  // ---------------------------------------
  createConversation: async () => {
    try {
      set({ isLoading: true });
      const conv = await chatsApi.create();
      set((state) => ({
        conversations: [conv, ...state.conversations],
        currentConversationId: conv.id,
        messages: [],
        isLoading: false,
      }));
    } catch (err: any) {
      set({ error: err.message, isLoading: false });
    }
  },

  // ---------------------------------------
  selectConversation: async (id: string) => {
    try {
      set({ isLoading: true, error: null, currentConversationId: id });
      const msgs = await chatsApi.getMessages(id);
      set({ messages: msgs, isLoading: false });
    } catch (err: any) {
      set({ error: err.message, isLoading: false });
    }
  },

  // ---------------------------------------
  sendMessage: async (content: string) => {
    const { currentConversationId, messages } = get();

    if (!currentConversationId) {
      await get().createConversation();
      return get().sendMessage(content);
    }

    try {
      set({ isLoading: true });

      // Optimistic user message
      const userMsg: Message = {
        id: `temp-${Date.now()}`,
        role: 'user',
        content,
        created_at: new Date().toISOString(),
      };

      // Auto-title for first message
      const conv = get().conversations.find(c => c.id === currentConversationId);
      if (conv && messages.length === 0) {
        const title = generateTitle(content);
        await updateConversationTitle(currentConversationId, title, set);
      }

      // Backend request
      const response = await chatsApi.sendMessage(currentConversationId, content);

      // Assistant message
      const assistantMsg: Message = {
        id: response.message_id,
        role: 'assistant',
        content: response.answer,
        created_at: new Date().toISOString(),
      };

      // Add both
      set({ messages: [...messages, userMsg, assistantMsg], isLoading: false });

    } catch (err: any) {
      set({ error: err.message, isLoading: false });
    }
  },

  // ---------------------------------------
  clearMessages: () => {
    set({ messages: [], currentConversationId: null });
  },

  // ---------------------------------------
  deleteConversation: async (id: string) => {
    try {
      set({ isLoading: true });
      await chatsApi.delete(id);

      const { conversations, currentConversationId } = get();
      const updated = conversations.filter(c => c.id !== id);

      if (currentConversationId === id) {
        set({
          conversations: updated,
          currentConversationId: null,
          messages: [],
          isLoading: false,
        });
      } else {
        set({ conversations: updated, isLoading: false });
      }
    } catch (err: any) {
      set({ error: err.message, isLoading: false });
    }
  },

  // ---------------------------------------
  renameConversation: async (id, title) => {
    try {
      set({ isLoading: true });
      const result = await chatsApi.updateTitle(id, title);

      set((state) => ({
        conversations: state.conversations.map((c) =>
          c.id === id ? { ...c, title: result.title } : c
        ),
        isLoading: false,
      }));
    } catch (err: any) {
      set({ error: err.message, isLoading: false });
    }
  },
}));
