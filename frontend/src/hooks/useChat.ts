import { useState, useRef, useCallback, useEffect } from 'react';
import { ChatService } from '../services/chatService';
import { Message, ConversationState, MessageRole } from '../types';
import { createErrorMessage } from '../utils/messageFactory';

interface UseChatProps {
  sessionId: string;
  onStateChange: (state: ConversationState) => void;
  onApplicationDataUpdate: (data: any) => void;
}

export const useChat = ({ sessionId, onStateChange, onApplicationDataUpdate }: UseChatProps) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [currentState, setCurrentState] = useState<ConversationState>(ConversationState.INITIAL);
  const [isLoading, setIsLoading] = useState(false);
  const [isInitialized, setIsInitialized] = useState(false);
  const chatService = useRef(new ChatService());

  const handleStateChange = useCallback((newState: ConversationState) => {
    setCurrentState(newState);
    onStateChange(newState);
  }, [onStateChange]);

  const sendMessage = useCallback(async (content: string) => {
    // Only add user message if content is not empty
    if (content.trim()) {
      const userMessage: Message = {
        role: MessageRole.USER,
        content,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, userMessage]);
    }
    
    setIsLoading(true);

    try {
      const response = await chatService.current.sendMessage(content, sessionId, currentState);
      
      const assistantMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: response.message,
        timestamp: new Date(),
        options: response.options,
        requiresFileUpload: response.requires_file_upload,
        fileUploadType: response.file_upload_type,
        conversationState: response.next_state
      };

      setMessages(prev => [...prev, assistantMessage]);
      
      // Check if state is changing
      const isStateChanging = response.next_state !== currentState;
      
      handleStateChange(response.next_state);

      // Update application data based on user choice
      if (currentState === ConversationState.INITIAL && (content === '내국인' || content === 'Chinese')) {
        onApplicationDataUpdate({ userType: content });
      }

      // If state changed and no file upload required, automatically fetch next state message
      // Removed to prevent duplicate messages - this logic should be handled at the component level

      return response;
    } catch (error: any) {
      console.error('Failed to send message:', error);
      const errorMessage = createErrorMessage(error);
      setMessages(prev => [...prev, errorMessage]);
      throw error;
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, currentState, handleStateChange, onApplicationDataUpdate]);

  const addMessage = useCallback((message: Message) => {
    console.log('Adding message to chat:', message.content.substring(0, 50) + '...');
    setMessages(prev => {
      console.log('Previous messages count:', prev.length);
      
      // Check for duplicate messages by comparing timestamp and content
      const isDuplicate = prev.some(m => 
        m.timestamp.getTime() === message.timestamp.getTime() && 
        m.content === message.content &&
        m.role === message.role
      );
      
      if (isDuplicate) {
        console.log('Duplicate message prevented:', message.content.substring(0, 50) + '...');
        return prev;
      }
      
      return [...prev, message];
    });
  }, []);

  // Function to fetch state message without adding user message
  const fetchStateMessage = useCallback(async (state?: ConversationState) => {
    const targetState = state || currentState;
    setIsLoading(true);

    try {
      const response = await chatService.current.sendMessage('', sessionId, targetState);
      
      const assistantMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: response.message,
        timestamp: new Date(),
        options: response.options,
        requiresFileUpload: response.requires_file_upload,
        fileUploadType: response.file_upload_type,
        conversationState: response.next_state
      };

      setMessages(prev => [...prev, assistantMessage]);
      
      if (response.next_state !== targetState) {
        handleStateChange(response.next_state);
      }

      return response;
    } catch (error: any) {
      console.error('Failed to fetch state message:', error);
      const errorMessage = createErrorMessage(error);
      setMessages(prev => [...prev, errorMessage]);
      throw error;
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, currentState, handleStateChange]);

  const startChat = useCallback(async (choice: string) => {
    return sendMessage(choice);
  }, [sendMessage]);

  // New function to set all messages at once (for restoration)
  const setAllMessages = useCallback((newMessages: Message[]) => {
    console.log('Setting all messages at once:', newMessages.length);
    console.log('First message:', newMessages[0]?.content?.substring(0, 50) + '...');
    console.log('Last message:', newMessages[newMessages.length - 1]?.content?.substring(0, 50) + '...');
    setMessages(newMessages);
  }, []);

  // New function to clear messages
  const clearMessages = useCallback(() => {
    console.log('Clearing all messages');
    setMessages([]);
  }, []);

  // Initialize session and restore messages
  const initializeSession = useCallback(async () => {
    if (isInitialized) return;
    
    try {
      console.log('Initializing session in useChat:', sessionId);
      const sessionStatus = await chatService.current.getSessionStatus(sessionId);
      
      if (sessionStatus.session_exists && sessionStatus.chat_started && sessionStatus.message_history?.length > 0) {
        console.log('Found message history in useChat:', sessionStatus.message_history.length);
        
        // Convert and set messages directly
        const restoredMessages: Message[] = sessionStatus.message_history.map((historyMsg: any) => ({
          role: historyMsg.role === 'user' ? MessageRole.USER : MessageRole.ASSISTANT,
          content: historyMsg.content,
          timestamp: new Date(historyMsg.timestamp),
          requiresFileUpload: historyMsg.requires_file_upload,
          fileUploadType: historyMsg.file_upload_type,
          conversationState: historyMsg.conversation_state as ConversationState,
          options: historyMsg.options
        }));
        
        console.log('Setting restored messages in useChat');
        setMessages(restoredMessages);
        
        // Set current state
        if (sessionStatus.current_state) {
          // Backend returns lowercase state values that match our enum values
          const restoredState = sessionStatus.current_state as ConversationState;
          console.log('Restoring conversation state:', sessionStatus.current_state, '->', restoredState);
          setCurrentState(restoredState);
        }
        
        // Update application data
        if (sessionStatus.application_data) {
          onApplicationDataUpdate(sessionStatus.application_data);
        }
      }
      
      setIsInitialized(true);
    } catch (error) {
      console.error('Failed to initialize session in useChat:', error);
      setIsInitialized(true);
    }
  }, [sessionId, isInitialized, onApplicationDataUpdate]);

  // Run initialization on mount
  useEffect(() => {
    // Only initialize if not already initialized
    if (!isInitialized) {
      initializeSession();
    }
  }, [isInitialized, initializeSession]);

  return {
    messages,
    currentState,
    isLoading,
    sendMessage,
    fetchStateMessage,
    addMessage,
    startChat,
    setCurrentState: handleStateChange,
    setAllMessages,
    clearMessages,
    initializeSession
  };
};