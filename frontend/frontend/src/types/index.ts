export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: '部门负责人' | '承办人' | '管理层';
  department?: string;
  phone?: string;
  wechat?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export type CaseType =
  | '非诉'
  | '诉讼-非经销商'
  | '诉讼-经销商'
  | '诉讼-劳动'
  | '知识产权';

export type RiskLevel = '重大' | '普通' | '小额';

export type CaseStage = 
  | '立案'
  | '一审'
  | '二审'
  | '再审'
  | '执行'
  | '已结案';

export interface Case {
  id: number;
  case_number: string;
  case_name: string;
  case_type: CaseType;
  risk_level: RiskLevel;
  stage: CaseStage;
  handler_id: number;
  handlers?: string;
  subject_amount: number;
  claim_amount: number;
  recovery_amount: number;
  court_name?: string;
  case_number_court?: string;
  plaintiff?: string;
  defendant?: string;
  third_party?: string;
  filing_date?: string;
  first_instance_date?: string;
  second_instance_date?: string;
  retrial_date?: string;
  execution_date?: string;
  closed_date?: string;
  evidence_deadline?: string;
  appeal_deadline?: string;
  retrial_deadline?: string;
  execution_deadline?: string;
  lawyer_name?: string;
  lawyer_firm?: string;
  lawyer_fee: number;
  property_preservation?: string;
  summary?: string;
  current_status?: string;
  next_action?: string;
  is_manual_major: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CourtReminder {
  id: number;
  court_date: string;
  court_name?: string;
  handler_id: number;
  court_time?: string;
  subject_amount?: number;
  case_name?: string;
  plaintiff?: string;
  defendant?: string;
  is_active?: boolean;
  case_id?: number;
  hearing_status?: string;
}

export interface CaseProgress {
  id: number;
  case_id: number;
  progress_date: string;
  stage?: CaseStage;
  content: string;
  previous_content?: string;
  mentioned_users?: string;
  created_by?: number;
  created_at: string;
  updated_at: string;
}

export interface Reminder {
  id: number;
  case_id: number;
  case_number?: string;
  case_name?: string;
  user_id: number;
  reminder_type: string;
  deadline: string;
  remind_7_days: boolean;
  remind_3_days: boolean;
  remind_1_day: boolean;
  email_sent: boolean;
  wechat_sent: boolean;
  enterprise_wechat_sent: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Notification {
  id: number;
  user_id: number;
  title: string;
  content: string;
  notification_type: string;
  is_read: boolean;
  read_at?: string;
  created_at: string;
}

export interface CaseDocument {
  id: number;
  case_id: number;
  document_name: string;
  document_type: string;
  document_category?: string;
  file_path: string;
  file_size?: number;
  file_extension?: string;
  version: number;
  description?: string;
  ai_parsed: boolean;
  ai_parse_status: 'pending' | 'processing' | 'completed' | 'failed';
  ai_parse_result?: string;
  ai_error_message?: string;
  uploaded_by?: number;
  created_at: string;
  updated_at: string;
}

export interface ApiResponse<T> {
  data?: T;
  message?: string;
  error?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
}

export interface Handler {
  id: number;
  name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
