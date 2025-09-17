
import React from 'react';

const InfoPanel: React.FC = () => {
  return (
    <div className="relative flex flex-col justify-center items-start p-12 md:p-24 text-white bg-gradient-to-br from-yellow-300 via-pink-400 to-blue-500 min-h-[400px] md:min-h-screen">
      <div className="space-y-12">
        <div>
          <h1 className="text-7xl font-extrabold">Communi</h1>
          <h1 className="text-7xl font-extrabold">Lab</h1>
        </div>
        <ul className="space-y-4 list-disc list-inside">
          <li className="text-3xl font-medium">Project Analysis</li>
          <li className="text-3xl font-medium">AI Matching</li>
          <li className="text-3xl font-medium">Recommendation</li>
        </ul>
      </div>
    </div>
  );
};

export default InfoPanel;
