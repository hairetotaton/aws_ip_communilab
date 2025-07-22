import axios from 'axios';
import { ChatRequest, ChatResponse, ConversationState } from '../types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export class ChatService {
  private axiosInstance = axios.create({
    baseURL: API_BASE_URL,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  async sendMessage(
    message: string,
    sessionId: string,
    currentState: ConversationState
  ): Promise<ChatResponse> {
    try {
      const request: ChatRequest = {
        message,
        session_id: sessionId,
        current_state: currentState,
      };

      const response = await this.axiosInstance.post<ChatResponse>('/chat', request);
      return response.data;
    } catch (error) {
      console.error('Error sending message:', error);
      throw error;
    }
  }

  async checkHealth(): Promise<boolean> {
    try {
      const response = await this.axiosInstance.get('/health');
      return response.data.status === 'healthy';
    } catch (error) {
      console.error('Health check failed:', error);
      return false;
    }
  }

  async getSessionStatus(sessionId: string): Promise<{
    session_exists: boolean;
    chat_started: boolean;
    current_state: string;
    user_type: string | null;
    language: string | null;
    application_data: any;
    guidance_message: string | null;
    requires_file_upload: boolean;
    file_upload_type: string | null;
    message_history: Array<{
      role: string;
      content: string;
      timestamp: string;
      conversation_state: string;
      requires_file_upload?: boolean;
      file_upload_type?: string;
      options?: string[];
    }>;
  }> {
    try {
      const response = await this.axiosInstance.get(`/session/${sessionId}/status`);
      return response.data;
    } catch (error: any) {
      if (error.response?.status === 404) {
        return {
          session_exists: false,
          chat_started: false,
          current_state: 'INITIAL',
          user_type: null,
          language: null,
          application_data: {},
          guidance_message: null,
          requires_file_upload: false,
          file_upload_type: null,
          message_history: []
        };
      }
      console.error('Error getting session status:', error);
      throw error;
    }
  }
}