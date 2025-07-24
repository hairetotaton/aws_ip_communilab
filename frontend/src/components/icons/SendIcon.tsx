import React from 'react';

// const SendIcon: React.FC = () => (
//     <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
//         <path 
//             d="M2.01 21L23 12L2.01 3L2 10L17 12L2 14L2.01 21Z" 
//             fill="currentColor"
//         />
//     </svg>
// );

// export default SendIcon;

const SendIcon: React.FC<{ className?: string }> = ({ className }) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
    </svg>
);

export default SendIcon;
