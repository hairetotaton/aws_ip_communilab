
import React from 'react';

const InfoPanel: React.FC = () => {
  return (
    <div className="relative flex flex-col justify-center items-center text-left p-12 md:p-24 text-white bg-gradient-to-br from-yellow-300 via-pink-400 to-blue-500 min-h-screen">
      <div className="space-y-40">
        <div>
          <h1 className="text-7xl md:text-8xl lg:text-9xl font-extrabold">Communi</h1>
          <h1 className="text-7xl md:text-8xl lg:text-9xl font-extrabold">Lab</h1>
        </div>
        <div className="relative h-8">
          <span className="absolute inset-x-0 top-1/2 h-[1px] -translate-y-1/2 bg-white/0" aria-hidden="true" />
        </div>
        <ul className="mt-25 space-y-6 pl-6">
          <li className="text-2xl md:text-3xl lg:text-4xl font-medium">
            • Discover Your Needs
          </li>
          <li className="text-2xl md:text-3xl lg:text-4xl font-medium">
            • Smart AI Expert Matching
          </li>
          <li className="text-2xl md:text-3xl lg:text-4xl font-medium">
            • Get the Perfect Fit
          </li>
        </ul>
      </div>
    </div>
  );
};

export default InfoPanel;
