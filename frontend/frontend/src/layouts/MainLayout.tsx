import React, { useState, useEffect } from 'react';
import { Layout, Menu, Badge, Spin } from 'antd';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  DashboardOutlined,
  FileTextOutlined,
  BellOutlined,
  SettingOutlined,
  UserOutlined,
  HistoryOutlined,
  CalendarOutlined,
  TeamOutlined,
} from '@ant-design/icons';
import { useQuery } from 'react-query';
import { reminderApi, authApi } from '@/api';
import ChatAI from '@/components/ChatAI';

const { Header, Sider, Content } = Layout;

const MainLayout: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);

  // 获取当前用户信息
  const { data: currentUser, isLoading: userLoading } = useQuery('currentUser', () =>
    authApi.getCurrentUser()
  );

  useEffect(() => {
  }, []);

  const { data: notificationsData } = useQuery('notifications', () =>
    reminderApi.getNotifications(0, 1)
  );

  // 构建菜单项，只有管理员能看到员工管理
  const menuItems = [
    {
      key: '/',
      icon: <DashboardOutlined />,
      label: '工作台',
    },
    {
      key: '/cases',
      icon: <FileTextOutlined />,
      label: '案件管理',
    },
    {
      key: '/court-reminders',
      icon: <CalendarOutlined />,
      label: '开庭提醒',
    },
    ...(currentUser?.role === '部门负责人' ? [{
      key: '/handlers',
      icon: <TeamOutlined />,
      label: '承办人管理',
    }] : []),
    {
      key: '/reminders',
      icon: <BellOutlined />,
      label: '提醒通知',
    },
    {
      key: '/audit-log',
      icon: <HistoryOutlined />,
      label: '操作日志',
    },
    ...(currentUser?.role === '部门负责人' ? [{
      key: '/users',
      icon: <UserOutlined />,
      label: '员工管理',
    }] : []),
    {
      key: '/settings',
      icon: <SettingOutlined />,
      label: '系统设置',
    },
  ];

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider collapsible collapsed={collapsed} onCollapse={setCollapsed}>
        <div style={{
          height: 32,
          margin: 16,
          background: 'rgba(255, 255, 255, 0.2)',
          borderRadius: 6,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: 'white',
          fontWeight: 'bold'
        }}>
          {collapsed ? '法务' : '法务台账系统'}
        </div>
        <Menu
          theme="dark"
          selectedKeys={[location.pathname]}
          mode="inline"
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <Header style={{
          padding: '0 24px',
          background: '#fff',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          boxShadow: '0 1px 4px rgba(0,21,41,0.08)'
        }}>
          <div style={{ fontSize: 18, fontWeight: 'bold' }}>
            法务台账管理系统
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
            <Badge count={notificationsData?.unread_count || 0}>
              <BellOutlined
                style={{ fontSize: 20, cursor: 'pointer' }}
                onClick={() => navigate('/reminders')}
              />
            </Badge>
            <span style={{ marginLeft: 8 }}>
              {userLoading ? <Spin size="small" /> : (currentUser?.full_name || '管理员')}
            </span>
          </div>
        </Header>
        <Content style={{ margin: '24px 16px', padding: 24, background: '#fff', minHeight: 280 }}>
          <Outlet />
        </Content>
      </Layout>
      <ChatAI />
    </Layout>
  );
};

export default MainLayout;
