import React, { useState } from 'react';
import apiClient from '../config/axios-config';

interface GeneratingReportPageProps {
  companyName?: string;
  reportUrl?: string | null;
  isGenerating?: boolean;
  jobId?: string;
  onRestart?: () => void;
  onBackToProject?: () => void;
}

const GeneratingReportPage: React.FC<GeneratingReportPageProps> = ({
  companyName,
  reportUrl,
  isGenerating = true,
  jobId,
  onRestart,
  onBackToProject
}) => {
  const [isDownloadingDocx, setIsDownloadingDocx] = useState(false);
  const [isDownloadingPdf, setIsDownloadingPdf] = useState(false);

  const handleDownloadDocx = async () => {
    if (!jobId || !reportUrl) {
      return;
    }

    try {
      setIsDownloadingDocx(true);
      const response = await apiClient.get(`/recommendations/${jobId}/docx`, {
        responseType: 'blob'
      });

      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
      });
      const downloadUrl = URL.createObjectURL(blob);

      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = `communilab-report-${jobId}.docx`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(downloadUrl);
    } catch (error) {
      console.error('DOCX 다운로드 실패:', error);
      alert('DOCX 보고서를 다운로드할 수 없습니다. 잠시 후 다시 시도해 주세요.');
    } finally {
      setIsDownloadingDocx(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!jobId) {
      return;
    }

    try {
      setIsDownloadingPdf(true);
      const response = await apiClient.get(`/recommendations/${jobId}/pdf`, {
        responseType: 'blob'
      });

      const blob = new Blob([response.data], { type: 'application/pdf' });
      const downloadUrl = URL.createObjectURL(blob);

      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = `communilab-report-${jobId}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(downloadUrl);
    } catch (error) {
      console.error('PDF 다운로드 실패:', error);
      alert('PDF 보고서를 다운로드할 수 없습니다. 잠시 후 다시 시도해 주세요.');
    } finally {
      setIsDownloadingPdf(false);
    }
  };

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

            {isGenerating ? (
              <div className="relative flex h-48 w-48 items-center justify-center">
                <div className="absolute inset-0 rounded-full border-4 border-white/40" />
                <div className="absolute inset-0 rounded-full border-t-4 border-white/90 animate-spin" />
                <div className="flex items-center gap-2">
                  <span className="h-3 w-3 rounded-full bg-white animate-pulse" />
                  <span className="h-3 w-3 rounded-full bg-white animate-pulse [animation-delay:150ms]" />
                  <span className="h-3 w-3 rounded-full bg-white animate-pulse [animation-delay:300ms]" />
                </div>
              </div>
            ) : (
              <div className="relative flex h-48 w-48 items-center justify-center text-white">
                <div className="absolute inset-0 rounded-full border-4 border-white/40" />
                <div className="flex h-32 w-32 items-center justify-center rounded-full bg-white/20">
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="h-16 w-16"
                  >
                    <path d="M20 6L9 17l-5-5" />
                  </svg>
                </div>
              </div>
            )}

            <p className="text-xl font-medium">{companyName ? `${companyName}` : '고객사'}에 최적의 통역사를 분석하고 추천합니다.</p>
            <p className="text-lg text-white/80">
              {isGenerating ? '잠시만 기다려 주세요.' : '보고서가 준비되었습니다.'}
            </p>
          </div>
        </div>

        <div className="flex flex-col justify-start bg-white text-black">
          <div className="rounded-2xl border border-transparent bg-white shadow-none !px-[35px] !py-[35px] lg:!ml-[35px] lg:!mr-[35px] lg:!mt-[35px]">
            <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div>
                <h2 className="text-4xl font-bold text-gray-800">추천 보고서</h2>
                <p className="mt-2 text-lg text-gray-600">{companyName ? `${companyName}` : '고객사'}에 최적의 통역사를 추천합니다.</p>
              </div>
              {jobId && reportUrl && (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleDownloadDocx}
                    disabled={isDownloadingDocx}
                    className="flex items-center gap-2 rounded-full border border-blue-500 px-4 py-2 text-sm font-semibold text-blue-600 transition hover:bg-blue-50 disabled:cursor-not-allowed disabled:border-blue-200 disabled:text-blue-300"
                    aria-label="DOCX 보고서 다운로드"
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      viewBox="0 0 24 24"
                      fill="currentColor"
                      className="h-5 w-5"
                    >
                      <path d="M6 2a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9.5L14.5 2H6zm0 2h8v5h5v11H6V4zm6 8a1 1 0 0 0-1 1v3.586l-.793-.793a1 1 0 0 0-1.414 1.414l2.5 2.5a1 1 0 0 0 1.414 0l2.5-2.5a1 1 0 0 0-1.414-1.414L13 16.586V13a1 1 0 0 0-1-1z" />
                    </svg>
                    <span>{isDownloadingDocx ? '다운로드 중...' : 'DOCX 다운로드'}</span>
                  </button>
                  <button
                    type="button"
                    onClick={handleDownloadPdf}
                    disabled={isDownloadingPdf}
                    className="flex items-center gap-2 rounded-full border border-emerald-500 px-4 py-2 text-sm font-semibold text-emerald-600 transition hover:bg-emerald-50 disabled:cursor-not-allowed disabled:border-emerald-200 disabled:text-emerald-300"
                    aria-label="PDF 보고서 다운로드"
                  >
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      viewBox="0 0 24 24"
                      fill="currentColor"
                      className="h-5 w-5"
                    >
                      <path d="M6 2a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9.5L14.5 2H6zm0 2h8v5h5v11H6V4zm2 7h2.5a1.5 1.5 0 0 1 0 3H9v2H7v-5zm6 0h2a2 2 0 1 1 0 4h-1v1h-2v-5zm2 2a0.5 0.5 0 0 0 0-1h-1v1h1zM9 11v1h1.5a0.5 0.5 0 0 0 0-1H9z" />
                    </svg>
                    <span>{isDownloadingPdf ? '다운로드 중...' : 'PDF 다운로드'}</span>
                  </button>
                </div>
              )}
            </div>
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
