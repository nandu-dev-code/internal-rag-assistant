export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  approval_status?: string;
  requested_role?: string;
  department_id?: string;
  department_name?: string;
  roles: string[];
  active_role?: string;
}

export interface Department {
  id: string;
  name: string;
  description?: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
  department_id: string;
  requested_role: string;
}

export interface RegisterResponse {
  id: string;
  email: string;
  full_name: string;
  department_id?: string;
  department_name?: string;
  requested_role: string;
  approval_status: string;
  message: string;
}

export interface PendingRegistration {
  id: string;
  email: string;
  full_name: string;
  department_id?: string;
  department_name?: string;
  requested_role?: string;
  approval_status: string;
  hr_approved_at?: string;
  admin_approved_at?: string;
  rejection_reason?: string;
  created_at: string;
}

export interface Citation {
  document_id: string;
  document_version_id: string;
  title: string;
  page_number?: number;
  section_title?: string;
  supporting_text: string;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  status: string;
  created_at: string;
  citations?: Citation[];
}

export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface DocumentItem {
  id: string;
  title: string;
  description?: string;
  department_id?: string;
  department_name?: string;
  is_company_wide: boolean;
  latest_version?: number;
  status?: string;
  created_at: string;
}

export interface DocumentVersion {
  id: string;
  document_id: string;
  version_number: number;
  file_name: string;
  file_size_bytes: number;
  mime_type: string;
  status: string;
  processing_error?: string;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  user_id?: string;
  action: string;
  target_type: string;
  target_id?: string;
  details?: string;
  created_at: string;
}
