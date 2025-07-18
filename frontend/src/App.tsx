import React, { useState, useEffect, useRef } from 'react';
import { ChatService } from './services/chatService';
import { Message, ConversationState, MessageRole } from './types';
// import { Header } from './components/Header';
import { WelcomeScreen } from './components/WelcomeScreen';
import { MessageInput } from './components/MessageInput';
import { ChatInterface } from './components/ChatInterface';
import { LeftPanel } from './components/LeftPanel';
import { ChatHeader } from './components/ChatHeader';
import { WebcamCapture } from './components/WebcamCapture';
import axios from 'axios';
// import { TestFileUpload } from './components/TestFileUpload';

function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [currentState, setCurrentState] = useState<ConversationState>(ConversationState.INITIAL);
  const [sessionId] = useState<string>(() => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`);
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [chatStarted, setChatStarted] = useState(false);
  const [showWebcam, setShowWebcam] = useState(false);
  const [applicationData, setApplicationData] = useState({
    cardName: 'TapTapO Card',
    userName: '',
    userType: '',
    birthDate: '',
    email: '',
    applicationId: ''
  });
  const chatService = useRef(new ChatService());
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const chatContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [messages, currentState, sessionId]);

  const handleStartChat = async (choice: string) => {
    setChatStarted(true);
    const userMessage: Message = {
      role: MessageRole.USER,
      content: choice,
      timestamp: new Date()
    };
    setMessages([userMessage]);
    setIsLoading(true);

    try {
      const response = await chatService.current.sendMessage(choice, sessionId, currentState);
      console.log('Response from backend:', response);
      
      const assistantMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: response.message,
        timestamp: new Date(),
        options: response.options,
        requiresFileUpload: response.requires_file_upload,
        fileUploadType: response.file_upload_type
      };
      console.log('Assistant message:', assistantMessage);

      setMessages(prev => [...prev, assistantMessage]);
      setCurrentState(response.next_state);
      console.log('New state:', response.next_state);
      
      // Update application data based on user choice
      if (currentState === ConversationState.INITIAL && (choice === '내국인' || choice === 'Chinese')) {
        setApplicationData(prev => ({ ...prev, userType: choice }));
      }
    } catch (error: any) {
      console.error('Failed to send message:', error);
      console.error('Error details:', error.response?.data || error.message);
      const errorDetail = error.response?.data?.detail || error.message || '알 수 없는 오류';
      const errorMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: `죄송합니다. 오류가 발생했습니다: ${errorDetail}. 다시 시도해주세요.`,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = async (message: string) => {
    // Handle webcam option
    if (message === 'webcam' && currentState === ConversationState.FACE_AUTH) {
      setShowWebcam(true);
      return;
    }

    const userMessage: Message = {
      role: MessageRole.USER,
      content: message,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);

    try {
      const response = await chatService.current.sendMessage(message, sessionId, currentState);
      
      const assistantMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: response.message,
        timestamp: new Date(),
        options: response.options,
        requiresFileUpload: response.requires_file_upload,
        fileUploadType: response.file_upload_type
      };

      setMessages(prev => [...prev, assistantMessage]);
      setCurrentState(response.next_state);
      
      // If file upload is required, trigger file input
      if (response.requires_file_upload) {
        setTimeout(() => fileInputRef.current?.click(), 500);
      }
    } catch (error: any) {
      console.error('Failed to send message:', error);
      console.error('Error details:', error.response?.data || error.message);
      const errorDetail = error.response?.data?.detail || error.message || '알 수 없는 오류';
      const errorMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: `죄송합니다. 오류가 발생했습니다: ${errorDetail}. 다시 시도해주세요.`,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    const latestMessage = messages[messages.length - 1];
    const fileType = latestMessage.fileUploadType || '';

    const formData = new FormData();
    formData.append('file', file);
    formData.append('file_type', fileType);

    try {
      const response = await axios.post(`http://localhost:8000/upload/${sessionId}`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      // Add upload confirmation message with image preview
      const reader = new FileReader();
      reader.onloadend = () => {
        const uploadMessage: Message = {
          role: MessageRole.USER,
          content: '',
          timestamp: new Date(),
          uploadedFile: file,
          userUpload: {
            message: fileType === 'id_card' ? '신분증을 업로드했습니다.' : `${fileType} 파일을 업로드했습니다.`,
            imageUrl: reader.result as string,
            imageAlt: file.name
          }
        };
        setMessages(prev => [...prev, uploadMessage]);
      };
      reader.readAsDataURL(file);

      // Add assistant response
      const assistantMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: response.data.message,
        timestamp: new Date(),
        requiresFileUpload: response.data.requires_file_upload,
        fileUploadType: response.data.file_upload_type
      };
      setMessages(prev => [...prev, assistantMessage]);
      setCurrentState(response.data.next_state);
      
      // Update application data if name was extracted
      if (response.data.message.includes('님의 신분증이 확인되었습니다')) {
        const nameMatch = response.data.message.match(/(.+)님의 신분증이 확인되었습니다/);
        if (nameMatch && nameMatch[1]) {
          setApplicationData(prev => ({ ...prev, userName: nameMatch[1] }));
        }
        
        // Extract birth date if present (now in full year format)
        const birthMatch = response.data.message.match(/생년월일: (\d{4})년 (\d{2})월 (\d{2})일/);
        if (birthMatch) {
          const fullYear = birthMatch[1];
          const birthDate = `${fullYear}${birthMatch[2]}${birthMatch[3]}`; // Store as YYYYMMDD
          setApplicationData(prev => ({ ...prev, birthDate: birthDate }));
        }
      }

      // Handle automatic progression to next state (especially for face auth after ID upload)
      if (response.data.next_state && !response.data.requires_file_upload) {
        setTimeout(() => {
          handleSendMessage('');
        }, 1000);
      }
    } catch (error) {
      console.error('Failed to upload file:', error);
      const errorMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: '파일 업로드 중 오류가 발생했습니다. 다시 시도해주세요.',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsUploading(false);
      // Reset file input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleWebcamCapture = async (imageBlob: Blob) => {
    setShowWebcam(false);
    setIsUploading(true);

    const formData = new FormData();
    formData.append('file', imageBlob, 'selfie.jpg');
    formData.append('file_type', 'selfie');

    try {
      const response = await axios.post(`http://localhost:8000/upload/${sessionId}`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      // Add upload confirmation message with image preview
      const reader = new FileReader();
      reader.onloadend = () => {
        const uploadMessage: Message = {
          role: MessageRole.USER,
          content: '',
          timestamp: new Date(),
          userUpload: {
            message: '웹캠으로 촬영한 사진입니다.',
            imageUrl: reader.result as string,
            imageAlt: 'selfie.jpg'
          }
        };
        setMessages(prev => [...prev, uploadMessage]);
      };
      reader.readAsDataURL(imageBlob);

      // Add assistant response
      const assistantMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: response.data.message,
        timestamp: new Date(),
        requiresFileUpload: response.data.requires_file_upload,
        fileUploadType: response.data.file_upload_type
      };
      setMessages(prev => [...prev, assistantMessage]);
      setCurrentState(response.data.next_state);

      // Handle automatic progression to next state
      if (response.data.next_state && !response.data.requires_file_upload) {
        setTimeout(() => {
          handleSendMessage('');
        }, 1000);
      }
    } catch (error) {
      console.error('Failed to upload webcam image:', error);
      const errorMessage: Message = {
        role: MessageRole.ASSISTANT,
        content: '사진 업로드 중 오류가 발생했습니다. 다시 시도해주세요.',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="flex justify-center items-center w-screen h-screen bg-gray-100 dark:bg-gray-900 p-0 md:p-4">
      {!chatStarted ? (
        <div className="w-full h-full bg-gradient-to-b from-purple-50 to-purple-100 flex items-center justify-center px-4">
          <div className="w-full max-w-4xl">
            <WelcomeScreen onStart={handleStartChat} />
          </div>
        </div>
      ) : (
        <div className="w-full h-full md:max-w-7xl md:h-[90vh] md:max-h-[850px] md:rounded-[20px] shadow-lg flex flex-col md:flex-row overflow-hidden bg-white dark:bg-gray-800">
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
            className="px-4 py-2 bg-white text-[#5D5FEF] border border-[#5D5FEF] rounded-lg hover:bg-[#5D5FEF] hover:text-white transition-colors font-semibold text-sm shadow-lg"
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