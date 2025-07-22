import React, { useState, useEffect, useRef, useCallback } from 'react';
import { ConversationState, Message, MessageRole } from './types';
import { WelcomeScreen } from './components/WelcomeScreen';
import { MessageInput } from './components/MessageInput';
import { ChatInterface } from './components/chat/ChatInterface';
import { LeftPanel } from './components/LeftPanel';
import { ChatHeader } from './components/ChatHeader';
import { WebcamCapture } from './components/WebcamCapture';
import { useChat } from './hooks/useChat';
import { useFileUpload } from './hooks/useFileUpload';
import { useApplicationData } from './hooks/useApplicationData';
import { colors, borderRadius } from './styles/constants';
import { ChatService } from './services/chatService';

function App() {
  const [sessionId] = useState<string>(() => {
    // Check for existing session in localStorage
    const savedSessionId = localStorage.getItem('tapTapO_sessionId');
    const savedTimestamp = localStorage.getItem('tapTapO_timestamp');
    
    // Reuse session if it's less than 24 hours old
    if (savedSessionId && savedTimestamp) {
      const elapsed = Date.now() - parseInt(savedTimestamp);
      const twentyFourHours = 24 * 60 * 60 * 1000;
      
      if (elapsed < twentyFourHours) {
        console.log('Restoring existing session:', savedSessionId);
        return savedSessionId;
      }
    }
    
    // Create new session
    const newSessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    localStorage.setItem('tapTapO_sessionId', newSessionId);
    localStorage.setItem('tapTapO_timestamp', Date.now().toString());
    console.log('Created new session:', newSessionId);
    return newSessionId;
  });
  const [chatStarted, setChatStarted] = useState(false);
  const [showWebcam, setShowWebcam] = useState(false);
  const [isRestoringSession, setIsRestoringSession] = useState(true);
  const chatContainerRef = useRef<HTMLDivElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const chatService = useRef(new ChatService());

  const { applicationData, updateApplicationData } = useApplicationData();
  
  const { 
    messages, 
    currentState, 
    isLoading, 
    sendMessage, 
    fetchStateMessage,
    addMessage, 
    startChat,
    setCurrentState,
    setAllMessages 
  } = useChat({
    sessionId,
    onStateChange: (state) => {
      console.log('State changed:', state);
    },
    onApplicationDataUpdate: updateApplicationData
  });

  const handleUploadComplete = useCallback((response: any) => {
    setCurrentState(response.next_state);
    
    // Handle automatic progression to next state
    if (response.next_state && !response.requires_file_upload) {
      setTimeout(() => {
        fetchStateMessage(response.next_state);
      }, 1000);
    }
  }, [setCurrentState]); // Remove fetchStateMessage from dependencies

  const { 
    isUploading, 
    fileInputRef, 
    handleFileSelect, 
    uploadWebcamImage,
    triggerFileInput 
  } = useFileUpload({
    sessionId,
    onUploadComplete: handleUploadComplete,
    onMessage: addMessage,
    onApplicationDataUpdate: updateApplicationData
  });

  // Restore session on mount
  useEffect(() => {
    const checkSession = async () => {
      try {
        const sessionStatus = await chatService.current.getSessionStatus(sessionId);
        
        if (sessionStatus.session_exists && sessionStatus.chat_started) {
          setChatStarted(true);
          
          // Also restore the current state and application data
          if (sessionStatus.current_state) {
            // Backend returns lowercase state values that match our enum values
            setCurrentState(sessionStatus.current_state as ConversationState);
          }
          
          if (sessionStatus.application_data) {
            updateApplicationData(sessionStatus.application_data);
          }
          
          // Force re-initialization of chat to ensure messages are loaded
          if (messages.length === 0 && sessionStatus.message_history?.length > 0) {
            const restoredMessages: Message[] = sessionStatus.message_history.map((historyMsg: any) => ({
              role: historyMsg.role === 'user' ? MessageRole.USER : MessageRole.ASSISTANT,
              content: historyMsg.content,
              timestamp: new Date(historyMsg.timestamp),
              requiresFileUpload: historyMsg.requires_file_upload,
              fileUploadType: historyMsg.file_upload_type,
              conversationState: historyMsg.conversation_state as ConversationState,
              options: historyMsg.options
            }));
            
            setAllMessages(restoredMessages);
          }
        }
      } catch (error) {
        console.error('Failed to check session:', error);
      } finally {
        setIsRestoringSession(false);
      }
    };

    checkSession();
  }, [sessionId, messages.length, setCurrentState, updateApplicationData, setAllMessages]);

  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [messages, currentState, sessionId]);

  const handleStartChat = async (choice: string) => {
    setChatStarted(true);
    await startChat(choice);
  };

  const handleSendMessage = async (message: string) => {
    // Handle webcam option
    if (message === 'webcam' && currentState === ConversationState.FACE_AUTH) {
      setShowWebcam(true);
      return;
    }

    try {
      const response = await sendMessage(message);
      
      // If file upload is required, trigger file input
      if (response.requires_file_upload) {
        setTimeout(() => triggerFileInput(), 500);
      }
    } catch (error) {
      console.error('Failed to send message:', error);
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const latestMessage = messages[messages.length - 1];
    const fileType = latestMessage.fileUploadType || '';
    await handleFileSelect(event, fileType);
  };

  const handleWebcamCapture = async (imageBlob: Blob) => {
    setShowWebcam(false);
    await uploadWebcamImage(imageBlob);
  };

  // Show loading while restoring session
  if (isRestoringSession) {
    return (
      <div 
        className="flex justify-center items-center w-screen h-screen p-0 md:p-4"
        style={{ backgroundColor: '#f3f4f6' }}
      >
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto mb-4"></div>
          <p className="text-gray-600">세션을 복원하는 중... / 正在恢复会话...</p>
        </div>
      </div>
    );
  }

  return (
    <div 
      className="flex justify-center items-center w-screen h-screen p-0 md:p-4"
      style={{ backgroundColor: '#f3f4f6' }}
    >
      {!chatStarted ? (
        <div className="w-full h-full bg-gradient-to-b from-purple-50 to-purple-100 flex items-center justify-center px-4">
          <div className="w-full max-w-4xl">
            <WelcomeScreen onStart={handleStartChat} />
          </div>
        </div>
      ) : (
        <div 
          className="w-full h-full md:max-w-7xl md:h-[90vh] md:max-h-[850px] shadow-lg flex flex-col md:flex-row overflow-hidden bg-white"
          style={{ borderRadius: window.innerWidth >= 768 ? borderRadius.xl : 0 }}
        >
          {/* Left Panel */}
          <LeftPanel currentState={currentState} applicationData={applicationData} />
          
          {/* Right Panel - Chat Interface */}
          <div className="flex-1 flex flex-col h-full">
            {/* Chat Header */}
            <ChatHeader />
            
            {/* Chat Messages */}
            <div ref={chatContainerRef} className="flex-1 overflow-y-auto">
              <ChatInterface 
                messages={messages}
                isLoading={isLoading}
                isUploading={isUploading}
                onOptionClick={handleSendMessage}
              />
              <div ref={messagesEndRef} />
            </div>
            
            {/* Message Input */}
            <div className="flex-shrink-0">
              <MessageInput
                onSendMessage={handleSendMessage}
                disabled={isLoading || isUploading}
                chatStarted={chatStarted}
              />
            </div>
          </div>
        </div>
      )}
      
      {/* Hidden file input */}
      <input
        ref={fileInputRef}
        type="file"
        onChange={handleFileUpload}
        className="hidden"
        accept="image/*,.pdf"
      />
      
      {/* Reset Button for Completed State */}
      {currentState === ConversationState.COMPLETED && chatStarted && (
        <div className="fixed top-4 right-4 z-50">
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-white border font-semibold text-sm shadow-lg transition-colors"
            style={{ 
              color: colors.primary,
              borderColor: colors.primary,
              borderRadius: borderRadius.md
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.backgroundColor = colors.primary;
              e.currentTarget.style.color = 'white';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.backgroundColor = 'white';
              e.currentTarget.style.color = colors.primary;
            }}
          >
            새로운 상담 시작
          </button>
        </div>
      )}
      
      {/* Webcam Capture Modal */}
      {showWebcam && (
        <WebcamCapture 
          onCapture={handleWebcamCapture}
          onClose={() => setShowWebcam(false)}
        />
      )}
    </div>
  );
}

export default App;