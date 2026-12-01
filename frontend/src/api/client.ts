import type {
  User, Message, Conversation, DocumentItem, DocumentVersion, AuditLogItem,
  Department, RegisterRequest, RegisterResponse, PendingRegistration
} from '../types';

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
  // Auth & Registration
  async getDepartments(): Promise<Department[]> {
    const res = await fetch(`${API_BASE}/auth/departments`);
    return handleResponse<Department[]>(res);
  },

  async register(payload: RegisterRequest): Promise<RegisterResponse> {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return handleResponse<RegisterResponse>(res);
  },

  async login(email: string, password: string, role?: string): Promise<User> {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify(role ? { email, password, role } : { email, password }),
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
  },

  // Registration Approvals (HR & Admin)
  async getPendingRegistrations(): Promise<PendingRegistration[]> {
    const res = await fetch(`${API_BASE}/registrations/pending`, {
      credentials: 'include',
    });
    return handleResponse<PendingRegistration[]>(res);
  },

  async hrApproveRegistration(userId: string, comments?: string): Promise<PendingRegistration> {
    const res = await fetch(`${API_BASE}/registrations/${userId}/hr-approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ comments }),
    });
    return handleResponse<PendingRegistration>(res);
  },

  async adminApproveRegistration(userId: string, roles?: string[], comments?: string): Promise<PendingRegistration> {
    const res = await fetch(`${API_BASE}/registrations/${userId}/admin-approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ roles, comments }),
    });
    return handleResponse<PendingRegistration>(res);
  },

  async rejectRegistration(userId: string, reason?: string): Promise<PendingRegistration> {
    const res = await fetch(`${API_BASE}/registrations/${userId}/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ reason }),
    });
    return handleResponse<PendingRegistration>(res);
  }
};
