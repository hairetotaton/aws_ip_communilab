import React from 'react';

interface GeneratingReportPageProps {
  companyName?: string;
  reportUrl?: string | null;
  isGenerating?: boolean;
  onRestart?: () => void;
  onBackToProject?: () => void;
}

const GeneratingReportPage: React.FC<GeneratingReportPageProps> = ({
  companyName,
  reportUrl,
  isGenerating = true,
  onRestart,
  onBackToProject
}) => {
  return (
    <main className="min-h-screen bg-white font-sans">
      <section className="grid min-h-screen grid-cols-1 overflow-hidden lg:grid-cols-[35%_65%]">
        <div className="relative flex items-center justify-center px-12 py-16 text-white lg:min-h-screen">
          <div className="absolute inset-0 bg-gradient-to-br from-orange-300 via-pink-400 to-blue-400 blur-md opacity-80" />
          <div className="relative z-10 flex flex-col items-center justify-center gap-10 text-center">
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
        </div>

        <div className="flex flex-col justify-start bg-white text-black">
          <div className="rounded-2xl border border-transparent bg-white shadow-none !px-[35px] !py-[35px] lg:!ml-[35px] lg:!mr-[35px] lg:!mt-[35px]">
            <h2 className="text-4xl font-bold text-gray-800">추천 보고서</h2>
            <p className="mt-4 text-lg text-gray-600">{companyName ? `${companyName}` : '고객사'}에 최적의 통역사를 추천합니다.</p>
          </div>

          <div className="mt-6 flex-1 overflow-hidden rounded-2xl border border-transparent bg-white shadow-sm lg:!ml-[35px] lg:!mr-[35px]">
            {reportUrl ? (
              <iframe
                title="추천 보고서"
                src={reportUrl}
                className="h-full w-full"
                sandbox="allow-same-origin allow-scripts allow-popups"
              />
            ) : (
              <div className="flex h-full flex-col items-center justify-center gap-3 text-sm text-slate-500">
                <span>{isGenerating ? '추천 보고서를 생성하고 있습니다.' : '추천 보고서를 불러오는 중입니다.'}</span>
                <span>잠시만 기다려 주세요.</span>
              </div>
            )}
          </div>
        </div>
      </section>
    </main>
  );
};

export default GeneratingReportPage;
