import React, { useState } from 'react';
import { Row, Col, Card, Table, Tag, Progress, Typography, List, Badge, Modal } from 'antd';
import { Pie } from '@ant-design/charts';
import {
  FileTextOutlined,
  CheckCircleOutlined,
  BankOutlined,
  RiseOutlined,
  AlertOutlined,
  CalendarOutlined,
  ClockCircleOutlined,
  WarningOutlined,
  SafetyOutlined,
} from '@ant-design/icons';
import { useQuery } from 'react-query';
import { statisticsApi, reminderApi } from '@/api';
import { useNavigate } from 'react-router-dom';
import dayjs from 'dayjs';

const { Title, Text, Paragraph } = Typography;

const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const [modalType, setModalType] = useState<'urgent' | 'warning' | 'pending' | null>(null);
  
  const { data: stats } = useQuery('statistics', () => statisticsApi.getStatistics());
  const { data: reminders } = useQuery('reminders', () => reminderApi.getReminders());

  const hasRealData = stats && stats.total_cases > 0;

  const displayStats = stats || {
    total_cases: 0,
    active_cases: 0,
    closed_cases: 0,
    total_subject_amount: 0,
    total_claim_amount: 0,
    total_recovery_amount: 0,
    cases_by_type: {},
    cases_by_stage: {},
    recent_cases: [],
  };

  const typeColumns = [
    {
      title: '案件类型',
      dataIndex: 'type',
      key: 'type',
      render: (text: string) => <Tag color="blue">{text}</Tag>,
    },
    {
      title: '数量',
      dataIndex: 'count',
      key: 'count',
      width: 80,
      render: (count: number) => <Badge count={count} showZero color="#1890ff" />,
    },
  ];

  const typeData = displayStats.cases_by_type ? Object.entries(displayStats.cases_by_type).map(([type, count]) => ({
    type,
    count,
  })) : [];

  const stageColumns = [
    {
      title: '案件阶段',
      dataIndex: 'stage',
      key: 'stage',
      render: (text: string) => <Tag color="purple">{text}</Tag>,
    },
    {
      title: '数量',
      dataIndex: 'count',
      key: 'count',
      width: 80,
      render: (count: number) => <Badge count={count} showZero color="#722ed1" />,
    },
  ];

  const stageData = displayStats.cases_by_stage ? Object.entries(displayStats.cases_by_stage).map(([stage, count]) => ({
    stage,
    count,
  })) : [];

  const recentColumns = [
    {
      title: '案件编号',
      dataIndex: 'case_number',
      key: 'case_number',
      width: 160,
      render: (text: string) => text ? <Tag>{text}</Tag> : null,
    },
    {
      title: '案件名称',
      dataIndex: 'case_name',
      key: 'case_name',
      ellipsis: true,
      render: (text: string) => text || '-',
    },
    {
      title: '类型',
      dataIndex: 'case_type',
      key: 'case_type',
      width: 120,
      render: (type: string) => {
        if (!type) return null;
        let color = 'blue';
        if (type?.includes('经销商')) color = 'orange';
        else if (type?.includes('劳动')) color = 'purple';
        else if (type?.includes('执行')) color = 'red';
        return <Tag color={color}>{type}</Tag>;
      },
    },
    {
      title: '标的额',
      dataIndex: 'subject_amount',
      key: 'subject_amount',
      width: 100,
      render: (amount: number) => amount && amount > 0 ? `¥${(amount/10000).toFixed(1)}万` : null,
    },
  ];

  const closureRate = displayStats.total_cases > 0 
    ? Math.round((displayStats.closed_cases / displayStats.total_cases) * 100) 
    : 0;

  const recoveryRate = displayStats.total_claim_amount > 0 
    ? Math.round((displayStats.total_recovery_amount / displayStats.total_claim_amount) * 100) 
    : 0;

  const pendingTasks: any[] = [];

  const getDaysRemaining = (deadline: string) => {
    const deadlineDate = dayjs(deadline);
    const today = dayjs();
    return deadlineDate.diff(today, 'day');
  };

  const getDaysRemainingColor = (days: number) => {
    if (days <= 3) return 'red';
    if (days <= 7) return 'gold';
    return 'green';
  };

  const getDaysRemainingText = (days: number) => {
    if (days < 0) return '已过期';
    if (days === 0) return '今天';
    if (days === 1) return '明天';
    return `${days}天`;
  };

  const transformRemindersToTasks = () => {
    if (!reminders || reminders.length === 0) return pendingTasks;
    
    return reminders
      .filter(r => r.is_active)
      .map(reminder => {
        const daysRemaining = getDaysRemaining(reminder.deadline);
        return {
          id: reminder.id,
          case_id: reminder.case_id,
          case_number: reminder.case_number,
          title: reminder.case_name || reminder.case_number || `案件 #${reminder.case_id}`,
          deadline: reminder.deadline,
          reminder_type: reminder.reminder_type,
          daysRemaining,
        };
      })
      .sort((a, b) => a.daysRemaining - b.daysRemaining);
  };

  const displayTasks = transformRemindersToTasks();
  const urgentCount = displayTasks.filter(t => t.daysRemaining <= 3).length;
  const warningCount = displayTasks.filter(t => t.daysRemaining > 3 && t.daysRemaining <= 7).length;

  const displayRecent = displayStats.recent_cases || [];

  const statCardStyle: React.CSSProperties = {
    borderRadius: 12,
    border: 'none',
    height: 140,
    display: 'flex',
    flexDirection: 'column',
  };

  const chartCardStyle: React.CSSProperties = {
    borderRadius: 12,
    border: 'none',
  };

  return (
    <div style={{ padding: '24px', background: '#f5f5f5', minHeight: '100vh' }}>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 16 }}>
        <div>
          <Title level={3} style={{ margin: 0, color: '#333' }}>
            法务工作台
          </Title>
          <Text type="secondary">实时掌握法务工作进展与案件数据</Text>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {urgentCount > 0 && <Tag icon={<WarningOutlined />} color="error" style={{ cursor: 'pointer', fontSize: 14, padding: '4px 12px' }} onClick={() => setModalType('urgent')}>紧急 {urgentCount}</Tag>}
          {warningCount > 0 && <Tag icon={<AlertOutlined />} color="warning" style={{ cursor: 'pointer', fontSize: 14, padding: '4px 12px' }} onClick={() => setModalType('warning')}>预警 {warningCount}</Tag>}
          {displayTasks.length > 0 && <Tag icon={<ClockCircleOutlined />} color="success" style={{ cursor: 'pointer', fontSize: 14, padding: '4px 12px' }} onClick={() => setModalType('pending')}>待办 {displayTasks.length}</Tag>}
        </div>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={12} sm={6}>
          <Card 
            hoverable 
            onClick={() => navigate('/cases')}
            style={statCardStyle}
            styles={{ body: { display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', height: '100%', padding: 16 } }}
          >
            <FileTextOutlined style={{ fontSize: 32, color: '#1890ff' }} />
            <div style={{ fontSize: 28, fontWeight: 'bold', color: '#1890ff', marginTop: 8 }}>
              {displayStats.active_cases}
            </div>
            <Text type="secondary">在办案件</Text>
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card 
            hoverable 
            onClick={() => navigate('/cases')}
            style={statCardStyle}
            styles={{ body: { display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', height: '100%', padding: 16 } }}
          >
            <CheckCircleOutlined style={{ fontSize: 32, color: '#52c41a' }} />
            <div style={{ fontSize: 28, fontWeight: 'bold', color: '#52c41a', marginTop: 8 }}>
              {displayStats.closed_cases}
            </div>
            <Text type="secondary">已结案件</Text>
            <Progress percent={closureRate} size="small" showInfo={false} strokeColor="#52c41a" style={{ marginTop: 8, width: '100%' }} />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card 
            hoverable 
            onClick={() => navigate('/cases')}
            style={statCardStyle}
            styles={{ body: { display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', height: '100%', padding: 16 } }}
          >
            <BankOutlined style={{ fontSize: 32, color: '#faad14' }} />
            <div style={{ fontSize: 28, fontWeight: 'bold', color: '#faad14', marginTop: 8 }}>
              {(displayStats.total_subject_amount / 100000000).toFixed(1)}亿
            </div>
            <Text type="secondary">标的总额</Text>
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card 
            hoverable 
            onClick={() => navigate('/cases')}
            style={statCardStyle}
            styles={{ body: { display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', height: '100%', padding: 16 } }}
          >
            <RiseOutlined style={{ fontSize: 32, color: '#f5222d' }} />
            <div style={{ fontSize: 28, fontWeight: 'bold', color: '#f5222d', marginTop: 8 }}>
              {(displayStats.total_recovery_amount / 100000000).toFixed(1)}亿
            </div>
            <Text type="secondary">回款 {recoveryRate}%</Text>
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} md={12}>
          <Card 
            title={<><SafetyOutlined style={{ color: '#1890ff', marginRight: 8 }} />案件类型分布</>}
            style={chartCardStyle}
          >
            <Pie
              data={typeData}
              angleField="count"
              colorField="type"
              radius={0.8}
              innerRadius={0.6}
              label={{
                type: 'inner',
                content: (data: any) => `${(data.percentage * 100).toFixed(0)}%`,
                style: { fill: '#fff', fontSize: 11 }
              }}
              legend={{ position: 'bottom', itemMarginBottom: 8 }}
              color={['#1890ff', '#52c41a', '#faad14', '#f5222d', '#722ed1']}
              statistic={{
                title: '总计',
                content: displayStats.total_cases?.toString() || '0',
              }}
            />
          </Card>
        </Col>
        <Col xs={24} md={12}>
          <Card 
            title={<><CalendarOutlined style={{ color: '#722ed1', marginRight: 8 }} />案件阶段分布</>}
            style={chartCardStyle}
          >
            <Pie
              data={stageData}
              angleField="count"
              colorField="stage"
              radius={0.8}
              innerRadius={0.6}
              label={{
                type: 'inner',
                content: (data: any) => `${(data.percentage * 100).toFixed(0)}%`,
                style: { fill: '#fff', fontSize: 11 }
              }}
              legend={{ position: 'bottom', itemMarginBottom: 8 }}
              color={['#52c41a', '#1890ff', '#faad14', '#f5222d', '#722ed1']}
              statistic={{
                title: '总计',
                content: displayStats.total_cases?.toString() || '0',
              }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24}>
          <Card 
            title={<><AlertOutlined style={{ color: '#f5222d', marginRight: 8 }} />最近新增案件</>}
            style={chartCardStyle}
            styles={{ body: { padding: 0 } }}
          >
            <Table
              columns={recentColumns}
              dataSource={displayRecent.slice(0, 8)}
              rowKey="id"
              pagination={false}
              size="middle"
              onRow={(record) => ({
                onClick: () => navigate(`/cases/${record.id}`),
                style: { cursor: 'pointer' }
              })}
            />
          </Card>
        </Col>
      </Row>

      <Modal
        title={
          modalType === 'urgent' ? <><WarningOutlined style={{ color: '#f5222d' }} /> 紧急待办</> :
          modalType === 'warning' ? <><AlertOutlined style={{ color: '#faad14' }} /> 预警待办</> :
          <><ClockCircleOutlined style={{ color: '#52c41a' }} /> 所有待办</>
        }
        open={modalType !== null}
        onCancel={() => setModalType(null)}
        footer={null}
        width={600}
      >
        <List
          itemLayout="horizontal"
          dataSource={
            modalType === 'urgent' ? displayTasks.filter(t => t.daysRemaining <= 3) :
            modalType === 'warning' ? displayTasks.filter(t => t.daysRemaining > 3 && t.daysRemaining <= 7) :
            displayTasks
          }
          renderItem={(item: any) => {
            const days = item.daysRemaining ?? 0;
            const tagColor = getDaysRemainingColor(days);
            return (
              <List.Item 
                style={{ cursor: item.case_id ? 'pointer' : 'default' }}
                onClick={(e) => {
                  e.stopPropagation();
                  if (item.case_id) {
                    navigate(`/cases/${item.case_id}`);
                    setModalType(null);
                  }
                }}
              >
                <List.Item.Meta
                  avatar={<Badge dot={days <= 3} color={tagColor} />}
                  title={
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Text style={{ fontSize: 14 }}>{item.title}</Text>
                      {item.case_number && <Tag style={{ fontSize: 10 }}>{item.case_number}</Tag>}
                    </div>
                  }
                  description={
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Text type="secondary" style={{ fontSize: 12 }}>截止: {item.deadline}</Text>
                      {item.reminder_type && <Text type="secondary" style={{ fontSize: 12 }}>| {item.reminder_type}</Text>}
                    </div>
                  }
                />
                <Tag color={tagColor}>
                  {getDaysRemainingText(days)}
                </Tag>
              </List.Item>
            );
          }}
          locale={{ emptyText: '暂无待办事项' }}
        />
      </Modal>
    </div>
  );
};

export default Dashboard;
