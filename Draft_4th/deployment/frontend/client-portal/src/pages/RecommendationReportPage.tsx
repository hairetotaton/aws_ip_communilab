import React from 'react';
import type { ClientData } from '../App';

interface RecommendationReportPageProps {
  client: ClientData;
  projectInput: any;
  reportUrl: string;
  onRestart: () => void;
  onBackToProject: () => void;
}

const RecommendationReportPage: React.FC<RecommendationReportPageProps> = ({
  client,
  projectInput,
  reportUrl,
  onRestart,
  onBackToProject
}) => {
  if (!reportUrl) {
    return (
      <main className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center p-6">
        <div className="max-w-3xl w-full bg-white shadow-lg rounded-3xl p-10 text-center">
          <h1 className="text-3xl font-bold text-slate-800 mb-4">보고서를 불러올 수 없습니다.</h1>
          <p className="text-slate-600 mb-8">생성된 보고서 링크가 만료되었거나 잘못된 요청입니다. 다시 시도해주세요.</p>
          <div className="flex flex-wrap justify-center gap-4">
            <button
              className="px-6 py-3 rounded-xl bg-blue-600 text-white font-semibold shadow hover:bg-blue-500"
              onClick={onBackToProject}
            >
              프로젝트 정보 다시 입력
            </button>
            <button
              className="px-6 py-3 rounded-xl bg-slate-200 text-slate-700 font-semibold shadow hover:bg-slate-300"
              onClick={onRestart}
            >
              처음으로 돌아가기
            </button>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center p-6">
      <div className="w-full max-w-6xl bg-white shadow-2xl rounded-[32px] border border-slate-200/70 overflow-hidden">
        <header className="px-10 pt-10 pb-6 border-b border-slate-200 bg-gradient-to-r from-indigo-500 via-blue-500 to-cyan-500 text-white">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <h1 className="text-3xl font-bold">맞춤형 통역사 추천 보고서</h1>
              <p className="text-sm text-white/90 mt-2">
                {client.companyName || '고객사'} · {client.name} 담당자 · {projectInput?.eventType || '행사 미정'}
              </p>
            </div>
            <div className="flex flex-wrap gap-2 text-xs font-medium">
              {projectInput?.industries?.length > 0 && (
                <span className="px-3 py-1.5 rounded-full bg-white/20 border border-white/25">
                  산업: {projectInput.industries.join(', ')}
                </span>
              )}
              {projectInput?.languages?.length > 0 && (
                <span className="px-3 py-1.5 rounded-full bg-white/20 border border-white/25">
                  언어: {projectInput.languages.join(', ')}
                </span>
              )}
              {projectInput?.interpretationTypes?.length > 0 && (
                <span className="px-3 py-1.5 rounded-full bg-white/20 border border-white/25">
                  통역 유형: {projectInput.interpretationTypes.join(', ')}
                </span>
              )}
            </div>
          </div>
        </header>

        <section className="grid grid-cols-1 lg:grid-cols-[320px_1fr] gap-0">
          <aside className="bg-slate-50 border-r border-slate-200/70 p-8 flex flex-col gap-6">
            <div>
              <h2 className="text-lg font-semibold text-slate-700 mb-2">프로젝트 정보</h2>
              <dl className="text-sm text-slate-600 space-y-1">
                <div className="flex justify-between gap-4"><dt className="font-medium">행사명</dt><dd className="text-right flex-1">{projectInput?.eventName || '-'}</dd></div>
                <div className="flex justify-between gap-4"><dt className="font-medium">행사 날짜</dt><dd className="text-right flex-1">{projectInput?.eventDate || '-'}</dd></div>
                <div className="flex justify-between gap-4"><dt className="font-medium">필요 인원</dt><dd className="text-right flex-1">{projectInput?.requiredPeople || '-'}명</dd></div>
                <div className="flex justify-between gap-4"><dt className="font-medium">대기 시간</dt><dd className="text-right flex-1">{projectInput?.standbyTime || '-'}</dd></div>
              </dl>
            </div>

            <div>
              <h2 className="text-lg font-semibold text-slate-700 mb-2">평가 우선순위</h2>
              <ol className="list-decimal list-inside text-sm text-slate-600 space-y-1">
                {(projectInput?.priorities || []).length > 0 ? (
                  projectInput.priorities.map((priority: string, index: number) => (
                    <li key={priority}>{index + 1}순위 · {priority}</li>
                  ))
                ) : (
                  <li>등록된 우선순위가 없습니다.</li>
                )}
              </ol>
            </div>

            <div className="mt-auto flex flex-col gap-3">
              <button
                className="w-full px-4 py-3 rounded-xl bg-indigo-500 text-white font-semibold shadow hover:bg-indigo-400"
                onClick={() => window.open(reportUrl, '_blank', 'noopener,noreferrer')}
              >
                새 창에서 보고서 열기
              </button>
              <button
                className="w-full px-4 py-3 rounded-xl bg-slate-200 text-slate-700 font-semibold shadow hover:bg-slate-300"
                onClick={onBackToProject}
              >
                프로젝트 정보 수정
              </button>
              <button
                className="w-full px-4 py-3 rounded-xl bg-white border border-slate-300 text-slate-600 font-semibold hover:bg-slate-50"
                onClick={onRestart}
              >
                처음으로 돌아가기
              </button>
            </div>
          </aside>

          <div className="relative min-h-[70vh] bg-white">
            <iframe
              title="추천 보고서 미리보기"
              src={reportUrl}
              className="w-full h-full min-h-[70vh] border-0"
              sandbox="allow-same-origin allow-scripts allow-popups"
            />
          </div>
        </section>
      </div>
    </main>
  );
};

export default RecommendationReportPage;
