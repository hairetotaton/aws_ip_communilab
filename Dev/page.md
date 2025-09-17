app.tsx
------------------

import React, { useState, useRef, useEffect } from 'react';
import { ChevronDownIcon, CloseIcon, CheckIcon, CalendarIcon } from './components/icons';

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
                className="peer appearance-none h-5 w-5 bg-white rounded-full border border-gray-400 checked:border-blue-600 focus:outline-none transition-colors"
            />
            <div className="absolute w-2.5 h-2.5 left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-blue-600 hidden peer-checked:block"></div>
        </div>
        <label htmlFor={id} className="text-sm text-zinc-600">{label}</label>
    </div>
);


export default function App() {
  const [selectedIndustries, setSelectedIndustries] = useState(['IT/기술/통신']);
  const [isEventTypeOpen, setIsEventTypeOpen] = useState(false);
  const [isIndustryOpen, setIsIndustryOpen] = useState(false);
  const [isStandbyTimeOpen, setIsStandbyTimeOpen] = useState(false);
  const [isPriorityOpen, setIsPriorityOpen] = useState(false);

  const [selectedEventType, setSelectedEventType] = useState('(선택)');
  const [selectedStandbyTime, setSelectedStandbyTime] = useState('(선택)');
  const [selectedPriorities, setSelectedPriorities] = useState<string[]>([]);


  const [eventDate, setEventDate] = useState('');
  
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
  const dailyWorkHours = ["4시간(반나절)", "6시간(하루)", "6시간 이상(협의)"];
  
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
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
        document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  return (
    <div className="bg-gray-50 min-h-screen flex items-center justify-center p-4 sm:p-6 lg:p-8">
      <div className="w-full max-w-6xl mx-auto bg-white border border-gray-200/80 rounded-lg p-12">
        <h1 className="text-3xl font-bold text-zinc-800 mb-10">프로젝트 정보 입력</h1>
        <div className="flex flex-col lg:flex-row gap-8">
          
          {/* Left Column */}
          <div className="flex-1 flex flex-col gap-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                <FormField label="행사 종류">
                    <div className="relative" ref={eventTypeRef}>
                        <button 
                            type="button"
                            onClick={() => setIsEventTypeOpen(!isEventTypeOpen)}
                            className="w-full bg-white border border-gray-300 rounded-md p-2.5 text-sm text-left text-zinc-500 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition flex justify-between items-center"
                        >
                            <span>{selectedEventType}</span>
                            <ChevronDownIcon />
                        </button>
                        {isEventTypeOpen && (
                            <div className="absolute z-10 w-full mt-1 bg-white border border-black/20 rounded-md shadow-lg p-2 flex flex-col gap-1">
                                {eventTypes.map((type, index) => (
                                    <div
                                        key={type}
                                        onClick={() => {
                                            setSelectedEventType(type);
                                            setIsEventTypeOpen(false);
                                        }}
                                        className={`p-2 rounded-md cursor-pointer text-sm flex items-center gap-3 transition-colors hover:bg-gray-100
                                            ${index === 0 ? 'bg-gray-200/80' : ''}
                                            ${selectedEventType === type ? 'text-[#1455FE]' : 'text-[#6B6B6B]'}
                                        `}
                                    >
                                        <div className={`w-4 h-4 border-[1.5px] rounded-sm flex-shrink-0 flex items-center justify-center
                                            ${selectedEventType === type ? 'border-[#1455FE] bg-[#1455FE]' : 'border-[#A3A3A3]'}
                                        `}>
                                            {selectedEventType === type && <CheckIcon className="w-3 h-3 text-white" />}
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
                                try { e.currentTarget.showPicker(); } catch (e) { /* Fallback for browsers that don't support showPicker() */ }
                            }}
                            onBlur={(e) => {
                                if (!e.currentTarget.value) {
                                    e.currentTarget.type = 'text';
                                }
                            }}
                            onChange={(e) => setEventDate(e.target.value)}
                            value={eventDate}
                            className="w-full bg-white border border-gray-300 rounded-md p-2.5 text-sm text-zinc-800 placeholder:text-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition pr-10"
                        />
                        <label htmlFor="event-date" className="absolute inset-y-0 right-0 flex items-center pr-3 cursor-pointer">
                           <CalendarIcon />
                        </label>
                    </div>
                </FormField>
             </div>

            <FormField label="필요 인원">
                <div className="relative">
                  <input type="text" placeholder="숫자만 입력 가능" className="w-full bg-white border border-gray-300 rounded-md p-2.5 text-sm placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition"/>
                  <span className="absolute inset-y-0 right-3 flex items-center text-sm text-zinc-500">명</span>
                </div>
            </FormField>

            <FormField label="통역종류(복수선택가능)">
                <div className="flex flex-wrap gap-x-6 gap-y-2">
                     {interpretationTypes.map((type) => <Checkbox key={type} id={`type-${type}`} label={type} name="interpretation_type" />)}
                </div>
            </FormField>
            
            <FormField label="언어(복수선택가능)">
                <div className="flex flex-col gap-3">
                    {languages.map((row, rowIndex) => (
                      <div key={rowIndex} className="flex flex-wrap gap-x-6 gap-y-2">
                          {row.map((lang) => <Checkbox key={lang} id={`lang-${lang}`} label={lang} name="language" />)}
                      </div>
                    ))}
                </div>
            </FormField>

            <FormField label="산업분야(최대 3개 선택가능)">
                <div className="relative" ref={industryRef}>
                    <button
                        type="button"
                        onClick={() => setIsIndustryOpen(!isIndustryOpen)}
                        className="w-full bg-white border border-gray-300 rounded-md p-2.5 text-sm text-left text-zinc-500 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition flex justify-between items-center"
                    >
                        <span>(선택)</span>
                        <ChevronDownIcon />
                    </button>
                    {isIndustryOpen && (
                        <div className="absolute z-10 w-auto mt-1 bg-white border border-black/20 rounded-md shadow-lg p-2 flex gap-4">
                            {industryColumns.map((column, colIndex) => (
                                <div key={colIndex} className="flex flex-col gap-1">
                                    {column.map((industry, index) => {
                                        const isSelected = selectedIndustries.includes(industry);
                                        return (
                                            <div
                                                key={industry}
                                                onClick={() => handleIndustrySelect(industry)}
                                                className={`p-2 rounded-md cursor-pointer text-sm flex items-center gap-3 transition-colors hover:bg-gray-100 whitespace-nowrap
                                                    ${index === 0 && colIndex === 0 ? 'bg-gray-200/80' : ''}
                                                    ${isSelected ? 'text-[#1455FE]' : 'text-[#6B6B6B]'}
                                                `}
                                            >
                                                <div className={`w-3.5 h-3.5 border-[1.5px] rounded-sm flex-shrink-0 flex items-center justify-center
                                                    ${isSelected ? 'border-[#1455FE] bg-[#1455FE]' : 'border-[#A3A3A3]'}
                                                `}>
                                                    {isSelected && <CheckIcon className="w-2.5 h-2.5 text-white" />}
                                                </div>
                                                <span>{industry}</span>
                                            </div>
                                        );
                                    })}
                                </div>
                            ))}
                        </div>
                    )}
                </div>
                {selectedIndustries.length > 0 && (
                  <div className="flex flex-wrap gap-2 mt-2">
                    {selectedIndustries.map(industry => (
                      <div key={industry} className="bg-blue-100/60 text-blue-800 text-sm font-medium px-3 py-1.5 rounded-md flex items-center gap-2">
                        <span>{industry}</span>
                        <button onClick={() => removeIndustry(industry)} className="text-blue-800 hover:text-blue-900">
                          <CloseIcon className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
            </FormField>
          </div>
          
          {/* Divider */}
          <div className="hidden lg:block w-px bg-gray-200 mx-4"></div>

          {/* Right Column */}
          <div className="flex-1 flex flex-col gap-6">
            <FormField label="필요 경력">
                <div className="flex flex-wrap gap-x-6 gap-y-2">
                    {experienceLevels.map((level) => <RadioButton key={level} id={`exp-${level}`} label={level} name="experience" />)}
                </div>
            </FormField>
            
            <FormField label="일별 통역 근무 시간">
                <div className="flex flex-wrap gap-x-6 gap-y-2">
                    {dailyWorkHours.map((time) => <RadioButton key={time} id={`time-${time}`} label={time} name="daily_work_hours" />)}
                </div>
            </FormField>

            <FormField label="사전 대기 시간">
                <div className="relative" ref={standbyTimeRef}>
                    <button 
                        type="button"
                        onClick={() => setIsStandbyTimeOpen(!isStandbyTimeOpen)}
                        className="w-full bg-white border border-gray-300 rounded-md p-2.5 text-sm text-left text-zinc-500 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition flex justify-between items-center"
                    >
                        <span>{selectedStandbyTime}</span>
                        <ChevronDownIcon />
                    </button>
                    {isStandbyTimeOpen && (
                        <div className="absolute z-10 w-full mt-1 bg-white border border-black/20 rounded-md shadow-lg p-2 flex flex-col gap-1">
                            {standbyTimes.map((time, index) => (
                                <div
                                    key={time}
                                    onClick={() => {
                                        setSelectedStandbyTime(time);
                                        setIsStandbyTimeOpen(false);
                                    }}
                                    className={`p-2 rounded-md cursor-pointer text-sm flex items-center gap-3 transition-colors hover:bg-gray-100
                                        ${index === 0 ? 'bg-gray-200/80' : ''}
                                        ${selectedStandbyTime === time ? 'text-[#1455FE]' : 'text-[#6B6B6B]'}
                                    `}
                                >
                                    <div className={`w-3.5 h-3.5 border-[1.5px] rounded-sm flex-shrink-0 flex items-center justify-center
                                        ${selectedStandbyTime === time ? 'border-[#1455FE] bg-[#1455FE]' : 'border-[#A3A3A3]'}
                                    `}>
                                         {selectedStandbyTime === time && <CheckIcon className="w-2.5 h-2.5 text-white" />}
                                    </div>
                                    <span>{time}</span>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            </FormField>

            <FormField label="평가항목 우선순위">
                 <div className="relative" ref={priorityRef}>
                    <button
                        type="button"
                        onClick={() => setIsPriorityOpen(!isPriorityOpen)}
                        className="w-full bg-white border border-gray-300 rounded-md p-2.5 text-sm text-left text-zinc-500 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition flex justify-between items-center"
                    >
                        <span>(선택) 순위에 따라 순서대로 선택해 주세요.</span>
                        <ChevronDownIcon />
                    </button>
                    {isPriorityOpen && (
                        <div className="absolute z-10 w-full mt-1 bg-white border border-black/20 rounded-md shadow-lg p-2 flex flex-col gap-1">
                            {priorities.map((priority, index) => {
                                const isSelected = selectedPriorities.includes(priority);
                                return (
                                    <div
                                        key={priority}
                                        onClick={() => handlePrioritySelect(priority)}
                                        className={`p-2 rounded-md cursor-pointer text-xs flex items-center gap-3 transition-colors hover:bg-gray-100
                                            ${index === 0 ? 'bg-gray-200/80' : ''}
                                            ${isSelected ? 'text-[#1455FE]' : 'text-[#6B6B6B]'}
                                        `}
                                    >
                                        <div className={`w-3.5 h-3.5 border-[1.5px] rounded-sm flex-shrink-0 flex items-center justify-center
                                            ${isSelected ? 'border-[#1455FE] bg-[#1455FE]' : 'border-[#A3A3A3]'}
                                        `}>
                                            {isSelected && <CheckIcon className="w-2.5 h-2.5 text-white" />}
                                        </div>
                                        <span>{priority}</span>
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>
                {selectedPriorities.length > 0 && (
                  <div className="flex flex-col gap-2 mt-2">
                    {selectedPriorities.map((priority, index) => (
                      <div key={priority} className="bg-gray-100 text-zinc-800 text-sm font-medium px-3 py-1.5 rounded-md flex items-center gap-3">
                        <span className="bg-blue-600 text-white rounded-full w-5 h-5 flex items-center justify-center text-xs font-bold">{index + 1}</span>
                        <span className="flex-1 text-xs">{priority}</span>
                        <button onClick={() => removePriority(priority)} className="text-gray-500 hover:text-gray-700">
                          <CloseIcon className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
            </FormField>

            <FormField label="기타 요청사항">
                <textarea rows={5} placeholder="다른 요청 사항이 있는 경우 자유롭게 입력해 주세요." className="w-full bg-white border border-gray-300 rounded-lg p-2.5 text-sm placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition resize-none"></textarea>
            </FormField>
            
            <div className="mt-auto pt-4">
              <button className="w-full bg-[#E7EDFF] text-[#1455FE] border-2 border-[#5080FF] font-semibold rounded-lg py-2.5 text-center hover:bg-indigo-200/80 transition duration-200">
                입력완료
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}





-----------------------

icons.tsx


-------------
import React from 'react';

export const ChevronDownIcon: React.FC = () => (
  <svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M5 7.5L10 12.5L15 7.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
);

export const CalendarIcon: React.FC = () => (
    <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-zinc-400">
        <rect width="18" height="18" x="3" y="4" rx="2" ry="2"></rect>
        <line x1="16" x2="16" y1="2" y2="6"></line>
        <line x1="8" x2="8" y1="2" y2="6"></line>
        <line x1="3" x2="21" y1="10" y2="10"></line>
    </svg>
);

export const CloseIcon: React.FC<{className?: string}> = ({ className }) => (
    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" className={className}>
        <line x1="18" y1="6" x2="6" y2="18"></line>
        <line x1="6" y1="6" x2="18" y2="18"></line>
    </svg>
);

export const CheckIcon: React.FC<{className?: string}> = ({ className }) => (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" className={className}>
        <polyline points="20 6 9 17 4 12" />
    </svg>
);



--------------

index.tsx

---------------

import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';

const rootElement = document.getElementById('root');
if (!rootElement) {
  throw new Error("Could not find root element to mount to");
}

const root = ReactDOM.createRoot(rootElement);
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);



--------------
