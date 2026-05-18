import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import { QueryClient, QueryClientProvider } from 'react-query';
import zhCN from 'antd/locale/zh_CN';
import MainLayout from '@/layouts/MainLayout';
import Dashboard from '@/pages/Dashboard';
import CaseList from '@/pages/cases/CaseList';
import CaseDetail from '@/pages/cases/CaseDetail';
import CaseForm from '@/pages/cases/CaseForm';
import Reminders from '@/pages/Reminders';
import Settings from '@/pages/Settings';
import Users from '@/pages/Users';
import Login from '@/pages/Login';
import AuditLog from '@/pages/AuditLog';
import CourtReminders from '@/pages/CourtReminders';
import Handlers from '@/pages/Handlers';
import './App.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider locale={zhCN}>
        <Router>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/" element={<MainLayout />}>
              <Route index element={<Dashboard />} />
              <Route path="cases" element={<CaseList />} />
              <Route path="cases/new" element={<CaseForm />} />
              <Route path="cases/:id" element={<CaseDetail />} />
              <Route path="cases/:id/edit" element={<CaseForm />} />
              <Route path="reminders" element={<Reminders />} />
              <Route path="users" element={<Users />} />
              <Route path="settings" element={<Settings />} />
              <Route path="audit-log" element={<AuditLog />} />
            <Route path="court-reminders" element={<CourtReminders />} />
            <Route path="handlers" element={<Handlers />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Router>
      </ConfigProvider>
    </QueryClientProvider>
  );
}

export default App;
