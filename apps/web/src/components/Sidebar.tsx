'use client';

import { useEffect, useState } from 'react';
import { useChatStore } from '@/store/chatStore';
import { useAuthStore } from '@/store/authStore';
import { useTheme } from '@/contexts/ThemeContext';
import { Plus, MessageSquare, LogOut, User, Trash2, Edit2, Moon, Sun, Menu, X } from 'lucide-react';
import { useRouter } from 'next/navigation';
import RenameModal from './RenameModal';

interface SidebarProps {
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
}

export default function Sidebar({ sidebarOpen, setSidebarOpen }: SidebarProps) {
  const { conversations, currentConversationId, fetchConversations, createConversation, selectConversation, deleteConversation, renameConversation } =
    useChatStore();
  const { email, logout } = useAuthStore();
  const { theme, toggleTheme } = useTheme();
  const router = useRouter();
  const [openMenuId, setOpenMenuId] = useState<string | null>(null);
  const [renameModalOpen, setRenameModalOpen] = useState(false);
  const [conversationToRename, setConversationToRename] = useState<{ id: string; title: string } | null>(null);

  useEffect(() => {
    fetchConversations();
  }, [fetchConversations]);

  const handleLogout = () => {
    logout();
    router.push('/');
  };

  const handleNewChat = async () => {
    await createConversation();
  };

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (confirm('Are you sure you want to delete this conversation?')) {
      await deleteConversation(id);
      setOpenMenuId(null);
    }
  };

  const handleRenameClick = (id: string, title: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setConversationToRename({ id, title });
    setRenameModalOpen(true);
    setOpenMenuId(null);
  };

  const handleRename = async (newTitle: string) => {
    if (conversationToRename) {
      await renameConversation(conversationToRename.id, newTitle);
      setConversationToRename(null);
    }
  };

  const handleSelectConversation = (id: string) => {
    selectConversation(id);
    setSidebarOpen(false); // Close sidebar on mobile after selecting
  };

  return (
    <>
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <div
        className={`fixed lg:relative inset-y-0 left-0 z-50 w-80 bg-gray-900 dark:bg-gray-950 text-white flex flex-col h-full transform transition-transform duration-300 ease-in-out lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
      {/* Header */}
      <div className="p-4 border-b border-gray-800 dark:border-gray-700">
        <div className="flex items-center justify-between mb-4 lg:hidden">
          <h2 className="text-lg font-semibold">Conversations</h2>
          <button
            onClick={() => setSidebarOpen(false)}
            className="p-2 hover:bg-gray-800 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <button
          onClick={handleNewChat}
          className="w-full flex items-center gap-3 bg-primary-600 hover:bg-primary-700 px-4 py-3 rounded-lg transition-colors"
        >
          <Plus className="w-5 h-5" />
          <span className="font-medium">New conversation</span>
        </button>
      </div>

      {/* Conversations */}
      <div className="flex-1 overflow-y-auto p-4 space-y-2">
        <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Conversations
        </h2>
        {conversations.length === 0 ? (
          <p className="text-sm text-gray-500 text-center py-8">
            No conversations yet
          </p>
        ) : (
          conversations.map((conv) => (
            <div key={conv.id} className="relative group">
              <button
                onClick={() => handleSelectConversation(conv.id)}
                className={`w-full text-left px-4 py-3 rounded-lg transition-colors flex items-center gap-3 ${
                  currentConversationId === conv.id
                    ? 'bg-gray-800 text-white'
                    : 'hover:bg-gray-800 text-gray-300'
                }`}
              >
                <MessageSquare className="w-5 h-5 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="font-medium truncate">{conv.title}</p>
                  <p className="text-xs text-gray-500">
                    {conv.updated_at ? new Date(conv.updated_at).toLocaleDateString('en-US') : 'Recent'}
                  </p>
                </div>
                
                {/* Action buttons */}
                <div className="flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity flex gap-1">
                  <button
                    onClick={(e) => handleRenameClick(conv.id, conv.title, e)}
                    className="p-1.5 hover:bg-gray-700 rounded transition-colors"
                    title="Rename"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={(e) => handleDelete(conv.id, e)}
                    className="p-1.5 hover:bg-red-600 rounded transition-colors"
                    title="Delete"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </button>
            </div>
          ))
        )}
      </div>

      {/* Usuario y controles */}
      <div className="p-4 border-t border-gray-800 dark:border-gray-700 space-y-3">
        {/* Toggle de tema */}
        <button
          onClick={toggleTheme}
          className="w-full flex items-center gap-3 px-4 py-2 hover:bg-gray-800 dark:hover:bg-gray-700 rounded-lg transition-colors"
        >
          {theme === 'dark' ? (
            <>
              <Sun className="w-5 h-5 text-yellow-400" />
              <span className="text-sm">Light Mode</span>
            </>
          ) : (
            <>
              <Moon className="w-5 h-5 text-blue-400" />
              <span className="text-sm">Dark Mode</span>
            </>
          )}
        </button>

        {/* Usuario */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary-600 rounded-full flex items-center justify-center">
              <User className="w-6 h-6" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate">{email}</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="p-2 hover:bg-gray-800 dark:hover:bg-gray-700 rounded-lg transition-colors"
            title="Sign out"
          >
            <LogOut className="w-5 h-5 text-gray-400" />
          </button>
        </div>
      </div>

      {/* Rename modal */}
      <RenameModal
        isOpen={renameModalOpen}
        currentTitle={conversationToRename?.title || ''}
        onClose={() => {
          setRenameModalOpen(false);
          setConversationToRename(null);
        }}
        onRename={handleRename}
      />
      </div>
    </>
  );
}

