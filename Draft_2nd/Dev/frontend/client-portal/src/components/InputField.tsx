import React from 'react';

interface InputFieldProps {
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

const InputField: React.FC<InputFieldProps> = ({ 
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
      {!hideLabel && (
        <label htmlFor={id} className="block text-sm font-bold text-gray-700">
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
        className="block w-full px-4 py-3 border-2 border-gray-200 rounded-lg bg-gray-50 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 hover:border-gray-300 transition-all duration-200"
      />
    </div>
  );
};

export default InputField;
