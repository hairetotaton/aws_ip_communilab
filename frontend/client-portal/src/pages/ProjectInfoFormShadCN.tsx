import React, { useState } from 'react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Checkbox } from '../components/ui/checkbox';
import { RadioGroup, RadioGroupItem } from '../components/ui/radio-group';
import { Textarea } from '../components/ui/textarea';
import { CalendarIcon, X } from 'lucide-react';
import { cn } from '../lib/utils';

interface ProjectInfoFormProps {
  clientId?: string;
  onSubmit?: (data: any) => void;
}

const ProjectInfoForm: React.FC<ProjectInfoFormProps> = ({ clientId, onSubmit }) => {
  const [selectedIndustries, setSelectedIndustries] = useState<string[]>(['IT/기술/통신']);
  const [selectedEventType, setSelectedEventType] = useState('');
  const [selectedStandbyTime, setSelectedStandbyTime] = useState('');
  const [selectedPriorities, setSelectedPriorities] = useState<string[]>([]);
  const [eventDate, setEventDate] = useState('');
  const [requiredPeople, setRequiredPeople] = useState('');
  const [additionalRequests, setAdditionalRequests] = useState('');
  const [interpretationTypes, setInterpretationTypes] = useState<string[]>([]);
  const [languages, setLanguages] = useState<string[]>([]);
  const [experienceLevel, setExperienceLevel] = useState('');
  const [dailyWorkHours, setDailyWorkHours] = useState('');

  const eventTypes = [
    '국제회의', '수출입 상담회', '기자 간담회', '온라인 세미나(웨비나)',
    '비즈니스 미팅', '수행 통역', '팸투어', '리에종'
  ];

  const interpretationTypesList = ['순차통역', '동시통역', '위스퍼링'];

  const languagesList = [
    ['영어', '중국어', '대만어', '일본어', '스페인어'],
    ['러시아어', '베트남어', '아랍어', '독일어', '프랑스어']
  ];

  const experienceLevels = ['2년 이하', '3~5년', '5년~10년', '10년 이상'];
  const dailyWorkHoursList = ['4시간(반나절)', '6시간(하루)', '6시간 이상(협의)'];

  const industries = [
    'IT/기술/통신', '노동/노무/인사/HR', '법률/규제/행정', '조선/해양/물류',
    '금융/경제/보험/회계/세무', 'IPO/IR/투자자관계/증권상장', '에너지/자원/환경/기후',
    '반도체/디스플레이/전자', '블록체인/가상자산/핀테크', '의료/제약/보건/바이오',
    '식품/농업/F&B', '소비재/유통/리테일/마케팅', '건설/건축/인프라',
    '국방/안보/방위산업/무기', '자동차/모빌리티/항공우주', '외교/정치/국제관계/북한',
    '배터리/전기화학/소재', '문화/엔터/미디어/스포츠'
  ];

  const standbyTimes = [
    '30분 전(기본)', '1시간 전', '1시간 30분 전', '2시간 전', '2시간 이상(협의)'
  ];

  const priorities = [
    '전문성(Expertise) : 주제 지식 및 전문 용어 이해도',
    '정확성(Accuracy) : 의미 전달 충실도, 발화 명료성',
    '경력(Experience) : 주요 프로젝트 수행 경험',
    '신뢰성(Reliability) : 협업 태도, 일정 준수 능력',
    '타깃업계평가(Target Industry Fit) : 동종업계 이전 클라이언트의 피드백',
  ];

  const handleInterpretationTypeChange = (type: string, checked: boolean) => {
    if (checked) {
      setInterpretationTypes([...interpretationTypes, type]);
    } else {
      setInterpretationTypes(interpretationTypes.filter(t => t !== type));
    }
  };

  const handleLanguageChange = (language: string, checked: boolean) => {
    if (checked) {
      setLanguages([...languages, language]);
    } else {
      setLanguages(languages.filter(l => l !== language));
    }
  };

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
      setSelectedPriorities(selectedPriorities.filter(p => p !== priority));
    }
  };

  const removePriority = (priorityToRemove: string) => {
    setSelectedPriorities(selectedPriorities.filter(p => p !== priorityToRemove));
  };

  const removeIndustry = (industryToRemove: string) => {
    setSelectedIndustries(selectedIndustries.filter(industry => industry !== industryToRemove));
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const projectData = {
      clientId,
      eventType: selectedEventType,
      eventDate,
      requiredPeople: parseInt(requiredPeople) || 0,
      interpretationTypes,
      languages,
      industries: selectedIndustries,
      experienceLevel,
      dailyWorkHours,
      standbyTime: selectedStandbyTime,
      priorities: selectedPriorities,
      additionalRequests
    };

    if (onSubmit) {
      onSubmit(projectData);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center p-4">
      <div className="w-full max-w-6xl mx-auto">
        <div className="bg-white rounded-2xl shadow-2xl border border-slate-200/60 backdrop-blur-sm">
          <div className="p-8 border-b border-slate-200/80">
            <h1 className="text-4xl font-bold text-slate-900 text-center tracking-tight">
              프로젝트 정보 입력
            </h1>
            <p className="text-slate-600 text-center mt-2">
              통역 서비스 요청을 위한 상세 정보를 입력해주세요
            </p>
          </div>

          <form onSubmit={handleFormSubmit} className="p-8 space-y-8">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Row 1 */}
              <div className="space-y-6">
                <div className="space-y-2">
                  <Label htmlFor="event-type" className="text-base font-semibold text-slate-700">
                    행사 종류 *
                  </Label>
                  <Select value={selectedEventType} onValueChange={setSelectedEventType}>
                    <SelectTrigger className="h-12 text-base">
                      <SelectValue placeholder="행사 종류를 선택해주세요" />
                    </SelectTrigger>
                    <SelectContent>
                      {eventTypes.map((type) => (
                        <SelectItem key={type} value={type} className="text-base py-3">
                          {type}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="event-date" className="text-base font-semibold text-slate-700">
                    행사 날짜 *
                  </Label>
                  <div className="relative">
                    <Input
                      id="event-date"
                      type="date"
                      value={eventDate}
                      onChange={(e) => setEventDate(e.target.value)}
                      className="h-12 text-base pr-12"
                    />
                    <CalendarIcon className="absolute right-3 top-3 h-6 w-6 text-slate-400" />
                  </div>
                </div>
              </div>

              <div className="space-y-2">
                <Label className="text-base font-semibold text-slate-700">
                  필요 경력 *
                </Label>
                <RadioGroup value={experienceLevel} onValueChange={setExperienceLevel} className="grid grid-cols-2 gap-4">
                  {experienceLevels.map((level) => (
                    <div key={level} className="flex items-center space-x-3">
                      <RadioGroupItem value={level} id={`exp-${level}`} />
                      <Label htmlFor={`exp-${level}`} className="text-sm font-medium cursor-pointer">
                        {level}
                      </Label>
                    </div>
                  ))}
                </RadioGroup>
              </div>

              {/* Row 2 */}
              <div className="space-y-2">
                <Label htmlFor="required-people" className="text-base font-semibold text-slate-700">
                  필요 인원 *
                </Label>
                <div className="relative">
                  <Input
                    id="required-people"
                    type="number"
                    placeholder="필요한 통역사 수"
                    value={requiredPeople}
                    onChange={(e) => setRequiredPeople(e.target.value)}
                    className="h-12 text-base pr-12"
                    min="1"
                  />
                  <span className="absolute right-3 top-3 text-slate-500 font-medium">명</span>
                </div>
              </div>

              <div className="space-y-2">
                <Label className="text-base font-semibold text-slate-700">
                  일별 통역 근무 시간 *
                </Label>
                <RadioGroup value={dailyWorkHours} onValueChange={setDailyWorkHours} className="space-y-3">
                  {dailyWorkHoursList.map((time) => (
                    <div key={time} className="flex items-center space-x-3">
                      <RadioGroupItem value={time} id={`time-${time}`} />
                      <Label htmlFor={`time-${time}`} className="text-sm font-medium cursor-pointer">
                        {time}
                      </Label>
                    </div>
                  ))}
                </RadioGroup>
              </div>

              {/* Row 3 */}
              <div className="space-y-4">
                <Label className="text-base font-semibold text-slate-700">
                  통역종류 (복수선택가능) *
                </Label>
                <div className="space-y-3">
                  {interpretationTypesList.map((type) => (
                    <div key={type} className="flex items-center space-x-3">
                      <Checkbox
                        id={`interpretation-${type}`}
                        checked={interpretationTypes.includes(type)}
                        onCheckedChange={(checked) => handleInterpretationTypeChange(type, checked as boolean)}
                      />
                      <Label htmlFor={`interpretation-${type}`} className="text-sm font-medium cursor-pointer">
                        {type}
                      </Label>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-2">
                <Label className="text-base font-semibold text-slate-700">
                  사전 대기 시간
                </Label>
                <Select value={selectedStandbyTime} onValueChange={setSelectedStandbyTime}>
                  <SelectTrigger className="h-12 text-base">
                    <SelectValue placeholder="대기 시간을 선택해주세요" />
                  </SelectTrigger>
                  <SelectContent>
                    {standbyTimes.map((time) => (
                      <SelectItem key={time} value={time} className="text-base py-3">
                        {time}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Row 4 */}
              <div className="space-y-4">
                <Label className="text-base font-semibold text-slate-700">
                  언어 (복수선택가능) *
                </Label>
                <div className="space-y-4">
                  {languagesList.map((row, rowIndex) => (
                    <div key={rowIndex} className="grid grid-cols-2 gap-3">
                      {row.map((lang) => (
                        <div key={lang} className="flex items-center space-x-3">
                          <Checkbox
                            id={`lang-${lang}`}
                            checked={languages.includes(lang)}
                            onCheckedChange={(checked) => handleLanguageChange(lang, checked as boolean)}
                          />
                          <Label htmlFor={`lang-${lang}`} className="text-sm font-medium cursor-pointer">
                            {lang}
                          </Label>
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-4">
                <Label className="text-base font-semibold text-slate-700">
                  평가항목 우선순위
                </Label>
                <Select onValueChange={handlePrioritySelect}>
                  <SelectTrigger className="h-12 text-base">
                    <SelectValue placeholder="순위에 따라 순서대로 선택해 주세요" />
                  </SelectTrigger>
                  <SelectContent>
                    {priorities.map((priority) => (
                      <SelectItem
                        key={priority}
                        value={priority}
                        className="text-sm py-3"
                        disabled={selectedPriorities.includes(priority)}
                      >
                        {priority}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                {selectedPriorities.length > 0 && (
                  <div className="space-y-3 mt-4">
                    {selectedPriorities.map((priority, index) => (
                      <div key={priority} className="flex items-center gap-3 p-4 bg-slate-50 rounded-lg border border-slate-200">
                        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-sm font-bold text-primary-foreground">
                          {index + 1}
                        </span>
                        <span className="flex-1 text-sm text-slate-700">{priority}</span>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => removePriority(priority)}
                          className="h-8 w-8 p-0 text-slate-400 hover:text-slate-600"
                        >
                          <X className="h-4 w-4" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Row 5 */}
              <div className="space-y-4">
                <Label className="text-base font-semibold text-slate-700">
                  산업분야 (최대 3개 선택가능)
                </Label>
                <Select onValueChange={handleIndustrySelect}>
                  <SelectTrigger className="h-12 text-base">
                    <SelectValue placeholder="산업분야를 선택해주세요" />
                  </SelectTrigger>
                  <SelectContent className="max-h-60">
                    {industries.map((industry) => (
                      <SelectItem
                        key={industry}
                        value={industry}
                        className="text-sm py-3"
                        disabled={selectedIndustries.includes(industry) || selectedIndustries.length >= 3}
                      >
                        {industry}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                {selectedIndustries.length > 0 && (
                  <div className="flex flex-wrap gap-2 mt-4">
                    {selectedIndustries.map((industry) => (
                      <div key={industry} className="flex items-center gap-2 px-3 py-2 bg-primary/10 text-primary rounded-lg border border-primary/20">
                        <span className="text-sm font-medium">{industry}</span>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => removeIndustry(industry)}
                          className="h-5 w-5 p-0 text-primary hover:text-primary/80"
                        >
                          <X className="h-3 w-3" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="additional-requests" className="text-base font-semibold text-slate-700">
                  기타 요청사항
                </Label>
                <Textarea
                  id="additional-requests"
                  placeholder="다른 요청 사항이 있는 경우 자유롭게 입력해 주세요."
                  value={additionalRequests}
                  onChange={(e) => setAdditionalRequests(e.target.value)}
                  className="min-h-[120px] text-base resize-none"
                />
              </div>
            </div>

            <div className="pt-6 border-t border-slate-200">
              <Button
                type="submit"
                className="w-full h-14 text-lg font-semibold bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 shadow-lg"
              >
                입력완료
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

export default ProjectInfoForm;