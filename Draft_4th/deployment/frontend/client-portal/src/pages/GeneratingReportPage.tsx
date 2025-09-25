import React from 'react';

const GeneratingReportPage: React.FC<{ companyName?: string }> = ({ companyName }) => {
  return (
    <main className="bg-gradient-to-br from-orange-300 via-pink-400 to-blue-400/30">
      <section className="relative flex min-h-screen flex-col items-center justify-center gap-10 overflow-hidden px-12 py-16 text-white">
        <div className="absolute inset-0 bg-gradient-to-br from-orange-300 via-pink-400 to-blue-400 blur-3xl opacity-80" />
        <div className="relative z-10 flex flex-col items-center gap-10 text-center">
          <header className="space-y-2">
            <h1 className="text-6xl font-extrabold leading-[0.9]">AI</h1>
            <h1 className="text-6xl font-extrabold leading-[0.9]">Matching</h1>
          </header>

          <div className="relative flex h-48 w-48 items-center justify-center">
            <div className="absolute inset-0 rounded-full border-4 border-white/40" />
            <div className="absolute inset-0 rounded-full border-t-4 border-white/90 animate-spin" />
            <div className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-full bg-white animate-pulse" />
              <span className="h-3 w-3 rounded-full bg-white animate-pulse [animation-delay:150ms]" />
              <span className="h-3 w-3 rounded-full bg-white animate-pulse [animation-delay:300ms]" />
            </div>
          </div>

          <p className="text-xl font-medium">{companyName ? `${companyName}` : '고객사'}에 최적의 통역사를 분석하고 추천합니다.</p>
          <p className="text-lg text-white/80">잠시만 기다려 주세요.</p>
        </div>
      </section>
    </main>
  );
};

export default GeneratingReportPage;
