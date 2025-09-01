
import React from 'react';

const InfoPanel: React.FC = () => {
  return (
    <div className="relative flex flex-col justify-center items-start p-12 md:p-24 text-white bg-gradient-to-br from-yellow-300 via-pink-400 to-blue-500 min-h-[400px] md:min-h-screen">
      <div className="space-y-16 max-w-xl">
        <div>
          <h1 className="text-8xl font-black tracking-tight leading-none">Communi</h1>
          <h1 className="text-8xl font-black tracking-tight leading-none">Lab</h1>
        </div>
        <div className="space-y-6">
          <div className="flex items-center gap-4">
            <span className="text-4xl font-bold">Project Analysis</span>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-4xl font-bold">AI Matching</span>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-4xl font-bold">Recommendation</span>
          </div>
        </div>
        <div className="mt-12">
          <p className="text-lg font-medium opacity-90">
            전문가 매칭 AI가 당신의 프로젝트에<br />
            완벽한 통역사를 찾아드립니다.
          </p>
        </div>
      </div>
    </div>
  );
};

export default InfoPanel;
