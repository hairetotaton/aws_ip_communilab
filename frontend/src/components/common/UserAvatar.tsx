import React from 'react';
import UserIcon from '../icons/UserIcon';
import { colors } from '../../styles/constants';

export const UserAvatar: React.FC<string | any> = ( {customerName} ) => {

  // <div 
  //   className="w-8 h-8 md:w-10 md:h-10 rounded-full flex items-center justify-center text-white" 
  //   style={{ backgroundColor: colors.primaryLight }}   
  //>
  //   <UserIcon />
  // </div>

  return (
      <div className="avatar user-avatar">
        { customerName ? customerName.slice(-2) : "고객" }
      </div>  
  );
};



