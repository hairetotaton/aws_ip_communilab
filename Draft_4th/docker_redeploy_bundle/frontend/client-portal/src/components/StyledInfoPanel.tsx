import React from 'react';

const StyledInfoPanel: React.FC = () => {
  return (
    <div 
      className="relative flex flex-col justify-center items-start p-12 md:p-24 min-h-[574px] md:min-h-screen"
      style={{
        background: `radial-gradient(87.4% 87.4% at 14.43% -27.4%, #F9E1FD 0%, rgba(236, 27, 140, 0) 100%)`,
        backgroundColor: '#E1E2FF'
      }}
    >
      <div className="space-y-12 max-w-[428px]">
        <div>
          <h1 
            className="text-white leading-[100%]"
            style={{
              fontFamily: 'Alexandria, sans-serif',
              fontWeight: 900,
              fontSize: '58px',
              lineHeight: '58px'
            }}
          >
            Communi
          </h1>
          <h1 
            className="text-white leading-[100%]"
            style={{
              fontFamily: 'Alexandria, sans-serif',
              fontWeight: 900,
              fontSize: '58px',
              lineHeight: '58px'
            }}
          >
            Lab
          </h1>
        </div>
        <ul className="space-y-4">
          <li 
            className="text-white flex items-center"
            style={{
              fontFamily: 'Alexandria, sans-serif',
              fontWeight: 400,
              fontSize: '26px',
              lineHeight: '100%'
            }}
          >
            - Project Analysis
          </li>
          <li 
            className="text-white flex items-center"
            style={{
              fontFamily: 'Alexandria, sans-serif',
              fontWeight: 400,
              fontSize: '26px',
              lineHeight: '100%'
            }}
          >
            - AI Matching
          </li>
          <li 
            className="text-white flex items-center"
            style={{
              fontFamily: 'Alexandria, sans-serif',
              fontWeight: 400,
              fontSize: '26px',
              lineHeight: '100%'
            }}
          >
            - Recommendation
          </li>
        </ul>
      </div>
    </div>
  );
};

export default StyledInfoPanel;