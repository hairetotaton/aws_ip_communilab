import React from 'react';

export const TestFileUpload: React.FC = () => {
  return (
    <div className="p-8 bg-gradient-to-b from-purple-50 to-purple-100 min-h-screen">
      <h1 className="text-2xl font-bold mb-4">File Upload Button Test</h1>
      
      <div className="bg-white p-4 rounded-lg shadow-md max-w-md">
        <p className="mb-4">신분증을 촬영하여 업로드해주세요.</p>
        
        <button
          className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-full text-sm font-medium hover:from-blue-700 hover:to-purple-700 transition-all flex items-center gap-2"
          onClick={() => alert('File upload clicked!')}
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
          </svg>
          신분증 사진 선택
        </button>
      </div>
      
      <div className="mt-8 bg-white p-4 rounded-lg shadow-md max-w-md">
        <p className="text-sm text-gray-600">
          If you see a purple gradient button above with "신분증 사진 선택" text and an upload icon, 
          then the styling is working correctly.
        </p>
      </div>
    </div>
  );
};