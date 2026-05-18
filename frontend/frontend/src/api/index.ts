import axios from 'axios';
import type { User, Case, CaseProgress, Notification, CaseDocument, CourtReminder } from '@/types';

const getApiBaseUrl = () => {
  if (typeof window !== 'undefined' && window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
    return `${window.location.protocol}//${window.location.hostname}:8000/api/v1`;
  }
  return '/api/v1';
};

const api = axios.create({
  baseURL: getApiBaseUrl(),
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // 不处理登录接口的 401 错误，让登录页面自己处理
      const isLoginRequest = error.config?.url?.includes('/auth/login');
      if (!isLoginRequest) {
        localStorage.removeItem('token');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  getCurrentUser: async (): Promise<User> => {
    const response = await api.get('/auth/me');
    return response.data;
  },
  login: async (username: string, password: string): Promise<{ access_token: string }> => {
    const params = new URLSearchParams();
    params.append('username', username);
    params.append('password', password);
    const response = await api.post('/auth/login', params, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
    return response.data;
  },
};

export const userApi = {
  getUsers: async (): Promise<User[]> => {
    const response = await api.get('/users/');
    return response.data;
  },
  createUser: async (userData: {
    username: string;
    password: string;
    full_name: string;
    role: string;
    department: string;
    email: string;
    phone: string;
  }): Promise<User> => {
    const response = await api.post('/users/', userData);
    return response.data;
  },
  updateUser: async (userData: {
    id: number;
    username: string;
    full_name: string;
    role: string;
    department: string;
    email: string;
    phone: string;
  }): Promise<User> => {
    const response = await api.put(`/users/${userData.id}`, userData);
    return response.data;
  },
  deleteUser: async (id: number): Promise<void> => {
    await api.delete(`/users/${id}`);
  },
};

export const caseApi = {
  getCases: async (params?: {
    case_type?: string;
    risk_level?: string;
    stage?: string;
    keyword?: string;
    handler?: string;
    skip?: number;
    limit?: number;
  }): Promise<{ cases: Case[]; total: number }> => {
    const response = await api.get('/cases/', { params });
    return response.data;
  },

  getCase: async (id: number): Promise<Case> => {
    const response = await api.get(`/cases/${id}`);
    return response.data;
  },

  createCase: async (data: Partial<Case>): Promise<{ case: Case; is_new: boolean }> => {
    const { id, handler_id, recovery_amount, created_at, updated_at, is_active,
            first_instance_date, second_instance_date, retrial_date, execution_date,
            closed_date, evidence_deadline, appeal_deadline, retrial_deadline,
            execution_deadline, ...caseData } = data;
    const response = await api.post('/cases/', caseData);
    return response.data;
  },

  updateCase: async (id: number, data: Partial<Case>): Promise<Case> => {
    const response = await api.put(`/cases/${id}`, data);
    return response.data;
  },

  deleteCase: async (id: number): Promise<void> => {
    await api.delete(`/cases/${id}`);
  },

  batchDeleteCases: async (caseIds: number[]): Promise<{ message: string }> => {
    const response = await api.delete('/cases/batch/delete', {
      data: { case_ids: caseIds }
    });
    return response.data;
  },

  addProgress: async (caseId: number, data: Partial<CaseProgress>): Promise<CaseProgress> => {
    const response = await api.post(`/cases/${caseId}/progress`, data);
    return response.data;
  },

  getProgress: async (caseId: number): Promise<CaseProgress[]> => {
    const response = await api.get(`/cases/${caseId}/progress`);
    return response.data;
  },

  exportCases: async (params?: {
    case_type?: string;
    risk_level?: string;
    stage?: string;
    keyword?: string;
  }): Promise<Blob> => {
    const response = await api.get('/cases/export', {
      params,
      responseType: 'blob',
    });
    return response.data;
  },
};

export const documentApi = {
  upload: async (caseId: number, file: File, description?: string, document_category?: string): Promise<CaseDocument> => {
    const formData = new FormData();
    formData.append('case_id', String(caseId));
    formData.append('file', file);
    if (description) {
      formData.append('description', description);
    }
    if (document_category) {
      formData.append('document_category', document_category);
    }
    const response = await api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  getCaseDocuments: async (caseId: number): Promise<CaseDocument[]> => {
    const response = await api.get(`/documents/case/${caseId}`);
    return response.data;
  },

  parseDocument: async (documentId: number): Promise<{ status: string; result?: any; message: string }> => {
    const response = await api.post(`/documents/${documentId}/parse`);
    return response.data;
  },

  parseExcelToCases: async (documentId: number): Promise<{ status: string; cases?: any[]; message: string }> => {
    const response = await api.post(`/documents/${documentId}/parse-excel`);
    return response.data;
  },

  deleteDocument: async (documentId: number): Promise<void> => {
    await api.delete(`/documents/${documentId}`);
  },

  downloadDocument: async (documentId: number): Promise<Blob> => {
    const response = await api.get(`/documents/${documentId}/download`, {
      responseType: 'blob',
    });
    return response.data;
  },

  getDownloadUrl: (documentId: number): string => {
    return `${getApiBaseUrl()}/documents/${documentId}/download`;
  },
};

export const reminderApi = {
  getReminders: async () => {
    const response = await api.get('/reminders/reminders');
    return response.data;
  },

  getNotifications: async (skip = 0, limit = 50): Promise<{ notifications: Notification[]; unread_count: number }> => {
    const response = await api.get('/reminders/notifications', { params: { skip, limit } });
    return response.data;
  },

  markNotificationRead: async (id: number): Promise<void> => {
    await api.put(`/reminders/notifications/${id}/read`);
  },

  markReminderComplete: async (id: number): Promise<void> => {
    await api.put(`/reminders/reminders/${id}/complete`);
  },
};

export interface EmailConfig {
  smtp_host: string;
  smtp_port: number;
  smtp_user: string;
  smtp_password: string;
  emails_from_email: string;
  emails_from_name: string;
}

export interface Statistics {
  total_cases: number;
  active_cases: number;
  closed_cases: number;
  major_cases: number;
  total_subject_amount: number;
  total_claim_amount: number;
  total_recovery_amount: number;
  total_expenses: number;
  cases_by_type: Record<string, number>;
  cases_by_stage: Record<string, number>;
  cases_by_risk: Record<string, number>;
  monthly_stats: Array<{
    month: string;
    new_cases: number;
    closed_cases: number;
    subject_amount: number;
  }>;
  lawyer_stats: Array<{
    lawyer_name: string;
    lawyer_firm: string;
    case_count: number;
    total_subject_amount: number;
    total_lawyer_fee: number;
  }>;
  recent_cases: Array<{
    id: number;
    case_number: string;
    case_name: string;
    case_type: string;
    risk_level: string;
    stage: string;
    subject_amount: number;
    created_at: string;
  }>;
}

export interface Expense {
  id: number;
  case_id: number;
  expense_type: string;
  amount: number;
  payment_date?: string;
  payee?: string;
  description?: string;
  invoice_number?: string;
  budget_amount?: number;
  is_over_budget: boolean;
}

export const statisticsApi = {
  getStatistics: async (): Promise<Statistics> => {
    const response = await api.get('/statistics/statistics');
    return response.data;
  },

  getExpenses: async (caseId?: number): Promise<Expense[]> => {
    const response = await api.get('/statistics/expenses', { params: { case_id: caseId } });
    return response.data;
  },

  createExpense: async (data: Partial<Expense> & { case_id: number; expense_type: string; amount: number }): Promise<Expense> => {
    const response = await api.post('/statistics/expenses', data);
    return response.data;
  },

  getOverBudgetExpenses: async (): Promise<any[]> => {
    const response = await api.get('/statistics/expenses/over-budget');
    return response.data;
  },

  getExpenseSummary: async (): Promise<{ total: number; by_type: Record<string, number>; by_case: any[] }> => {
    const response = await api.get('/statistics/expenses/summary');
    return response.data;
  },
};

export interface AuditLog {
  id: number;
  user_id: number;
  username: string;
  action: string;
  entity_type: string;
  entity_id: number;
  case_id: number;
  case_number: string;
  case_name: string;
  field_name: string;
  old_value: string;
  new_value: string;
  description: string;
  created_at: string;
}

export const auditApi = {
  getAuditLogs: async (params?: {
    skip?: number;
    limit?: number;
    case_id?: number;
    user_id?: number;
    action?: string;
    keyword?: string;
  }): Promise<{ total: number; logs: AuditLog[] }> => {
    const response = await api.get('/audit/', { params });
    return response.data;
  },

  getCaseAuditLogs: async (caseId: number, params?: {
    skip?: number;
    limit?: number;
  }): Promise<{ total: number; logs: AuditLog[] }> => {
    const response = await api.get(`/audit/case/${caseId}`, { params });
    return response.data;
  },
};

export const courtReminderApi = {
  getCourtReminders: async (params?: {
    keyword?: string;
    court_date_from?: string;
    court_date_to?: string;
    handler_id?: number;
    skip?: number;
    limit?: number;
  }): Promise<CourtReminder[]> => {
    const response = await api.get('/court-reminders/', { params });
    return response.data;
  },

  createCourtReminder: async (data: Partial<CourtReminder>): Promise<CourtReminder> => {
    const response = await api.post('/court-reminders/', data);
    return response.data;
  },

  updateCourtReminder: async (id: number, data: Partial<CourtReminder>): Promise<CourtReminder> => {
    const response = await api.put(`/court-reminders/${id}`, data);
    return response.data;
  },

  deleteCourtReminder: async (id: number): Promise<void> => {
    await api.delete(`/court-reminders/${id}`);
  },
};

export const settingsApi = {
  getEmailConfig: async (): Promise<EmailConfig> => {
    const response = await api.get('/settings/email-config');
    return response.data;
  },

  saveEmailConfig: async (config: EmailConfig): Promise<{ message: string }> => {
    const response = await api.post('/settings/email-config', config);
    return response.data;
  },

  testEmail: async (toEmail: string): Promise<{ success: boolean; message: string }> => {
    const response = await api.post('/settings/email-test', { to_email: toEmail });
    return response.data;
  },

  getEmailRecipients: async (): Promise<any[]> => {
    const response = await api.get('/settings/email-recipients');
    return response.data;
  },

  saveEmailRecipients: async (recipients: any[]): Promise<{ message: string; recipients: any[] }> => {
    const response = await api.post('/settings/email-recipients', { recipients });
    return response.data;
  },

  testEmailToRecipients: async (): Promise<{ success: boolean; message: string }> => {
    const response = await api.post('/settings/email-test-to-recipients');
    return response.data;
  },
};

export const handlerApi = {
  getHandlers: async (): Promise<import('@/types').Handler[]> => {
    const response = await api.get('/handlers');
    return response.data;
  },

  createHandler: async (name: string): Promise<import('@/types').Handler> => {
    const response = await api.post('/handlers', { name });
    return response.data;
  },

  updateHandler: async (id: number, name: string): Promise<import('@/types').Handler> => {
    const response = await api.put(`/handlers/${id}`, { name });
    return response.data;
  },

  deleteHandler: async (id: number): Promise<{ message: string }> => {
    const response = await api.delete(`/handlers/${id}`);
    return response.data;
  },
};

export interface CaseSummaryResult {
  case_summary: string;
  document_list: string;
  claim_comparison: string;
  legal_risk_analysis: string;
}

export const aiApi = {
  getCaseSummary: async (caseId: number, model: string = 'local'): Promise<CaseSummaryResult> => {
    const response = await api.post('/chat/case-summary', { case_id: caseId, model });
    return response.data;
  },
};

export default api;
