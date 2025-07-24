import React, { useState } from 'react';
import SendIcon from './icons/SendIcon';

interface WelcomeScreenProps {
  onStart: (choice: string) => void;
}

export const WelcomeScreen: React.FC<WelcomeScreenProps> = ({ onStart }) => {
  const [inputText, setInputText] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (inputText.trim()) {
      onStart(inputText);
    }
  };

  const handleKeywordClick = (keyword: string) => {
    onStart(keyword);
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
      if (e.key === 'Enter') {
          onStart(inputText);
      }
  };    
    
  return (
    <>
            <div className="page_top_rectangle">
                <div className="logo_title">카드신청 AI</div>
            </div>
            
            <div className="wecome_page_background">
                <div className="welcome_page_foreground">
                    <div className="welcome_message">안녕하세요! 저는 카드신청 AI 입니다.</div>
                    <div className="help_div_box">
                        <input type="text" onKeyDown={handleKeyPress} placeholder="고객님의 카드 신청을 도와드리겠습니다. 어떤 언어로 진행하시겠어요?" onChange={(e)=>setInputText(e.target.value)}></input>
                        <div className="send_div_box" onClick={handleSubmit}><SendIcon className="filled-content-send"  /></div>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'row', justifyContent: 'center', marginTop: '10px' }}>
                        <div className="nation_div_box" onClick={() => handleKeywordClick('한국인')}>한국어</div>
                        <div className="nation_div_box" onClick={() => handleKeywordClick('English')}>English</div>
                        <div className="nation_div_box" onClick={() => handleKeywordClick('中文')}>中文</div>
                    </div>
                </div>
            </div>
      
    </>


);
};