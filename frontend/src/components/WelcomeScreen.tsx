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

  return (
    <div className="w-full space-y-8">
      {/* Welcome Message */}
      <h2 className="text-2xl md:text-3xl lg:text-4xl font-medium text-center text-purple-600">
        안녕하세요! 저는 카드신청 AI 입니다.
      </h2>

      {/* Input Section */}
      <div className="space-y-4">
        {/* Search Input */}
        <div className="relative bg-white rounded-full shadow-sm">
          <form onSubmit={handleSubmit}>
            <input
              type="text"
              placeholder="고객님의 카드 신청을 도와드리겠습니다. 어떤 언어로 진행하시겠어요? "
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              className="w-full px-5 py-6 pr-16 text-sm md:text-base rounded-full border-gray-200 focus:border-purple-400 focus:ring-purple-400 focus:outline-none"
            />
            <div className="absolute right-2 top-1/2 -translate-y-1/2">
              <button 
                type="submit"
                className="p-2 bg-purple-600 hover:bg-purple-700 rounded-full transition-colors"
                disabled={!inputText.trim()}
              >
                <SendIcon />
              </button>
            </div>
          </form>
        </div>

        {/* Language Buttons */}
        <div className="flex gap-3 justify-center">
          <button
            onClick={() => handleKeywordClick('한국인')}
            className="px-8 py-5 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white rounded-full text-sm md:text-base font-medium transition-all"
          >
            대한민국
          </button>
          <button
            onClick={() => handleKeywordClick('English')}
            className="px-8 py-5 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white rounded-full text-sm md:text-base font-medium transition-all"
          >
            English
          </button>
          <button
            onClick={() => handleKeywordClick('中文')}
            className="px-8 py-5 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white rounded-full text-sm md:text-base font-medium transition-all"
          >
            Chinese
          </button>
        </div>
      </div>
    </div>
  );
};