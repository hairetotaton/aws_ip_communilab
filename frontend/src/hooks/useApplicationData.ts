import { useState, useCallback } from 'react';

interface ApplicationData {
  cardName: string;
  userName: string;
  userType: string;
  birthDate: string;
  email: string;
  applicationId: string;
}

const initialApplicationData: ApplicationData = {
  cardName: 'TapTapO Card',
  userName: '',
  userType: '',
  birthDate: '',
  email: '',
  applicationId: ''
};

export const useApplicationData = () => {
  const [applicationData, setApplicationData] = useState<ApplicationData>(initialApplicationData);

  const updateApplicationData = useCallback((updates: Partial<ApplicationData>) => {
    setApplicationData(prev => ({ ...prev, ...updates }));
  }, []);

  const resetApplicationData = useCallback(() => {
    setApplicationData(initialApplicationData);
  }, []);

  return {
    applicationData,
    updateApplicationData,
    resetApplicationData
  };
};