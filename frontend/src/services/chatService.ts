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
}