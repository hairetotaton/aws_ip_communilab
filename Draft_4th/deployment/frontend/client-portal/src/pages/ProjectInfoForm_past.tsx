import React, { useState, useRef, useEffect } from 'react';
import { ChevronDownIcon, CloseIcon, CheckIcon, CalendarIcon } from '../components/Icons';

interface FormFieldProps {
  label: string;
  children: React.ReactNode;
  className?: string;
}

const FormField: React.FC<FormFieldProps> = ({ label, children, className = '' }) => (
  <div className={`flex flex-col gap-6 ${className}`}>
    <span className="text-2xl font-black text-slate-800">
      {label}
    </span>
    {children}
  </div>
);

const inputBaseClasses = "w-full rounded-2xl border-2 border-slate-300 bg-white px-8 py-6 text-2xl text-slate-900 placeholder:text-slate-400 placeholder:text-xl transition-all hover:border-slate-400 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/20 focus-visible:border-blue-500";

interface CheckboxProps {
  id: string;
  label: string;
  name: string;
}

const Checkbox: React.FC<CheckboxProps> = ({ id, label, name }) => (
  <label htmlFor={id} className="inline-flex items-center gap-6 cursor-pointer hover:text-slate-800">
    <span className="relative flex items-center">
      <input
        type="checkbox"
        id={id}
        name={name}
        value={label}
        className="peer h-9 w-9 cursor-pointer appearance-none rounded-lg border-2 border-slate-300 bg-white transition-all hover:border-slate-400 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/20 checked:border-blue-500 checked:bg-blue-500"
      />
      <svg
        className="pointer-events-none absolute left-2 top-2 hidden h-5 w-5 stroke-[3] text-white peer-checked:block"
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <polyline points="20 6 9 17 4 12"></polyline>
      </svg>
    </span>
    <span className="text-2xl font-semibold text-slate-700">{label}</span>
  </label>
);

interface RadioProps {
    id: string;
    label: string;
    name: string;
}

const RadioButton: React.FC<RadioProps> = ({ id, label, name }) => (
  <label htmlFor={id} className="inline-flex items-center gap-6 cursor-pointer hover:text-slate-800">
    <span className="relative flex items-center">
      <input
        type="radio"
        id={id}
        name={name}
        value={label}
        className="peer h-9 w-9 cursor-pointer appearance-none rounded-full border-2 border-slate-300 bg-white transition-all hover:border-slate-400 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/20 checked:border-blue-500"
      />
      <span className="absolute left-1/2 top-1/2 hidden h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full bg-blue-500 peer-checked:block"></span>
    </span>
    <span className="text-2xl font-semibold text-slate-700">{label}</span>
  </label>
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
  const interpretationTypes = ['순차통역', '동시통역', '위스퍼링'];
  const languages = [
    ["영어", "중국어", "대만어", "일본어", "스페인어"],
    ["러시아어", "베트남어", "아랍어", "독일어", "프랑스어"]
  ];
  const experienceLevels = ['2년 이하', '3~5년', '5년~10년', '10년 이상'];
  const dailyWorkHours = ['4시간(반나절)', '6시간(하루)', '6시간 이상(협의)'];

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
      dailyWorkHours: formData.get('daily_work_hours'),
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
    <div className="w-[98vw] max-w-[2400px] mx-auto px-24 py-20 bg-white rounded-3xl shadow-2xl">
      <form onSubmit={handleFormSubmit} className="space-y-20">
          <div className="text-center mb-20">
            <h1 className="text-6xl font-black text-slate-900 tracking-tight">프로젝트 정보 입력</h1>
          </div>

          <div className="grid grid-cols-1 2xl:grid-cols-2 gap-x-32 gap-y-16">
            {/* Row 1 */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-24">
              <FormField label="행사 종류">
                <div className="relative" ref={eventTypeRef}>
                  <button 
                    type="button"
                    onClick={() => setIsEventTypeOpen(!isEventTypeOpen)}
                    className="flex w-full items-center justify-between rounded-2xl border-2 border-slate-300 bg-white px-8 py-7 text-2xl font-bold text-slate-700 transition-all hover:border-slate-400 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/20 focus-visible:border-blue-500"
                  >
                    <span>{selectedEventType}</span>
                    <ChevronDownIcon />
                  </button>
                  {isEventTypeOpen && (
                      <div className="absolute z-10 w-full mt-6 bg-white border-2 border-slate-200 rounded-3xl shadow-2xl px-8 py-8 flex flex-col gap-5 max-h-[500px] overflow-y-auto">
                          {eventTypes.map((type, index) => (
                              <div
                                  key={type}
                                  onClick={() => {
                                      setSelectedEventType(type);
                                      setIsEventTypeOpen(false);
                                  }}
                                  className={`px-6 py-4 rounded-xl cursor-pointer text-xl flex items-center gap-4 transition-all hover:bg-slate-100
                                      ${index === 0 ? 'bg-slate-100/80' : ''}
                                      ${selectedEventType === type ? 'text-blue-600' : 'text-slate-600'}
                                  `}
                              >
                                  <div className={`w-8 h-8 border-2 rounded-lg flex-shrink-0 flex items-center justify-center
                                      ${selectedEventType === type ? 'border-blue-500 bg-blue-500' : 'border-slate-300'}
                                  `}>
                                      {selectedEventType === type && <CheckIcon className="w-5 h-5 text-white" />}
                                  </div>
                                  <span>{type}</span>
                            </div>
                        ))}
                    </div>
                  )}
                </div>
              </FormField>
              <FormField label="행사 날짜">
                <div className="relative">
                  <input
                      id="event-date"
                      type="text"
                      placeholder="YY/MM/DD"
                      onFocus={(e) => {
                          e.currentTarget.type = 'date';
                          try { (e.currentTarget as any).showPicker(); } catch (e) { /* Fallback for browsers that don't support showPicker() */ }
                      }}
                      onBlur={(e) => {
                          if (!e.currentTarget.value) {
                              e.currentTarget.type = 'text';
                          }
                      }}
                      onChange={(e) => setEventDate(e.target.value)}
                      value={eventDate}
                      className={`${inputBaseClasses} pr-14`}
                  />
                  <label htmlFor="event-date" className="absolute inset-y-0 right-0 flex items-center pr-5 cursor-pointer">
                     <CalendarIcon />
                  </label>
              </div>
              </FormField>
            </div>
            <FormField label="필요 경력">
                <div className="flex flex-wrap gap-x-24 gap-y-14">
                    {experienceLevels.map((level) => <RadioButton key={level} id={`exp-${level}`} label={level} name="experience" />)}
                </div>
            </FormField>

            {/* Row 2 */}
            <FormField label="필요 인원">
                <div className="relative">
                  <input
                    type="text"
                    placeholder="숫자만 입력 가능"
                    className={inputBaseClasses}
                    value={requiredPeople}
                    onChange={(e) => setRequiredPeople(e.target.value)}
                  />
                  <span className="absolute inset-y-0 right-8 flex items-center text-2xl font-bold text-slate-500">명</span>
                </div>
            </FormField>
            <FormField label="일별 통역 근무 시간">
                <div className="flex flex-wrap gap-x-24 gap-y-14">
                    {dailyWorkHours.map((time) => <RadioButton key={time} id={`time-${time}`} label={time} name="daily_work_hours" />)}
                </div>
            </FormField>

            {/* Row 3 */}
            <FormField label="통역종류(복수선택가능)">
                <div className="flex flex-wrap gap-x-24 gap-y-12">
                     {interpretationTypes.map((type) => <Checkbox key={type} id={`interpretation-${type}`} label={type} name="interpretation_type" />)}
                </div>
            </FormField>
            <FormField label="사전 대기 시간">
                <div className="relative" ref={standbyTimeRef}>
                    <button 
                        type="button"
                        onClick={() => setIsStandbyTimeOpen(!isStandbyTimeOpen)}
                        className="flex w-full items-center justify-between rounded-2xl border-2 border-slate-300 bg-white px-8 py-7 text-2xl font-bold text-slate-700 transition-all hover:border-slate-400 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/20 focus-visible:border-blue-500"
                    >
                        <span>{selectedStandbyTime}</span>
                        <ChevronDownIcon />
                    </button>
                    {isStandbyTimeOpen && (
                        <div className="absolute z-10 w-full mt-6 bg-white border-2 border-slate-200 rounded-3xl shadow-2xl px-8 py-8 flex flex-col gap-5 max-h-[500px] overflow-y-auto">
                            {standbyTimes.map((time, index) => (
                                <div
                                    key={time}
                                    onClick={() => {
                                        setSelectedStandbyTime(time);
                                        setIsStandbyTimeOpen(false);
                                    }}
                                    className={`px-6 py-4 rounded-xl cursor-pointer text-xl flex items-center gap-4 transition-all hover:bg-slate-100
                                        ${index === 0 ? 'bg-slate-100/80' : ''}
                                        ${selectedStandbyTime === time ? 'text-[#1455FE]' : 'text-slate-500'}
                                    `}
                                >
                                    <div className={`w-8 h-8 border-2 rounded-lg flex-shrink-0 flex items-center justify-center
                                        ${selectedStandbyTime === time ? 'border-[#1455FE] bg-[#1455FE]' : 'border-slate-300'}
                                    `}>
                                         {selectedStandbyTime === time && <CheckIcon className="w-5 h-5 text-white" />}
                                    </div>
                                    <span>{time}</span>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            </FormField>

            {/* Row 4 */}
            <FormField label="언어(복수선택가능)">
                <div className="flex flex-col gap-14">
                    {languages.map((row, rowIndex) => (
                      <div key={rowIndex} className="flex flex-wrap gap-x-16 gap-y-8">
                          {row.map((lang) => <Checkbox key={lang} id={`lang-${lang}`} label={lang} name="language" />)}
                      </div>
                    ))}
                </div>
            </FormField>
            <FormField label="평가항목 우선순위">
                 <div className="relative" ref={priorityRef}>
                    <button
                        type="button"
                        onClick={() => setIsPriorityOpen(!isPriorityOpen)}
                        className="flex w-full items-center justify-between rounded-2xl border-2 border-slate-300 bg-white px-8 py-7 text-2xl font-bold text-slate-700 transition-all hover:border-slate-400 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/20 focus-visible:border-blue-500"
                    >
                        <span>(선택) 순위에 따라 순서대로 선택해 주세요.</span>
                        <ChevronDownIcon />
                    </button>
                    {isPriorityOpen && (
                        <div className="absolute z-10 w-full mt-6 bg-white border-2 border-slate-200 rounded-3xl shadow-2xl px-8 py-8 flex flex-col gap-5 max-h-[500px] overflow-y-auto">
                            {priorities.map((priority, index) => {
                                const isSelected = selectedPriorities.includes(priority);
                                return (
                                    <div
                                        key={priority}
                                        onClick={() => handlePrioritySelect(priority)}
                                    className={`px-6 py-4 rounded-xl cursor-pointer text-xl flex items-center gap-4 transition-all hover:bg-slate-100
                                            ${index === 0 ? 'bg-slate-100/80' : ''}
                                            ${isSelected ? 'text-[#1455FE]' : 'text-slate-500'}
                                        `}
                                    >
                                        <div className={`w-7 h-7 border-[1.5px] rounded-sm flex-shrink-0 flex items-center justify-center
                                            ${isSelected ? 'border-[#1455FE] bg-[#1455FE]' : 'border-slate-300'}
                                        `}>
                                            {isSelected && <CheckIcon className="w-5 h-5 text-white" />}
                                        </div>
                                        <span>{priority}</span>
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>
                {selectedPriorities.length > 0 && (
                  <div className="flex flex-col gap-8 mt-14">
                    {selectedPriorities.map((priority, index) => (
                      <div key={priority} className="flex items-center gap-6 rounded-2xl bg-slate-100 px-8 py-6 text-2xl font-bold text-slate-800">
                        <span className="flex h-12 w-12 items-center justify-center rounded-full bg-blue-500 text-xl font-bold text-white">{index + 1}</span>
                        <span className="flex-1 text-2xl leading-relaxed text-slate-700">{priority}</span>
                        <button onClick={() => removePriority(priority)} className="text-slate-400 transition hover:text-slate-600">
                          <CloseIcon className="h-8 w-8" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
            </FormField>

            {/* Row 5 */}
            <FormField label="산업분야(최대 3개 선택가능)">
                <div className="relative" ref={industryRef}>
                    <button
                        type="button"
                        onClick={() => setIsIndustryOpen(!isIndustryOpen)}
                        className="flex w-full items-center justify-between rounded-2xl border-2 border-slate-300 bg-white px-8 py-7 text-2xl font-bold text-slate-700 transition-all hover:border-slate-400 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/20 focus-visible:border-blue-500"
                    >
                        <span>(선택)</span>
                        <ChevronDownIcon />
                    </button>
                    {isIndustryOpen && (
                        <div className="absolute z-10 w-auto mt-4 bg-white border border-slate-200/80 rounded-2xl shadow-2xl px-5 py-5 flex gap-7">
                            {industryColumns.map((column, colIndex) => (
                                <div key={colIndex} className="flex flex-col gap-1">
                                    {column.map((industry, index) => {
                                        const isSelected = selectedIndustries.includes(industry);
                                        return (
                                            <div
                                                key={industry}
                                                onClick={() => handleIndustrySelect(industry)}
                                                className={`px-6 py-4 rounded-xl cursor-pointer text-xl flex items-center gap-4 transition-all hover:bg-slate-100 whitespace-nowrap
                                                    ${index === 0 && colIndex === 0 ? 'bg-slate-100/80' : ''}
                                                    ${isSelected ? 'text-[#1455FE]' : 'text-slate-500'}
                                                `}
                                            >
                                                <div className={`w-7 h-7 rounded-md border-2 flex-shrink-0 flex items-center justify-center
                                                    ${isSelected ? 'border-[#1455FE] bg-[#1455FE]' : 'border-slate-300'}
                                                `}>
                                                    {isSelected && <CheckIcon className="w-5 h-5 text-white" />}
                                                </div>
                                                <span className="whitespace-nowrap">{industry}</span>
                                            </div>
                                        );
                                    })}
                                </div>
                            ))}
                        </div>
                    )}
                </div>
                {selectedIndustries.length > 0 && (
                  <div className="mt-14 flex flex-wrap gap-6">
                    {selectedIndustries.map(industry => (
                      <div key={industry} className="flex items-center gap-5 rounded-2xl bg-blue-50 px-8 py-5 text-2xl font-bold text-blue-600">
                        <span>{industry}</span>
                        <button onClick={() => removeIndustry(industry)} className="text-blue-600 transition hover:text-blue-700">
                          <CloseIcon className="h-8 w-8" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
            </FormField>
            <FormField label="기타 요청사항">
                <textarea
                  rows={8}
                  placeholder="다른 요청 사항이 있는 경우 자유롭게 입력해 주세요."
                  className="w-full rounded-2xl border-2 border-slate-300 bg-white px-8 py-6 text-2xl text-slate-900 placeholder:text-slate-400 placeholder:text-xl resize-none min-h-[250px] transition-all hover:border-slate-400 focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/20 focus-visible:border-blue-500"
                  value={additionalRequests}
                  onChange={(e) => setAdditionalRequests(e.target.value)}
                />
            </FormField>
          </div>

          <div className="mt-24 pt-16 border-t-2 border-slate-200">
            <button
              type="submit"
              className="w-full rounded-3xl bg-gradient-to-r from-blue-500 to-blue-600 py-8 text-3xl font-black text-white shadow-xl transition-all hover:from-blue-600 hover:to-blue-700 hover:shadow-2xl transform hover:scale-[1.02] focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-blue-500/30"
            >
              입력완료
            </button>
          </div>
      </form>
    </div>
  );
};

export default ProjectInfoForm;
