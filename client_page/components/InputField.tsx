import React from 'react';

interface InputFieldProps {
  label?: string;
  id: string;
  type: string;
  placeholder: string;
  hideLabel?: boolean;
}

const InputField: React.FC<InputFieldProps> = ({ label, id, type, placeholder, hideLabel = false }) => {
  return (
    <div className="space-y-2">
      {!hideLabel && (
        <label htmlFor={id} className="block text-sm font-semibold text-gray-700">
          {label}
        </label>
      )}
      <input
        id={id}
        name={id}
        type={type}
        placeholder={placeholder}
        className="block w-full px-4 py-3 border border-gray-300 rounded-lg shadow-sm bg-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 transition"
      />
    </div>
  );
};

export default InputField;
