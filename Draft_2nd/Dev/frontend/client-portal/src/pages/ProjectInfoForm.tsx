import React, { useState } from 'react';
import InputField from '../components/InputField';

interface ProjectInfoFormProps {
  clientId?: string;
  onSubmit?: (data: any) => void;
}

const ProjectInfoForm: React.FC<ProjectInfoFormProps> = ({ clientId, onSubmit }) => {
  const [formData, setFormData] = useState({
    projectName: '',
    projectDescription: '',
    projectBudget: '',
    projectTimeline: '',
    projectRequirements: '',
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleChange = (value: string, field: string) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    setIsSubmitting(true);
    setError(null);
    
    try {
      // API로 프로젝트 정보 전송
      const response = await fetch('/api/projects', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          ...formData,
          clientId: clientId
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || '프로젝트 등록 중 오류가 발생했습니다.');
      }

      console.log('Project registered successfully:', data);
      
      // 성공 시 상위 컴포넌트로 데이터 전달
      if (onSubmit) {
        onSubmit({
          projectId: data.data?.id,
          ...data.data
        });
      }
    } catch (err) {
      console.error('Error submitting project form:', err);
      setError(err instanceof Error ? err.message : '프로젝트 등록 중 오류가 발생했습니다.');
    } finally {
      setIsSubmitting(false);
    }
  };


  return (
    <div className="flex flex-col justify-center items-center bg-white p-8 md:p-12 min-h-screen">
      <div className="w-full max-w-2xl space-y-8">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">프로젝트 정보 입력</h2>
          <p className="mt-2 text-sm text-gray-600">
            AI 기반 최적 매칭을 위해 프로젝트 정보를 입력해 주세요.
          </p>
        </div>
        
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-600 px-4 py-3 rounded-lg">
            {error}
          </div>
        )}
        
        <form className="space-y-6" onSubmit={handleSubmit}>
          <InputField 
            label="프로젝트명" 
            placeholder="프로젝트 이름을 입력하세요" 
            id="project-name" 
            type="text" 
            value={formData.projectName} 
            onChange={(value) => handleChange(value, 'projectName')} 
          />

          <div className="space-y-2">
            <label className="text-sm font-semibold text-gray-700">프로젝트 설명</label>
            <textarea
              id="project-description"
              placeholder="프로젝트에 대한 상세한 설명을 입력하세요"
              value={formData.projectDescription}
              onChange={(e) => handleChange(e.target.value, 'projectDescription')}
              rows={4}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <InputField 
              label="예산" 
              placeholder="예: 5,000,000원" 
              id="project-budget" 
              type="text" 
              value={formData.projectBudget} 
              onChange={(value) => handleChange(value, 'projectBudget')} 
            />
            <InputField 
              label="프로젝트 기간" 
              placeholder="예: 3개월" 
              id="project-timeline" 
              type="text" 
              value={formData.projectTimeline} 
              onChange={(value) => handleChange(value, 'projectTimeline')} 
            />
          </div>

          <div className="space-y-2">
            <label className="text-sm font-semibold text-gray-700">주요 요구사항</label>
            <textarea
              id="project-requirements"
              placeholder="프로젝트의 주요 요구사항과 기술 스택을 입력하세요"
              value={formData.projectRequirements}
              onChange={(e) => handleChange(e.target.value, 'projectRequirements')}
              rows={4}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>

          <div>
            <button
              type="submit"
              disabled={isSubmitting}
              className={`w-full flex justify-center items-center gap-2 py-3 px-4 border-2 ${
                isSubmitting 
                  ? 'border-gray-300 text-gray-400 cursor-not-allowed' 
                  : 'border-indigo-400 text-indigo-600 hover:bg-indigo-50'
              } font-semibold rounded-lg focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 transition-colors duration-200`}
            >
              {isSubmitting ? '처리 중...' : '계속'}
              {!isSubmitting && (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z" clipRule="evenodd" />
                </svg>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default ProjectInfoForm;