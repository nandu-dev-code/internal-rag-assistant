import type { User, Message, Conversation, DocumentItem, DocumentVersion, AuditLogItem } from '../types';

const API_BASE = '/api/v1';

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let errorDetail = 'An error occurred';
    try {
      const errJson = await res.json();
      errorDetail = errJson.detail?.message || errJson.error?.message || JSON.stringify(errJson);
    } catch {
      errorDetail = await res.text();
    }
    throw new Error(errorDetail);
  }
  return res.json();
}

export const api = {
  // Auth
  async login(email: string, password: string): Promise<User> {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ email, password }),
    });
    return handleResponse<User>(res);
  },

  async logout(): Promise<void> {
    await fetch(`${API_BASE}/auth/logout`, {
      method: 'POST',
      credentials: 'include',
    });
  },

  async getMe(): Promise<User> {
    const res = await fetch(`${API_BASE}/auth/me`, {
      credentials: 'include',
    });
    return handleResponse<User>(res);
  },

  // Questions & Conversations
  async askQuestion(question: string, conversation_id?: string | null): Promise<any> {
    const res = await fetch(`${API_BASE}/questions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ question, conversation_id }),
    });
    return handleResponse<any>(res);
  },

  async getConversations(): Promise<Conversation[]> {
    const res = await fetch(`${API_BASE}/conversations`, {
      credentials: 'include',
    });
    return handleResponse<Conversation[]>(res);
  },

  async getMessages(conversationId: string): Promise<Message[]> {
    const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages`, {
      credentials: 'include',
    });
    return handleResponse<Message[]>(res);
  },

  async submitFeedback(messageId: string, rating: string, comment?: string): Promise<void> {
    const res = await fetch(`${API_BASE}/messages/${messageId}/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ rating, comment }),
    });
    return handleResponse<void>(res);
  },

  // Documents
  async getDocuments(): Promise<DocumentItem[]> {
    const res = await fetch(`${API_BASE}/documents`, {
      credentials: 'include',
    });
    return handleResponse<DocumentItem[]>(res);
  },

  async uploadDocument(formData: FormData): Promise<DocumentItem> {
    const res = await fetch(`${API_BASE}/documents`, {
      method: 'POST',
      credentials: 'include',
      body: formData,
    });
    return handleResponse<DocumentItem>(res);
  },

  // Reviews
  async getPendingReviews(): Promise<DocumentVersion[]> {
    const res = await fetch(`${API_BASE}/reviews/pending`, {
      credentials: 'include',
    });
    return handleResponse<DocumentVersion[]>(res);
  },

  async reviewVersion(versionId: string, status: 'approved' | 'rejected', comments?: string): Promise<DocumentVersion> {
    const res = await fetch(`${API_BASE}/document-versions/${versionId}/review`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ status, comments }),
    });
    return handleResponse<DocumentVersion>(res);
  },

  // Admin
  async getUsers(): Promise<User[]> {
    const res = await fetch(`${API_BASE}/admin/users`, {
      credentials: 'include',
    });
    return handleResponse<User[]>(res);
  },

  async updateUserPermissions(userId: string, roles: string[], is_active?: boolean): Promise<User> {
    const res = await fetch(`${API_BASE}/admin/users/${userId}/permissions`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ roles, is_active }),
    });
    return handleResponse<User>(res);
  },

  async getAuditLogs(): Promise<AuditLogItem[]> {
    const res = await fetch(`${API_BASE}/admin/audit-logs`, {
      credentials: 'include',
    });
    return handleResponse<AuditLogItem[]>(res);
  }
};
