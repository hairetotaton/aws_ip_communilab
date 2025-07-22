import React from 'react';
import BellIcon from './icons/BellIcon';
import PersonIcon from './icons/PersonIcon';

export const Header: React.FC = () => {
  return (
    <div className="flex items-center justify-between max-w-7xl mx-auto">
      <h1 className="text-white text-xl md:text-2xl font-semibold">
        카드신청 AI
      </h1>
      <div className="flex items-center gap-3 md:gap-4">
        <button className="p-2 hover:bg-white/10 rounded-full transition-colors">
          <BellIcon />
        </button>
        <button className="p-2 hover:bg-white/10 rounded-full transition-colors">
          <PersonIcon />
        </button>
      </div>
    </div>
  );
};