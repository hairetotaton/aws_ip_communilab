/**
 * Utility functions for debugging message history issues
 */

import { Message } from '../types';

export const debugMessageHistory = (messages: Message[], source: string) => {
  console.group(`🔍 Message History Debug - ${source}`);
  console.log(`Total messages: ${messages.length}`);
  
  if (messages.length > 0) {
    console.log('First message:', {
      role: messages[0].role,
      content: messages[0].content.substring(0, 50) + '...',
      timestamp: messages[0].timestamp
    });
    
    console.log('Last message:', {
      role: messages[messages.length - 1].role,
      content: messages[messages.length - 1].content.substring(0, 50) + '...',
      timestamp: messages[messages.length - 1].timestamp
    });
    
    // Check for duplicates
    const duplicates = messages.filter((msg, index) => 
      messages.findIndex(m => 
        m.timestamp.getTime() === msg.timestamp.getTime() && 
        m.content === msg.content &&
        m.role === msg.role
      ) !== index
    );
    
    if (duplicates.length > 0) {
      console.warn(`⚠️ Found ${duplicates.length} duplicate messages:`, duplicates);
    } else {
      console.log('✅ No duplicate messages found');
    }
    
    // Message timeline
    console.log('Message timeline:');
    messages.forEach((msg, index) => {
      console.log(`  ${index + 1}. [${msg.role}] ${msg.timestamp.toISOString()} - ${msg.content.substring(0, 30)}...`);
    });
  }
  
  console.groupEnd();
};

export const compareMessageHistories = (
  localMessages: Message[], 
  serverMessages: any[], 
  label: string = 'Comparison'
) => {
  console.group(`🔄 ${label}`);
  console.log(`Local messages: ${localMessages.length}`);
  console.log(`Server messages: ${serverMessages.length}`);
  
  if (localMessages.length !== serverMessages.length) {
    console.warn('⚠️ Message count mismatch!');
  }
  
  // Find messages that exist in server but not in local
  const missingInLocal = serverMessages.filter(serverMsg => 
    !localMessages.some(localMsg => 
      localMsg.content === serverMsg.content &&
      localMsg.role === (serverMsg.role === 'user' ? 'user' : 'assistant')
    )
  );
  
  if (missingInLocal.length > 0) {
    console.warn(`❌ Missing ${missingInLocal.length} messages in local:`, missingInLocal);
  } else {
    console.log('✅ All server messages exist locally');
  }
  
  console.groupEnd();
};

// Window global for easy debugging
declare global {
  interface Window {
    debugMessages: (messages: Message[]) => void;
  }
}

if (typeof window !== 'undefined') {
  window.debugMessages = (messages: Message[]) => debugMessageHistory(messages, 'Manual Debug');
}