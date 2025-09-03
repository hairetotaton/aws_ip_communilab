import React, { useState, useRef, useEffect } from 'react';
import { ChevronDownIcon, CloseIcon, CheckIcon, CalendarIcon } from '../components/Icons';

interface FormFieldProps {
  label: string;
  children: React.ReactNode;
  className?: string;
}

const FormField: React.FC<FormFieldProps> = ({ label, children, className = '' }) => (
  <div className={`flex flex-col gap-2 ${className}`}>
    <label className="font-medium text-sm text-zinc-700">
      {label}
    </label>
    {children}
  </div>
);

interface CheckboxProps {
  id: string;
  label: string;
  name: string;
}

const Checkbox: React.FC<CheckboxProps> = ({ id, label, name }) => (
    <div className="flex items-center gap-2">
        <div className="relative flex items-center">
            <input
                type="checkbox"
                id={id}
                name={name}
                value={label}
                className="peer appearance-none h-5 w-5 bg-white rounded border border-gray-400 checked:bg-blue-600 checked:border-blue-600 focus:outline-none transition-colors"
            />
            <svg
                className="absolute w-3 h-3 left-1 top-1 text-white pointer-events-none hidden peer-checked:block"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="4"
                strokeLinecap="round"
                strokeLinejoin="round"
            >
                <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
        </div>
        <label htmlFor={id} className="text-sm text-zinc-600">{label}</label>
    </div>
);

interface RadioProps {
    id: string;
    label: string;
    name: string;
}

const RadioButton: React.FC<RadioProps> = ({ id, label, name }) => (
    <div className="flex items-center gap-2">
        <div className="relative flex items-center">
            <input
                type="radio"
                id={id}
                name={name}
                value={label}
                className="peer appearance-none h-5 w-5 bg-white rounded-full border border-gray-400 checked:border-blue-600 focus:outline-none transition-colors"
            />
            <div className="absolute w-2.5 h-2.5 left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-blue-600 hidden peer-checked:block"></div>
        </div>
        <label htmlFor={id} className="text-sm text-zinc-600">{label}</label>
    </div>
);

interface ProjectInfoFormProps {
  clientId?: string;
  onSubmit?: (data: any) => void;
}

const ProjectInfoForm: React.FC<ProjectInfoFormProps> = ({ clientId, onSubmit }) => {
  const [selectedIndustries, setSelectedIndustries] = useState(['IT/기술/통신']);
  const [isEventTypeOpen, setIsEventTypeOpen] = useState(false);
  const [isIndustryOpen, setIsIndustryOpen] = useState(false);
  const [isStandbyTimeOpen, setIsStandbyTimeOpen] = useState(false);
  const [isPriorityOpen, setIsPriorityOpen] = useState(false);

  const [selectedEventType, setSelectedEventType] = useState('(선택)');
  const [selectedStandbyTime, setSelectedStandbyTime] = useState('(선택)');
  const [selectedPriorities, setSelectedPriorities] = useState<string[]>([]);
  const [eventDate, setEventDate] = useState('');
  const [requiredPeople, setRequiredPeople] = useState('');
  const [additionalRequests, setAdditionalRequests] = useState('');
  
  const eventTypeRef = useRef<HTMLDivElement>(null);
  const industryRef = useRef<HTMLDivElement>(null);
  const standbyTimeRef = useRef<HTMLDivElement>(null);
  const priorityRef = useRef<HTMLDivElement>(null);

  const removeIndustry = (industryToRemove: string) => {
    setSelectedIndustries(selectedIndustries.filter(industry => industry !== industryToRemove));
  };
  
  const eventTypes = [
    '국제회의', 
    '수출입 상담회', 
    '기자 간담회', 
    '온라인 세미나(웨비나)', 
    '비즈니스 미팅', 
    '수행 통역', 
    '팸투어', 
    '리에종'
  ];
  const interpretationTypes = ["순차통역", "동시통역", "위스퍼링"];
  const languages = [
    ["영어", "중국어", "대만어", "일본어", "스페인어"],
    ["러시아어", "베트남어", "아랍어", "독일어", "프랑스어"]
  ];
  const experienceLevels = ["2년 이하", "3~5년", "5년~10년", "10년 이상"];
  const dailyWorkHours = [
    { value: 4, label: "4시간(반나절)" },
    { value: 6, label: "6시간(하루)" },
    { value: 8, label: "6시간 이상(협의)" },
  ];
  
  const industries = [
    'IT/기술/통신', '노동/노무/인사/HR', '법률/규제/행정', '조선/해양/물류', '금융/경제/보험/회계/세무', 'IPO/IR/투자자관계/증권상장', '에너지/자원/환경/기후', '반도체/디스플레이/전자', '블록체인/가상자산/핀테크',
    '의료/제약/보건/바이오', '식품/농업/F&B', '소비재/유통/리테일/마케팅', '건설/건축/인프라', '국방/안보/방위산업/무기', '자동차/모빌리티/항공우주', '외교/정치/국제관계/북한', '배터리/전기화학/소재', '문화/엔터/미디어/스포츠'
  ];
  const industryColumns = [industries.slice(0, 9), industries.slice(9)];

  const standbyTimes = [
      '30분 전(기본)',
      '1시간 전',
      '1시간 30분 전',
      '2시간 전',
      '2시간 이상(협의)'
  ];

  const priorities = [
    '전문성(Expertise) : 주제 지식 및 전문 용어 이해도',
    '정확성(Accuracy) : 의미 전달 충실도, 발화 명료성',
    '경력(Experience) : 주요 프로젝트 수행 경험',
    '신뢰성(Reliability) : 협업 태도, 일정 준수 능력',
    '타깃업계평가(Target Industry Fit) : 동종업계 이전 클라이언트의 피드백',
  ];

  const handleIndustrySelect = (industry: string) => {
    const isSelected = selectedIndustries.includes(industry);
    if (isSelected) {
        setSelectedIndustries(selectedIndustries.filter(item => item !== industry));
    } else {
        if (selectedIndustries.length < 3) {
            setSelectedIndustries([...selectedIndustries, industry]);
        }
    }
  };
  
  const handlePrioritySelect = (priority: string) => {
    if (!selectedPriorities.includes(priority)) {
        setSelectedPriorities([...selectedPriorities, priority]);
    } else {
        removePriority(priority);
    }
  };

  const removePriority = (priorityToRemove: string) => {
    setSelectedPriorities(selectedPriorities.filter(p => p !== priorityToRemove));
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    // Collect all form data
    const formData = new FormData(e.target as HTMLFormElement);
    const projectData = {
      clientId,
      eventType: selectedEventType,
      eventDate,
      requiredPeople: parseInt(requiredPeople) || 0,
      interpretationTypes: formData.getAll('interpretation_type'),
      languages: formData.getAll('language'),
      industries: selectedIndustries,
      experienceLevel: formData.get('experience'),
      dailyWorkHours: parseInt(formData.get('daily_work_hours') as string, 10),
      standbyTime: selectedStandbyTime,
      priorities: selectedPriorities,
      additionalRequests
    };

    if (onSubmit) {
      onSubmit(projectData);
    }
  };

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
        if (eventTypeRef.current && !eventTypeRef.current.contains(event.target as Node)) {
            setIsEventTypeOpen(false);
        }
        if (industryRef.current && !industryRef.current.contains(event.target as Node)) {
            setIsIndustryOpen(false);
        }
        if (standbyTimeRef.current && !standbyTimeRef.current.contains(event.target as Node)) {
            setIsStandbyTimeOpen(false);
        }
        if (priorityRef.current && !priorityRef.current.contains(event.target as Node)) {
            setIsPriorityOpen(false);
        }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
        document.removeEventListener('mousedown', handleClickOutside);
    };
  }, []);

  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="max-w-4xl mx-auto px-6">
        <h1 className="text-3xl font-bold text-zinc-800 mb-8">프로젝트 정보 입력</h1>

        <form onSubmit={handleFormSubmit} className="bg-white rounded-lg shadow-md p-8 space-y-6">
          {/* Event Type & Date */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <FormField label="행사유형">
              <div className="relative" ref={eventTypeRef}>
                <button 
                    type="button"
                    className="w-full h-11 px-3 bg-white rounded-lg border border-zinc-200 flex items-center justify-between text-left"
                    onClick={() => setIsEventTypeOpen(!isEventTypeOpen)}
                >
                    <span className="text-zinc-600">{selectedEventType}</span>
                    <ChevronDownIcon className={`w-4 h-4 text-zinc-400 transition-transform ${isEventTypeOpen ? 'rotate-180' : ''}`}/>
                </button>
                {isEventTypeOpen && (
                    <div className="absolute top-full left-0 w-full mt-1 bg-white border border-zinc-200 rounded-lg shadow-lg z-10">
                        {eventTypes.map((type) => (
                            <button
                                key={type}
                                type="button"
                                className="w-full px-3 py-2 text-left hover:bg-zinc-50 text-zinc-700"
                                onClick={() => {
                                    setSelectedEventType(type);
                                    setIsEventTypeOpen(false);
                                }}
                            >
                                {type}
                            </button>
                        ))}
                    </div>
                )}
              </div>
            </FormField>

            <FormField label="행사일정">
              <div className="relative">
                <input 
                    type="date"
                    className="w-full h-11 px-3 pr-10 bg-white rounded-lg border border-zinc-200 text-zinc-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    value={eventDate}
                    onChange={(e) => setEventDate(e.target.value)}
                />
                <CalendarIcon className="absolute right-3 top-1/2 -translate-y-1/2 w-5 h-5 text-zinc-400 pointer-events-none"/>
              </div>
            </FormField>
          </div>

          {/* Required People */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <FormField label="필요인원">
                  <input 
                      type="number"
                      min="1"
                      className="w-full h-11 px-3 bg-white rounded-lg border border-zinc-200 text-zinc-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
                      placeholder=" (숫자만 입력)"
                      value={requiredPeople}
                      onChange={(e) => setRequiredPeople(e.target.value)}
                  />
              </FormField>
          </div>

          {/* Interpretation Type */}
          <FormField label="통역유형">
            <div className="flex gap-6">
              {interpretationTypes.map((type, index) => (
                <Checkbox 
                  key={type} 
                  id={`type-${index}`} 
                  label={type} 
                  name="interpretation_type" 
                />
              ))}
            </div>
          </FormField>

          {/* Languages */}
          <FormField label="언어">
            <div className="space-y-3">
              {languages.map((languageRow, rowIndex) => (
                <div key={rowIndex} className="flex gap-6 flex-wrap">
                  {languageRow.map((language, index) => (
                    <Checkbox 
                      key={language} 
                      id={`lang-${rowIndex}-${index}`} 
                      label={language} 
                      name="language" 
                    />
                  ))}
                </div>
              ))}
            </div>
          </FormField>

          {/* Industry Field */}
          <FormField label="업계분야 (최대 3개 선택)">
            <div className="relative" ref={industryRef}>
              <button 
                type="button"
                className="w-full min-h-[44px] px-3 py-2 bg-white rounded-lg border border-zinc-200 flex items-center justify-between text-left"
                onClick={() => setIsIndustryOpen(!isIndustryOpen)}
              >
                <div className="flex flex-wrap gap-2 flex-1">
                  {selectedIndustries.length > 0 ? (
                    selectedIndustries.map((industry) => (
                      <span 
                        key={industry} 
                        className="inline-flex items-center gap-1 px-2 py-1 bg-blue-50 text-blue-700 rounded-md text-sm"
                      >
                        {industry}
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            removeIndustry(industry);
                          }}
                          className="hover:text-blue-900"
                        >
                          <CloseIcon className="w-3 h-3"/>
                        </button>
                      </span>
                    ))
                  ) : (
                    <span className="text-zinc-400">(선택)</span>
                  )}
                </div>
                <ChevronDownIcon className={`w-4 h-4 text-zinc-400 transition-transform ${isIndustryOpen ? 'rotate-180' : ''}`}/>
              </button>

              {isIndustryOpen && (
                <div className="absolute top-full left-0 w-full mt-1 bg-white border border-zinc-200 rounded-lg shadow-lg z-10 max-h-96 overflow-y-auto">
                  <div className="grid grid-cols-2 gap-0 border-collapse">
                    {industryColumns.map((column, colIndex) => (
                      <div key={colIndex} className="border-r last:border-r-0">
                        {column.map((industry) => {
                          const isSelected = selectedIndustries.includes(industry);
                          return (
                            <button
                              key={industry}
                              type="button"
                              className={`w-full px-3 py-2 text-left text-sm border-b last:border-b-0 hover:bg-zinc-50 ${
                                isSelected ? 'bg-blue-50 text-blue-700 font-medium' : 'text-zinc-700'
                              }`}
                              onClick={() => handleIndustrySelect(industry)}
                            >
                              <span className="flex items-center gap-2">
                                {isSelected && <CheckIcon className="w-4 h-4"/>}
                                {industry}
                              </span>
                            </button>
                          );
                        })}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </FormField>

          {/* Experience Level */}
          <FormField label="경력">
            <div className="flex gap-6 flex-wrap">
              {experienceLevels.map((level, index) => (
                <RadioButton
                  key={level} 
                  id={`exp-${index}`} 
                  label={level} 
                  name="experience" 
                />
              ))}
            </div>
          </FormField>

          {/* Daily Work Hours */}
          <FormField label="1일 작업시간">
            <div className="flex gap-6 flex-wrap">
              {dailyWorkHours.map((hours, index) => (
                <RadioButton 
                  key={hours.value} 
                  id={`hours-${index}`} 
                  label={hours.label} 
                  name="daily_work_hours" 
                />
              ))}
            </div>
          </FormField>

          {/* Standby Time */}
          <FormField label="대기시간">
            <div className="relative max-w-xs" ref={standbyTimeRef}>
              <button 
                type="button"
                className="w-full h-11 px-3 bg-white rounded-lg border border-zinc-200 flex items-center justify-between"
                onClick={() => setIsStandbyTimeOpen(!isStandbyTimeOpen)}
              >
                <span className="text-zinc-600">{selectedStandbyTime}</span>
                <ChevronDownIcon className={`w-4 h-4 text-zinc-400 transition-transform ${isStandbyTimeOpen ? 'rotate-180' : ''}`}/>
              </button>
              {isStandbyTimeOpen && (
                <div className="absolute top-full left-0 w-full mt-1 bg-white border border-zinc-200 rounded-lg shadow-lg z-10">
                  {standbyTimes.map((time) => (
                    <button
                      key={time}
                      type="button"
                      className="w-full px-3 py-2 text-left hover:bg-zinc-50 text-zinc-700"
                      onClick={() => {
                        setSelectedStandbyTime(time);
                        setIsStandbyTimeOpen(false);
                      }}
                    >
                        {time}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </FormField>

          {/* Priorities */}
          <FormField label="우선순위">
            <div className="relative" ref={priorityRef}>
              <button 
                type="button"
                className="w-full min-h-[44px] px-3 py-2 bg-white rounded-lg border border-zinc-200 flex items-center justify-between text-left"
                onClick={() => setIsPriorityOpen(!isPriorityOpen)}
              >
                <div className="flex flex-wrap gap-2 flex-1">
                  {selectedPriorities.length > 0 ? (
                    selectedPriorities.map((priority, index) => (
                      <span 
                        key={priority} 
                        className="inline-flex items-center gap-1 px-2 py-1 bg-purple-50 text-purple-700 rounded-md text-sm"
                      >
                        {index + 1}. {priority.split(':')[0].trim()}
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            removePriority(priority);
                          }}
                          className="hover:text-purple-900"
                        >
                          <CloseIcon className="w-3 h-3"/>
                        </button>
                      </span>
                    ))
                  ) : (
                    <span className="text-zinc-400">(선택)</span>
                  )}
                </div>
                <ChevronDownIcon className={`w-4 h-4 text-zinc-400 transition-transform ${isPriorityOpen ? 'rotate-180' : ''}`}/>
              </button>

              {isPriorityOpen && (
                <div className="absolute top-full left-0 w-full mt-1 bg-white border border-zinc-200 rounded-lg shadow-lg z-10 max-h-80 overflow-y-auto">
                  {priorities.map((priority) => {
                    const isSelected = selectedPriorities.includes(priority);
                    return (
                      <button
                        key={priority}
                        type="button"
                        className={`w-full px-3 py-3 text-left text-sm border-b last:border-b-0 hover:bg-zinc-50 ${
                          isSelected ? 'bg-purple-50 text-purple-700' : 'text-zinc-700'
                        }`}
                        onClick={() => handlePrioritySelect(priority)}
                      >
                        <span className="flex items-start gap-2">
                          {isSelected && <CheckIcon className="w-4 h-4 mt-0.5 flex-shrink-0"/>}
                          <span>{priority}</span>
                        </span>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </FormField>

          {/* Additional Requests */}
          <FormField label="추가 요청사항">
            <textarea 
              className="w-full min-h-[120px] p-3 bg-white rounded-lg border border-zinc-200 text-zinc-600 resize-vertical focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="추가 요청사항을 입력해주세요..."
              value={additionalRequests}
              onChange={(e) => setAdditionalRequests(e.target.value)}
            />
          </FormField>

          {/* Submit Button */}
          <div className="flex justify-end pt-4">
            <button 
              type="submit"
              className="px-8 py-3 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
            >
              제출하기
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default ProjectInfoForm;