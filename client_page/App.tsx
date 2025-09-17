
import React from 'react';
import InfoPanel from './components/InfoPanel';
import SignUpForm from './components/SignUpForm';

const App: React.FC = () => {
  return (
    <main className="min-h-screen bg-white font-sans">
      <div className="grid grid-cols-1 md:grid-cols-2 min-h-screen">
        <InfoPanel />
        <SignUpForm />
      </div>
    </main>
  );
};

export default App;
