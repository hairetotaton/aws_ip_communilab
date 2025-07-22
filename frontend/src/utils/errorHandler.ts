export interface AppError {
  message: string;
  code?: string;
  details?: any;
}

export const handleApiError = (error: any): AppError => {
  console.error('API Error:', error);
  
  if (error.response) {
    // Server responded with error
    const { status, data } = error.response;
    
    if (status === 404) {
      return {
        message: '요청한 리소스를 찾을 수 없습니다.',
        code: 'NOT_FOUND',
        details: data
      };
    }
    
    if (status === 401) {
      return {
        message: '인증이 필요합니다.',
        code: 'UNAUTHORIZED',
        details: data
      };
    }
    
    if (status === 500) {
      return {
        message: '서버 오류가 발생했습니다. 잠시 후 다시 시도해주세요.',
        code: 'SERVER_ERROR',
        details: data
      };
    }
    
    return {
      message: data.detail || data.message || '요청 처리 중 오류가 발생했습니다.',
      code: `ERROR_${status}`,
      details: data
    };
  }
  
  if (error.request) {
    // Request made but no response
    return {
      message: '서버와 연결할 수 없습니다. 네트워크를 확인해주세요.',
      code: 'NETWORK_ERROR',
      details: error.request
    };
  }
  
  // Something else happened
  return {
    message: error.message || '알 수 없는 오류가 발생했습니다.',
    code: 'UNKNOWN_ERROR',
    details: error
  };
};

export const getErrorMessage = (error: any): string => {
  const appError = handleApiError(error);
  return appError.message;
};