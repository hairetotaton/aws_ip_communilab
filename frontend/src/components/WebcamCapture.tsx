import React, { useRef, useState, useCallback } from 'react';

interface WebcamCaptureProps {
  onCapture: (imageBlob: Blob) => void;
  onClose: () => void;
}

export const WebcamCapture: React.FC<WebcamCaptureProps> = ({ onCapture, onClose }) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [isReady, setIsReady] = useState(false);
  const [capturedImage, setCapturedImage] = useState<string | null>(null);

  // Start webcam
  React.useEffect(() => {
    const startWebcam = async () => {
      try {
        const mediaStream = await navigator.mediaDevices.getUserMedia({ 
          video: { 
            width: { ideal: 640 },
            height: { ideal: 480 },
            facingMode: 'user'
          } 
        });
        
        if (videoRef.current) {
          videoRef.current.srcObject = mediaStream;
          setStream(mediaStream);
          setIsReady(true);
        }
      } catch (error) {
        console.error('Error accessing webcam:', error);
        alert('웹캠에 접근할 수 없습니다. 브라우저 설정을 확인해주세요.');
      }
    };

    startWebcam();

    // Cleanup
    return () => {
      if (stream) {
        stream.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  // Capture photo
  const capturePhoto = useCallback(() => {
    if (!videoRef.current) return;

    const canvas = document.createElement('canvas');
    const video = videoRef.current;
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    ctx.drawImage(video, 0, 0);
    
    // Get image as data URL for preview
    const dataUrl = canvas.toDataURL('image/jpeg', 0.9);
    setCapturedImage(dataUrl);
    
    // Convert to blob for upload
    canvas.toBlob((blob) => {
      if (blob) {
        // Stop the stream after capture
        if (stream) {
          stream.getTracks().forEach(track => track.stop());
        }
      }
    }, 'image/jpeg', 0.9);
  }, [stream]);

  // Retake photo
  const retakePhoto = () => {
    setCapturedImage(null);
    // Restart webcam
    const startWebcam = async () => {
      try {
        const mediaStream = await navigator.mediaDevices.getUserMedia({ 
          video: { 
            width: { ideal: 640 },
            height: { ideal: 480 },
            facingMode: 'user'
          } 
        });
        
        if (videoRef.current) {
          videoRef.current.srcObject = mediaStream;
          setStream(mediaStream);
        }
      } catch (error) {
        console.error('Error accessing webcam:', error);
      }
    };
    startWebcam();
  };

  // Confirm and upload
  const confirmPhoto = () => {
    if (!capturedImage) return;
    
    // Convert data URL to blob
    fetch(capturedImage)
      .then(res => res.blob())
      .then(blob => {
        onCapture(blob);
        handleClose();
      });
  };

  // Close and cleanup
  const handleClose = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
    }
    onClose();
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-lg w-full p-6">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-bold text-gray-800">본인 확인 사진 촬영</h3>
          <button 
            onClick={handleClose}
            className="text-gray-400 hover:text-gray-600"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="space-y-4">
          {/* Camera/Preview Area */}
          <div className="relative bg-gray-900 rounded-lg overflow-hidden aspect-[4/3]">
            {capturedImage ? (
              <img 
                src={capturedImage} 
                alt="Captured" 
                className="w-full h-full object-cover"
              />
            ) : (
              <video 
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="w-full h-full object-cover mirror"
                style={{ transform: 'scaleX(-1)' }}
              />
            )}
            
            {/* Face guide overlay */}
            {!capturedImage && (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="w-48 h-64 border-2 border-white border-dashed rounded-full opacity-50" />
              </div>
            )}
          </div>

          {/* Instructions */}
          <div className="text-center text-sm text-gray-600">
            {capturedImage ? (
              <p>사진이 선명하게 나왔는지 확인해주세요.</p>
            ) : (
              <p>얼굴이 화면 중앙에 오도록 맞춰주세요.</p>
            )}
          </div>

          {/* Action Buttons */}
          <div className="flex gap-3">
            {capturedImage ? (
              <>
                <button
                  onClick={retakePhoto}
                  className="flex-1 px-4 py-3 border border-[#E1E2FF] bg-white text-gray-800 rounded-[10px] text-sm font-medium hover:bg-gray-50 transition-colors"
                >
                  다시 촬영
                </button>
                <button
                  onClick={confirmPhoto}
                  className="flex-1 px-4 py-3 bg-[#5D5FEF] text-white rounded-[10px] text-sm font-medium hover:bg-[#4a4bc8] transition-colors"
                >
                  사용하기
                </button>
              </>
            ) : (
              <button
                onClick={capturePhoto}
                disabled={!isReady}
                className={`w-full px-4 py-3 rounded-[10px] text-sm font-medium transition-colors ${
                  isReady 
                    ? 'bg-[#5D5FEF] text-white hover:bg-[#4a4bc8]' 
                    : 'bg-gray-300 text-gray-500 cursor-not-allowed'
                }`}
              >
                <span className="flex items-center justify-center gap-2">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" />
                  </svg>
                  촬영하기
                </span>
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};