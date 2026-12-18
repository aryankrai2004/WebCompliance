import React from 'react';
import { BrowserRouter } from 'react-router-dom';
import { AppLayout } from './components/layout/AppLayout';
import { AppStateProvider } from './context/AppStateContext';
import { AppRoutes } from './routes/AppRoutes';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <AppStateProvider>
        <AppLayout>
          <AppRoutes />
        </AppLayout>
      </AppStateProvider>
    </BrowserRouter>
  );
};

export default App;
