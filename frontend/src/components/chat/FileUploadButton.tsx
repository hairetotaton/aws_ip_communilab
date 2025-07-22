import React from 'react';
import { colors, borderRadius } from '../../styles/constants';
import { getFileUploadButtonText } from '../../utils/fileUpload';

interface FileUploadButtonProps {
  fileType: string;
  fullWidth?: boolean;
  variant?: 'primary' | 'secondary';
  onClick?: () => void;
}

export const FileUploadButton: React.FC<FileUploadButtonProps> = ({ 
  fileType, 
  fullWidth = false, 
  variant = 'secondary',
  onClick 
}) => {
  const handleClick = () => {
    if (onClick) {
      onClick();
    } else {
      (document.querySelector('input[type="file"]') as HTMLInputElement)?.click();
    }
  };

  const baseClasses = "px-4 py-2.5 text-sm font-medium transition-colors flex items-center gap-2";
  const widthClass = fullWidth ? "w-full justify-center" : "";
  
  const variantClasses = variant === 'primary' 
    ? `text-white hover:bg-[#4a4bc8]`
    : "bg-white text-gray-800 border hover:bg-gray-50";

  const variantStyles = variant === 'primary' 
    ? { backgroundColor: colors.primary }
    : { borderColor: colors.primaryBorder };

  return (
    <button
      className={`${baseClasses} ${widthClass} ${variantClasses}`}
      style={{ 
        borderRadius: borderRadius.lg,
        ...variantStyles
      }}
      onClick={handleClick}
    >
      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
      </svg>
      {getFileUploadButtonText(fileType)}
    </button>
  );
};