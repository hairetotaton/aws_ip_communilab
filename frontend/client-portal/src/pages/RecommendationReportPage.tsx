import React from 'react';
import type { ClientData } from '../App';

interface RecommendationItem {
  talentId: string;
  name: string;
  score: number;
  priorityScore: number;
  industryScore: number;
  similarityScore: number;
  experienceScore: number;
  languageMatchScore: number;
  typeMatchScore: number;
  ratingScore: number;
  priorityBreakdown: Record<string, number>;
  matchedIndustries: string[];
  matchedLanguages: string[];
  matchedInterpretationTypes: string[];
  reasons: string[];
  profile: {
    education?: string;
    workExperience?: string;
    certifications?: string;
    otherDetails?: string;
    projectContext?: string;
    clientFeedbackText?: string;
    comlabFeedbackText?: string;
    specializationTags?: string[];
  };
}

interface RecommendationPayload {
  recommendations: RecommendationItem[];
  rankedCandidates: RecommendationItem[];
  filteredCandidates: number;
  totalCandidates: number;
  recommendationInput: any;
}

interface RecommendationReportPageProps {
  client: ClientData;
  projectInput: any;
  recommendation: RecommendationPayload;
  onRestart: () => void;
  onBackToProject: () => void;
}

const formatPercent = (value: number) => `${(value * 100).toFixed(1)}%`;

const truncate = (text?: string, maxLength = 220) => {
  if (!text) return '-';
  return text.length > maxLength ? `${text.slice(0, maxLength)}…` : text;
};

const RecommendationReportPage: React.FC<RecommendationReportPageProps> = ({
  client,
  projectInput,
  recommendation,
  onRestart,
  onBackToProject
}) => {
  if (!recommendation) {
    return null;
  }

  const topRecommendations = recommendation.recommendations || [];
  const additionalCandidates = (recommendation.rankedCandidates || []).slice(2);
  const priorities: string[] = projectInput?.priorities || [];

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 font-sans py-12 px-6">
      <div className="max-w-6xl mx-auto bg-white rounded-3xl shadow-xl border border-slate-200/60 overflow-hidden">
        <header className="bg-gradient-to-r from-blue-500 via-indigo-500 to-purple-500 text-white p-10">
          <div className="flex flex-col gap-4">
            <div className="flex items-center justify-between flex-wrap gap-4">
              <div>
                <h1 className="text-3xl font-bold">맞춤형 통역사 추천 보고서</h1>
                <p className="text-base opacity-90 mt-2">입력하신 프로젝트 요구사항을 기반으로 최적의 통역사 2인을 우선 추천했습니다.</p>
              </div>
              <div className="flex items-center gap-3 text-sm font-medium">
                <span className="bg-white/20 px-4 py-2 rounded-full">후보군 {recommendation.filteredCandidates}명</span>
                <span className="bg-white/20 px-4 py-2 rounded-full">전체 데이터 {recommendation.totalCandidates}명</span>
              </div>
            </div>
            <div className="flex flex-wrap gap-3 text-sm">
              {projectInput?.eventName && (
                <span className="bg-white/15 px-3 py-1.5 rounded-full">행사명: {projectInput.eventName}</span>
              )}
              {projectInput?.industries?.length > 0 && (
                <span className="bg-white/15 px-3 py-1.5 rounded-full">산업분야: {projectInput.industries.join(', ')}</span>
              )}
              {projectInput?.languages?.length > 0 && (
                <span className="bg-white/15 px-3 py-1.5 rounded-full">언어: {projectInput.languages.join(', ')}</span>
              )}
              {projectInput?.interpretationTypes?.length > 0 && (
                <span className="bg-white/15 px-3 py-1.5 rounded-full">통역 유형: {projectInput.interpretationTypes.join(', ')}</span>
              )}
              {projectInput?.eventType && (
                <span className="bg-white/15 px-3 py-1.5 rounded-full">행사: {projectInput.eventType}</span>
              )}
            </div>
          </div>
        </header>

        <div className="p-10 grid gap-10">
          <section className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="bg-slate-50 rounded-2xl border border-slate-200/60 p-6">
              <h2 className="text-lg font-semibold text-slate-700 mb-3">클라이언트 정보</h2>
              <dl className="text-sm leading-relaxed text-slate-600">
                <div className="flex justify-between"><dt className="font-medium">담당자</dt><dd>{client.name}</dd></div>
                <div className="flex justify-between"><dt className="font-medium">회사</dt><dd>{client.companyName || '-'}</dd></div>
                <div className="flex justify-between"><dt className="font-medium">연락처</dt><dd>{client.phone || '-'}</dd></div>
              </dl>
            </div>
            <div className="bg-slate-50 rounded-2xl border border-slate-200/60 p-6">
              <h2 className="text-lg font-semibold text-slate-700 mb-3">프로젝트 요구사항</h2>
              <ul className="text-sm text-slate-600 space-y-1">
                <li>행사명: {projectInput?.eventName || '-'}</li>
                <li>행사 종류: {projectInput?.eventType || '-'}</li>
                <li>예정일: {projectInput?.eventDate || '-'}</li>
                <li>필요 인원: {projectInput?.requiredPeople || '-'}명</li>
                <li>대기 시간: {projectInput?.standbyTime || '-'}</li>
              </ul>
            </div>
            <div className="bg-slate-50 rounded-2xl border border-slate-200/60 p-6">
              <h2 className="text-lg font-semibold text-slate-700 mb-3">평가 우선순위</h2>
              <ol className="text-sm text-slate-600 space-y-1">
                {priorities.length > 0 ? (
                  priorities.map((priority, index) => (
                    <li key={priority}>{index + 1}순위 · {priority}</li>
                  ))
                ) : (
                  <li>우선순위가 지정되지 않았습니다.</li>
                )}
              </ol>
            </div>
          </section>

          <section>
            <h2 className="text-2xl font-bold text-slate-800 mb-6">최우선 추천 통역사 2인</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {topRecommendations.map((item, index) => (
                <article key={item.talentId} className="border border-slate-200/60 rounded-2xl shadow-sm hover:shadow-md transition bg-white">
                  <div className="p-6 flex flex-col gap-4">
                    <div className="flex items-start justify-between">
                      <div>
                        <span className="text-xs font-semibold text-blue-600 bg-blue-50 px-2.5 py-1 rounded-full">{index === 0 ? '1순위' : '2순위'}</span>
                        <h3 className="text-xl font-bold text-slate-800 mt-3">{item.name}</h3>
                        <p className="text-sm text-slate-500 mt-1">총점 {formatPercent(item.score > 1 ? 1 : item.score)}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-sm text-slate-500">우선순위 종합 점수</p>
                        <p className="text-lg font-semibold text-blue-600">{formatPercent(item.priorityScore)}</p>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-4 text-sm text-slate-600">
                      <div>
                        <p className="font-semibold text-slate-700">산업 매칭</p>
                        <p>{item.matchedIndustries.length > 0 ? item.matchedIndustries.join(', ') : '-'}</p>
                      </div>
                      <div>
                        <p className="font-semibold text-slate-700">언어/통역 유형</p>
                        <p>{item.matchedLanguages.length > 0 ? item.matchedLanguages.join(', ') : '-'} / {item.matchedInterpretationTypes.length > 0 ? item.matchedInterpretationTypes.join(', ') : '-'}</p>
                      </div>
                      <div>
                        <p className="font-semibold text-slate-700">고객 평가</p>
                        <p>{item.ratingScore >= 0.8 ? '상 (우수)' : item.ratingScore >= 0.6 ? '중 (양호)' : '하 (보완 필요)'}</p>
                      </div>
                      <div>
                        <p className="font-semibold text-slate-700">경험 지수</p>
                        <p>{formatPercent(item.experienceScore)}</p>
                      </div>
                    </div>

                    <div className="bg-slate-50 rounded-xl p-4">
                      <p className="text-sm font-semibold text-slate-700 mb-2">우선순위 대응 점수</p>
                      <ul className="space-y-1 text-sm text-slate-600">
                        {Object.entries(item.priorityBreakdown).map(([priority, score]) => (
                          <li key={priority}>
                            <span className="font-medium text-slate-700">{priority.split(' : ')[0]}</span>
                            <span className="ml-2 text-blue-600">{formatPercent(score)}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    {item.reasons.length > 0 && (
                      <div className="bg-white rounded-xl border border-slate-200/60 p-4">
                        <p className="text-sm font-semibold text-slate-700 mb-2">추천 사유</p>
                        <ul className="text-sm text-slate-600 space-y-1">
                          {item.reasons.map((reason) => (
                            <li key={reason}>{reason}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    <details className="bg-slate-50/80 rounded-xl p-4 text-sm text-slate-600">
                      <summary className="cursor-pointer font-semibold text-slate-700">프로필 주요 정보</summary>
                      <div className="mt-3 space-y-3">
                        <div>
                          <p className="font-semibold text-slate-700">주요 경력</p>
                          <p>{truncate(item.profile.workExperience)}</p>
                        </div>
                        <div>
                          <p className="font-semibold text-slate-700">프로젝트 경험</p>
                          <p>{truncate(item.profile.projectContext)}</p>
                        </div>
                        <div>
                          <p className="font-semibold text-slate-700">고객 피드백</p>
                          <p>{truncate(item.profile.clientFeedbackText, 160)}</p>
                        </div>
                      </div>
                    </details>
                  </div>
                </article>
              ))}
            </div>
          </section>

          {additionalCandidates.length > 0 && (
            <section>
              <h2 className="text-xl font-semibold text-slate-800 mb-4">추가 검토 후보</h2>
              <div className="overflow-hidden rounded-2xl border border-slate-200/60 bg-white">
                <table className="min-w-full text-sm">
                  <thead className="bg-slate-100 text-slate-600 uppercase text-xs tracking-wide">
                    <tr>
                      <th className="px-4 py-3 text-left font-semibold">순위</th>
                      <th className="px-4 py-3 text-left font-semibold">이름</th>
                      <th className="px-4 py-3 text-left font-semibold">점수</th>
                      <th className="px-4 py-3 text-left font-semibold">강점 요약</th>
                    </tr>
                  </thead>
                  <tbody>
                    {additionalCandidates.map((item, index) => (
                      <tr key={item.talentId} className="border-t border-slate-100">
                        <td className="px-4 py-3 text-slate-500">{index + 3}</td>
                        <td className="px-4 py-3 text-slate-700 font-medium">{item.name}</td>
                        <td className="px-4 py-3 text-blue-600 font-semibold">{formatPercent(item.score > 1 ? 1 : item.score)}</td>
                        <td className="px-4 py-3 text-slate-600">{item.reasons[0] || '-'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {projectInput?.additionalRequests && (
            <section className="bg-slate-50 rounded-2xl border border-slate-200/60 p-6">
              <h2 className="text-lg font-semibold text-slate-700 mb-3">기타 요청사항</h2>
              <p className="text-sm text-slate-600 whitespace-pre-wrap">{projectInput.additionalRequests}</p>
            </section>
          )}

          <section className="flex flex-col md:flex-row gap-4 justify-between">
            <div className="text-sm text-slate-500">
              추천 결과는 입력된 요구사항과 내부 평가 데이터를 기반으로 계산되었습니다. 세부 상담이 필요하면 CommuniLab 매니저에게 문의해 주세요.
            </div>
            <div className="flex gap-3">
              <button
                type="button"
                onClick={onBackToProject}
                className="px-6 py-2.5 text-sm font-semibold border border-slate-300 rounded-xl text-slate-600 hover:bg-slate-100 transition"
              >
                프로젝트 정보 수정하기
              </button>
              <button
                type="button"
                onClick={onRestart}
                className="px-6 py-2.5 text-sm font-semibold bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition"
              >
                새 프로젝트 등록
              </button>
            </div>
          </section>
        </div>
      </div>
    </main>
  );
};

export default RecommendationReportPage;
