import React, { useState, useRef, useEffect, forwardRef } from 'react';
import axios from '../config/axios-config';
import { ChevronDownIcon, CloseIcon, CheckIcon, CalendarIcon } from '../components/Icons';
import ReactDatePicker from 'react-datepicker';
import { format } from 'date-fns';
import 'react-datepicker/dist/react-datepicker.css';

interface FormFieldProps {
  label: string;
  children: React.ReactNode;
  className?: string;
}

const FormField: React.FC<FormFieldProps> = ({ label, children, className = '' }) => (
  <div className={`flex flex-col w-full ${className}`}>
    <label className="font-medium text-xl text-zinc-700 mb-5">
      {label}
    </label>
    {children}
  </div>
);

interface CheckboxProps {
  id: string;
  label: string;
  name: string;
  checked?: boolean;
  onChange?: (checked: boolean) => void;
}

const Checkbox: React.FC<CheckboxProps> = ({ id, label, name, checked = false, onChange }) => (
    <div className="flex items-center gap-2">
        <div className="relative flex items-center">
            <input
                type="checkbox"
                id={id}
                name={name}
                checked={checked}
                onChange={(event) => onChange?.(event.target.checked)}
                className="peer appearance-none h-7 w-7 bg-white rounded border border-gray-400 checked:bg-blue-600 checked:border-blue-600 focus:outline-none transition-colors"
            />
            <svg
                className="absolute w-5 h-5 left-1 top-1 text-white pointer-events-none hidden peer-checked:block"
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
        <label htmlFor={id} className="text-lg text-zinc-600 whitespace-nowrap">{label}</label>
    </div>
);


interface RadioProps {
    id: string;
    label: string;
    name: string;
    value?: string;
    checked?: boolean;
    onChange?: () => void;
}

const RadioButton: React.FC<RadioProps> = ({ id, label, name, value, checked = false, onChange }) => (
    <div className="flex items-center gap-2">
        <div className="relative flex items-center">
            <input
                type="radio"
                id={id}
                name={name}
                value={value || label}
                checked={checked}
                onChange={onChange}
                className="peer appearance-none h-7 w-7 bg-white rounded-full border border-gray-400 checked:border-blue-600 focus:outline-none transition-colors"
            />
            <div className="absolute w-3.5 h-3.5 left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-blue-600 hidden peer-checked:block"></div>
        </div>
        <label htmlFor={id} className="text-lg text-zinc-600 whitespace-nowrap">{label}</label>
    </div>
);

interface ProjectInfoFormProps {
  clientId?: string;
  onSubmit?: (data: any) => void;
  onGenerating?: () => void;
  onError?: () => void;
}

const ProjectInfoForm: React.FC<ProjectInfoFormProps> = ({ clientId, onSubmit, onGenerating, onError }) => {
  const [selectedIndustries, setSelectedIndustries] = useState(['IT/기술/통신']);
  const [isEventTypeOpen, setIsEventTypeOpen] = useState(false);
  const [isIndustryOpen, setIsIndustryOpen] = useState(false);
  const [isStandbyTimeOpen, setIsStandbyTimeOpen] = useState(false);
  const [isPriorityOpen, setIsPriorityOpen] = useState(false);

  const [selectedEventType, setSelectedEventType] = useState('(선택)');
  const [selectedStandbyTime, setSelectedStandbyTime] = useState('(선택)');
  const [eventName, setEventName] = useState('');
  const [selectedPriorities, setSelectedPriorities] = useState<string[]>([]);
  const [selectedInterpretationTypes, setSelectedInterpretationTypes] = useState<string[]>([]);
  const [selectedLanguages, setSelectedLanguages] = useState<string[]>([]);
  const [selectedExperienceLevel, setSelectedExperienceLevel] = useState('');
  const [selectedDailyWorkHours, setSelectedDailyWorkHours] = useState('');
  const [requiredPeople, setRequiredPeople] = useState('');
  const [additionalRequests, setAdditionalRequests] = useState('');

  const [eventDate, setEventDate] = useState<Date | null>(null);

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
  const totalPriorities = priorities.length;

  const baseControlClasses = 'w-full bg-white border border-gray-300 rounded-lg p-4 text-lg text-zinc-800 placeholder:text-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition';
  const dropdownTriggerClasses = 'w-full bg-white border border-gray-300 rounded-lg p-4 text-lg text-left text-zinc-500 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition flex justify-between items-center';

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

  const handleInterpretationTypeChange = (type: string, checked: boolean) => {
    setSelectedInterpretationTypes((prev) => {
      if (checked) {
        return prev.includes(type) ? prev : [...prev, type];
      }
      return prev.filter((item) => item !== type);
    });
  };

  const handleLanguageChange = (language: string, checked: boolean) => {
    setSelectedLanguages((prev) => {
      if (checked) {
        return prev.includes(language) ? prev : [...prev, language];
      }
      return prev.filter((item) => item !== language);
    });
  };

  const handleExperienceLevelChange = (level: string) => {
    setSelectedExperienceLevel(level === selectedExperienceLevel ? '' : level);
  };

  const handleDailyWorkHoursChange = (hours: string) => {
    setSelectedDailyWorkHours(hours === selectedDailyWorkHours ? '' : hours);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!clientId) {
      console.warn('clientId가 설정되지 않아 프로젝트 정보를 전송할 수 없습니다.');
      return;
    }

    // Basic validation before sending to backend
    if (selectedEventType === '(선택)') {
        alert('행사 종류를 선택해주세요.');
        return;
    }
    if (selectedLanguages.length === 0) {
        alert('언어를 선택해주세요.');
        return;
    }
    if (selectedIndustries.length === 0) {
        alert('산업 분야를 선택해주세요.');
        return;
    }
    if (!requiredPeople || parseInt(requiredPeople, 10) <= 0) {
        alert('필요 인원 수를 정확히 입력해주세요.');
        return;
    }
    if (selectedPriorities.length !== totalPriorities) {
        alert('평가항목은 5개 모두 선택해 주세요. 선택 순서가 우선순위로 반영됩니다.');
        return;
    }
    if (!additionalRequests) {
        alert('기타 요청사항(프로젝트 상세 설명)을 입력해주세요.');
        return;
    }

    const projectRequestPayload = {
      clientId,
      eventType: selectedEventType,
      eventName: eventName || undefined,
      eventDate: eventDate ? format(eventDate, 'yyyy-MM-dd') : undefined,
      requiredPeople: requiredPeople ? parseInt(requiredPeople, 10) : undefined,
      interpretationTypes: selectedInterpretationTypes,
      languages: selectedLanguages, // Send as array, backend will handle
      industries: selectedIndustries, // Send as array, backend will handle
      experienceLevel: selectedExperienceLevel || undefined,
      dailyWorkHours: selectedDailyWorkHours || undefined,
      standbyTime: selectedStandbyTime !== '(선택)' ? selectedStandbyTime : undefined,
      priorities: selectedPriorities,
      additionalRequests: additionalRequests || undefined
    };

    const pollRecommendationResult = async (jobId: string) => {
      const maxAttempts = 120; // 120 * 2s = 240s 최대 대기
      const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

      for (let attempt = 0; attempt < maxAttempts; attempt++) {
        try {
          const statusResponse = await axios.get(`/recommendations/${jobId}`);
          const jobStatus = statusResponse?.data?.status;

          if (jobStatus === 'completed') {
            return statusResponse.data;
          }

          if (jobStatus === 'failed') {
            const message = statusResponse?.data?.message || '추천 보고서 생성에 실패했습니다.';
            throw new Error(message);
          }

          // 아직 생성 중
          await delay(2000);
        } catch (error) {
          console.error('추천 보고서 상태 확인 오류:', error);
          if (axios.isAxiosError(error) && error.response?.status && error.response.status >= 400) {
            throw error;
          }
          if (!axios.isAxiosError(error)) {
            throw error as Error;
          }
          await delay(2000);
        }
      }

      throw new Error('추천 보고서 생성이 예상보다 오래 걸리고 있습니다. 잠시 후 다시 시도해주세요.');
    };

    try {
      onGenerating?.();

      const projectRequestResponse = await axios.post('/project-requests', projectRequestPayload);

      if (!projectRequestResponse?.data?.success) {
        console.error('Project request submission failed:', projectRequestResponse?.data);
        alert(projectRequestResponse?.data?.message || '프로젝트 정보를 저장하지 못했습니다. 다시 시도해주세요.');
        onError?.();
        return;
      }

      const projectRequestId = projectRequestResponse.data?.data?.id;

      const recommendationPayload = {
        ...projectRequestPayload,
        projectRequestId
      };

      const recommendationResponse = await axios.post('/recommendations', recommendationPayload, {
        headers: {
          'Content-Type': 'application/json'
        }
      });

      let recommendationHtml: string | null = null;

      if (typeof recommendationResponse?.data === 'string') {
        recommendationHtml = recommendationResponse.data;
      } else {
        const jobId = recommendationResponse?.data?.jobId;
        if (!jobId) {
          console.error('추천 보고서 작업 ID가 응답에 없습니다:', recommendationResponse?.data);
          alert('추천 보고서 생성 요청이 정상적으로 처리되지 않았습니다.');
          onError?.();
          return;
        }

        const jobResult = await pollRecommendationResult(jobId);
        recommendationHtml = jobResult?.html;
      }

      if (!recommendationHtml || typeof recommendationHtml !== 'string') {
        alert('추천 보고서 생성에 실패했습니다.');
        console.error('Failed to generate report: empty HTML response');
        onError?.();
        return;
      }

      onSubmit?.({
        projectInput: projectRequestPayload,
        projectRequest: projectRequestResponse.data?.data,
        recommendationHtml
      });
    } catch (error) {
      console.error('Error submitting form:', error);
      if (axios.isAxiosError(error)) {
        alert(error.response?.data?.message || error.message || '오류가 발생했습니다. 콘솔을 확인해주세요.');
      } else {
        alert((error as Error).message || '오류가 발생했습니다. 콘솔을 확인해주세요.');
      }
      onError?.();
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
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
        document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  return (
    <section className="min-h-screen flex items-center justify-center py-10 sm:py-12 lg:py-16">
      <div className="w-full max-w-[125rem] mx-auto bg-white border border-gray-200/80 rounded-2xl !p-24 md:!p-32 lg:!p-36 shadow-md">
        <h1 className="text-3xl font-bold text-zinc-800 !mb-8 text-left">프로젝트 정보 입력</h1>
        <form onSubmit={handleSubmit} className="flex flex-col lg:flex-row gap-20">

          {/* Left Column */}
          <div className="flex-1 flex flex-col gap-9 mr-10">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-9">
                <FormField label="행사 종류" className="min-w-0">
                    <div className="relative w-full" ref={eventTypeRef}>
                        <button
                            type="button"
                            onClick={() => setIsEventTypeOpen(!isEventTypeOpen)}
                            className={dropdownTriggerClasses}
                        >
                            <span className={selectedEventType === '(선택)' ? 'text-slate-400' : 'text-slate-700'}>{selectedEventType}</span>
                            <ChevronDownIcon className="h-6 w-6 text-slate-400" />
                        </button>
                        {isEventTypeOpen && (
                            <div className="absolute z-10 w-full mt-1 bg-white border border-black/20 rounded-lg shadow-lg p-3 flex flex-col gap-2">
                                {eventTypes.map((type, index) => (
                                    <div
                                        key={type}
                                        onClick={() => {
                                            setSelectedEventType(type);
                                            setIsEventTypeOpen(false);
                                        }}
                                        className={`p-3 rounded-lg cursor-pointer text-lg flex items-center gap-4 transition-colors hover:bg-gray-100
                                ${selectedEventType === type ? 'text-[#1455FE]' : 'text-[#6B6B6B]'}
                            `}
                                    >
                                        <div className={`w-5 h-5 border-[1.5px] rounded-sm flex-shrink-0 flex items-center justify-center
                                            ${selectedEventType === type ? 'border-[#1455FE] bg-[#1455FE]' : 'border-[#A3A3A3]'}
                                        `}>
                                            {selectedEventType === type && <CheckIcon className="h-4 w-4" />}
                                        </div>
                                        <span>{type}</span>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                </FormField>
                <FormField label="행사 날짜" className="min-w-0">
                    <div className="relative z-10 w-full">
                        <ReactDatePicker
                            id="event-date"
                            selected={eventDate}
                            onChange={(date) => setEventDate(date)}
                            dateFormat="yyyy/MM/dd"
                            placeholderText="YY/MM/DD"
                            className={`${baseControlClasses} pr-12`}
                            wrapperClassName="block w-full"
                            popperClassName="react-datepicker-popper"
                            autoComplete="off"
                            isClearable
                        />
                        <span className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-4 text-slate-400">
                           <CalendarIcon className="h-6 w-6" />
                        </span>
                    </div>
                </FormField>
             </div>

            <div className="grid grid-cols-1 sm:grid-cols-[3fr_1fr] gap-8">
              <FormField label="행사명">
                <input
                  type="text"
                  placeholder="예: CommuniLab Tech Forum"
                  value={eventName}
                  onChange={(event) => setEventName(event.target.value)}
                  className={baseControlClasses}
                />
              </FormField>
              <FormField label="필요 인원" className="sm:mt-auto">
                <div className="relative">
                  <input
                    type="text"
                    placeholder="숫자만 입력"
                    value={requiredPeople}
                    onChange={(event) => {
                      const numericValue = event.target.value.replace(/[^0-9]/g, '');
                      setRequiredPeople(numericValue);
                    }}
                    className={`${baseControlClasses}`}
                  />
                  <span className="absolute inset-y-0 right-4 flex items-center text-lg text-zinc-500">명</span>
                </div>
              </FormField>
            </div>

            <FormField label="통역종류(복수선택가능)">
                <div className="flex flex-wrap gap-x-10 gap-y-4">
                     {interpretationTypes.map((type) => (
                       <Checkbox
                         key={type}
                         id={`type-${type}`}
                         label={type}
                         name="interpretation_type"
                         checked={selectedInterpretationTypes.includes(type)}
                         onChange={(checked) => handleInterpretationTypeChange(type, checked)}
                       />
                     ))}
                </div>
            </FormField>

            <FormField label="언어(복수선택가능)">
                <div className="flex flex-col gap-3">
                    {languages.map((row, rowIndex) => (
                      <div key={rowIndex} className="grid grid-cols-5 gap-x-10 gap-y-4">
                          {row.map((lang) => (
                            <Checkbox
                              key={lang}
                              id={`lang-${lang}`}
                              label={lang}
                              name="language"
                              checked={selectedLanguages.includes(lang)}
                              onChange={(checked) => handleLanguageChange(lang, checked)}
                            />
                          ))}
                      </div>
                    ))}
                </div>
            </FormField>

            <FormField label="산업분야(최대 3개 선택가능)">
                <div className="relative w-full" ref={industryRef}>
                    <button
                        type="button"
                        onClick={() => setIsIndustryOpen(!isIndustryOpen)}
                        className={dropdownTriggerClasses}
                    >
                        <span>(선택)</span>
                        <ChevronDownIcon className="h-5 w-5 text-slate-400" />
                    </button>
                    {isIndustryOpen && (
                        <div className="absolute z-10 w-full mt-1 bg-white border border-black/20 rounded-lg shadow-lg p-3">
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 md:gap-6">
                                {industryColumns.map((column, colIndex) => (
                                    <div key={colIndex} className="grid grid-cols-1 gap-2">
                                        {column.map((industry, index) => {
                                            const isSelected = selectedIndustries.includes(industry);
                                            return (
                                                <div
                                                    key={industry}
                                                    onClick={() => handleIndustrySelect(industry)}
                                                    className={`p-3 rounded-lg cursor-pointer text-lg flex items-center gap-4 transition-colors hover:bg-gray-100 whitespace-normal
                                                        ${index === 0 && colIndex === 0 ? 'bg-gray-200/80' : ''}
                                                        ${isSelected ? 'text-[#1455FE]' : 'text-[#6B6B6B]'}
                                                    `}
                                                >
                                                    <div className={`w-5 h-5 border-[1.5px] rounded-sm flex-shrink-0 flex items-center justify-center
                                                        ${isSelected ? 'border-[#1455FE] bg-[#1455FE]' : 'border-[#A3A3A3]'}
                                                    `}>
                                                        {isSelected && <CheckIcon className="w-3 h-3 text-white" />}
                                                    </div>
                                                    <span>{industry}</span>
                                                </div>
                                            );
                                        })}
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
                {selectedIndustries.length > 0 && (
                  <div className="flex flex-wrap gap-2.5 mt-3">
                    {selectedIndustries.map(industry => (
                      <div key={industry} className="bg-blue-100/60 text-blue-800 text-base font-medium px-3 py-1.5 rounded-lg flex items-center gap-2">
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
          <div className="hidden lg:block w-px bg-gray-300"></div>

          {/* Right Column */}
          <div className="flex-1 flex flex-col gap-9 ml-10">
            <FormField label="필요 경력">
                <div className="flex flex-wrap gap-x-10 gap-y-4">
                    {experienceLevels.map((level) => (
                      <RadioButton
                        key={level}
                        id={`exp-${level}`}
                        label={level}
                        name="experience"
                        checked={selectedExperienceLevel === level}
                        onChange={() => handleExperienceLevelChange(level)}
                      />
                    ))}
                </div>
            </FormField>

            <FormField label="일별 통역 근무 시간">
                <div className="flex flex-wrap gap-x-10 gap-y-4">
                    {dailyWorkHours.map((time) => (
                      <RadioButton
                        key={time}
                        id={`time-${time}`}
                        label={time}
                        name="daily_work_hours"
                        checked={selectedDailyWorkHours === time}
                        onChange={() => handleDailyWorkHoursChange(time)}
                      />
                    ))}
                </div>
            </FormField>

            <FormField label="사전 대기 시간">
                <div className="relative" ref={standbyTimeRef}>
                    <button 
                        type="button"
                        onClick={() => setIsStandbyTimeOpen(!isStandbyTimeOpen)}
                        className={dropdownTriggerClasses}
                    >
                        <span>{selectedStandbyTime}</span>
                        <ChevronDownIcon className="h-5 w-5" />
                    </button>
                    {isStandbyTimeOpen && (
                        <div className="absolute z-10 w-full mt-1 bg-white border border-black/20 rounded-lg shadow-lg p-3 flex flex-col gap-2">
                            {standbyTimes.map((time, index) => (
                                <div
                                    key={time}
                                    onClick={() => {
                                        setSelectedStandbyTime(time);
                                        setIsStandbyTimeOpen(false);
                                    }}
                                    className={`p-3 rounded-lg cursor-pointer text-base flex items-center gap-3 transition-colors hover:bg-gray-100
                                        ${index === 0 ? 'bg-gray-200/80' : ''}
                                        ${selectedStandbyTime === time ? 'text-[#1455FE]' : 'text-[#6B6B6B]'}
                                    `}
                                >
                                    <div className={`w-4 h-4 border border-gray-300 rounded-sm flex-shrink-0 flex items-center justify-center
                                        ${selectedStandbyTime === time ? 'border-[#1455FE] bg-[#1455FE]' : 'border-[#A3A3A3]'}
                                    `}>
                                         {selectedStandbyTime === time && <CheckIcon className="w-3 h-3 text-white" />}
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
                        className={dropdownTriggerClasses}
                    >
                        <span>(선택) 순위에 따라 순서대로 선택해 주세요.</span>
                        <ChevronDownIcon className="h-5 w-5 text-slate-400" />
                    </button>
                    {isPriorityOpen && (
                        <div className="absolute z-10 w-full mt-1 bg-white border border-black/20 rounded-lg shadow-lg p-3 flex flex-col gap-2">
                            {priorities.map((priority, index) => {
                                const isSelected = selectedPriorities.includes(priority);
                                return (
                                    <div
                                        key={priority}
                                        onClick={() => handlePrioritySelect(priority)}
                                        className={`p-3 rounded-lg cursor-pointer text-lg flex items-center gap-4 transition-colors hover:bg-gray-100
                                            ${index === 0 ? 'bg-gray-200/80' : ''}
                                            ${isSelected ? 'text-[#1455FE]' : 'text-[#6B6B6B]'}
                                        `}
                                    >
                                        <div className={`w-5 h-5 border-[1.5px] rounded-sm flex-shrink-0 flex items-center justify-center
                                            ${isSelected ? 'border-[#1455FE] bg-[#1455FE]' : 'border-[#A3A3A3]'}
                                        `}>
                                            {isSelected && <CheckIcon className="w-3 h-3 text-white" />}
                                        </div>
                                        <span>{priority}</span>
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>
                {selectedPriorities.length > 0 && (
                  <div className="flex flex-col gap-2.5 mt-3">
                    {selectedPriorities.map((priority, index) => (
                      <div key={priority} className="bg-gray-100 text-zinc-800 text-base font-semibold px-3 py-1.5 rounded-lg flex items-center gap-3">
                        <span className="bg-blue-600 text-white rounded-full w-6 h-6 flex items-center justify-center text-sm font-bold">{index + 1}</span>
                        <span className="flex-1 text-sm md:text-base">{priority}</span>
                        <button onClick={() => removePriority(priority)} className="text-gray-500 hover:text-gray-700">
                          <CloseIcon className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
                <p className="text-sm text-zinc-500 mt-3">
                  평가항목은 총 {totalPriorities}개이며 모두 선택해야 합니다. 현재 {selectedPriorities.length}개 선택됨.
                </p>
            </FormField>

            <FormField label="기타 요청사항">
                <textarea
                  rows={6}
                  placeholder="다른 요청 사항이 있는 경우 자유롭게 입력해 주세요."
                  value={additionalRequests}
                  onChange={(event) => setAdditionalRequests(event.target.value)}
                  className="w-full bg-white border border-gray-300 rounded-xl p-3 text-base placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition resize-none"
                ></textarea>
            </FormField>
            
            <div className="mt-auto pt-4">
              <button
                type="submit"
                className="w-full bg-[#E7EDFF] text-[#1455FE] border-2 border-[#5080FF] font-semibold rounded-xl py-3 text-center text-base hover:bg-indigo-200/80 transition duration-200"
              >
                입력완료
              </button>
            </div>
          </div>
        </form>
      </div>
    </section>
  );
}

export default ProjectInfoForm;
