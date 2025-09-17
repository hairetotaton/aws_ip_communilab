
import React from 'react';
import InputField from './InputField';

const SignUpForm: React.FC = () => {
  return (
    <div className="flex flex-col justify-center items-center bg-white p-8 md:p-12">
      <div className="w-full max-w-md space-y-8">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">의뢰인 정보 입력</h2>
          <p className="mt-2 text-sm text-gray-600">
            최적화된 AI 추천 서비스를 받으려면 정보를 입력해 주세요.
          </p>
        </div>
        <form className="space-y-6">
          <InputField label="성함" placeholder="Name" id="name" type="text" />
          
          <div className="space-y-2">
            <label className="text-sm font-semibold text-gray-700">회사정보</label>
            <div className="space-y-4">
              <InputField placeholder="회사명" id="company-name" type="text" hideLabel={true} />
              <InputField placeholder="직함" id="job-title" type="text" hideLabel={true} />
            </div>
          </div>
          
          <div className="space-y-2">
            <label className="text-sm font-semibold text-gray-700">연락처</label>
            <div className="space-y-4">
              <InputField placeholder="Email address" id="email" type="email" hideLabel={true} />
              <InputField placeholder="휴대폰 번호 숫자만 입력" id="phone" type="tel" hideLabel={true} />
            </div>
          </div>

          <button
            type="submit"
            className="w-full flex justify-center items-center gap-2 py-3 px-4 border-2 border-indigo-400 text-indigo-600 font-semibold rounded-lg hover:bg-indigo-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 transition-colors duration-200"
          >
            계속
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z" clipRule="evenodd" />
            </svg>
          </button>
        </form>
      </div>
    </div>
  );
};

export default SignUpForm;
