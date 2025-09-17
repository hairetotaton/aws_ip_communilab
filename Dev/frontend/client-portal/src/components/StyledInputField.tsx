import React from 'react';

interface StyledInputFieldProps {
  label?: string;
  id: string;
  type: string;
  placeholder: string;
  hideLabel?: boolean;
  value?: string;
  onChange?: (value: string) => void;
  required?: boolean;
  disabled?: boolean;
}

const StyledInputField: React.FC<StyledInputFieldProps> = ({ 
  label, 
  id, 
  type, 
  placeholder, 
  hideLabel = false, 
  value = '', 
  onChange, 
  required = false,
  disabled = false 
}) => {
  return (
    <div className="space-y-2">
      {!hideLabel && label && (
        <label 
          htmlFor={id} 
          className="block text-black"
          style={{
            fontFamily: 'Inter, sans-serif',
            fontWeight: 500,
            fontSize: '14px',
            lineHeight: '140%'
          }}
        >
          {label}
        </label>
      )}
      <input
        id={id}
        name={id}
        type={type}
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange?.(e.target.value)}
        required={required}
        disabled={disabled}
        className="block w-full px-4 py-2 bg-white placeholder-[#8C8C8C] text-gray-900 focus:outline-none focus:ring-2 focus:ring-[#5080FF] focus:border-[#5080FF] transition"
        style={{
          width: '358.75px',
          height: '35.4px',
          border: '1px solid #D9D9D9',
          borderRadius: '5px',
          fontFamily: 'Roboto, sans-serif',
          fontWeight: 400,
          fontSize: '14px',
          lineHeight: '20px',
          letterSpacing: '0.25px'
        }}
      />
    </div>
  );
};

export default StyledInputField;