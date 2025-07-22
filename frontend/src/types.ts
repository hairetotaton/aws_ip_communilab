export enum MessageRole {
  USER = 'user',
  ASSISTANT = 'assistant'
}

export enum ConversationState {
  INITIAL = 'initial',
  ID_UPLOAD = 'id_upload',
  FACE_AUTH = 'face_auth',
  PERSONAL_INFO = 'personal_info',
  BANK_DOCS = 'bank_docs',
  INSURANCE_DOCS = 'insurance_docs',
  COMPLETED = 'completed'
}

export interface Message {
  role: MessageRole;
  content: string;
  timestamp: Date;
  options?: string[];
  requiresFileUpload?: boolean;
  fileUploadType?: string;
  uploadedFile?: File;
  userUpload?: {
    message: string;
    imageUrl: string;
    imageAlt: string;
  };
  conversationState?: ConversationState;
}

export interface CardRecommendation {
  name: string;
  annual_fee: string;
  benefits: string[];
  min_income: number;
  recommended_for: string[];
}

export interface ChatRequest {
  message: string;
  session_id: string;
  current_state: ConversationState;
}

export interface ChatResponse {
  message: string;
  next_state: ConversationState;
  options?: string[];
  requires_file_upload?: boolean;
  file_upload_type?: string;
}