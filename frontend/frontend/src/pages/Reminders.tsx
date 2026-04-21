import React, { useState, useEffect } from 'react';
import { Card, Tag, Badge, Tabs, Table, Checkbox, Modal, Button, Typography, message } from 'antd';
import { BellOutlined, ClockCircleOutlined } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { reminderApi } from '@/api';
import dayjs from 'dayjs';

const { Text } = Typography;

interface ReminderItem {
  id: number;
  case_id: number;
  case_number?: string;
  case_name?: string;
  reminder_type: string;
  deadline: string;
  is_completed: boolean;
  completed_at?: string;
  reminder_count: number;
  email_sent: boolean;
  wechat_sent: boolean;
  enterprise_wechat_sent: boolean;
}

const Reminders: React.FC = () => {
  const queryClient = useQueryClient();
  const { data: reminders } = useQuery<ReminderItem[]>('reminders', reminderApi.getReminders);
  const { data: notificationsData } = useQuery('notifications', () =>
    reminderApi.getNotifications(0, 100)
  );

  const [popupModal, setPopupModal] = useState(false);
  const [urgentReminders, setUrgentReminders] = useState<ReminderItem[]>([]);

  const completeMutation = useMutation(reminderApi.markReminderComplete, {
    onSuccess: () => {
      message.success('已标记完成');
      queryClient.invalidateQueries('reminders');
    },
  });

  const getDaysRemaining = (deadline: string) => {
    return dayjs(deadline).diff(dayjs(), 'day');
  };

  const getPriority = (days: number): number => {
    if (days <= 3) return 1;
    if (days <= 7) return 2;
    return 3;
  };

  const sortedReminders = React.useMemo(() => {
    if (!reminders) return [];
    return [...reminders].sort((a, b) => {
      const daysA = getDaysRemaining(a.deadline);
      const daysB = getDaysRemaining(b.deadline);
      return getPriority(daysA) - getPriority(daysB);
    });
  }, [reminders]);

  const getDeadlineColor = (deadline: string, isCompleted: boolean) => {
    if (isCompleted) return 'default';
    const days = getDaysRemaining(deadline);
    if (days <= 0) return 'red';
    if (days <= 3) return 'red';
    if (days <= 7) return 'gold';
    return 'green';
  };

  const getUrgentReminders = () => {
    if (!reminders) return [];
    return reminders.filter(r => {
      if (r.is_completed) return false;
      const days = getDaysRemaining(r.deadline);
      return days <= 3;
    });
  };

  const showReminderPopup = () => {
    const urgent = getUrgentReminders();
    if (urgent.length > 0) {
      setUrgentReminders(urgent);
      setPopupModal(true);
    }
  };

  useEffect(() => {
    const checkAndShowPopup = () => {
      const now = dayjs();
      const hour = now.hour();
      const minute = now.minute();

      if ((hour === 10 && minute >= 0 && minute < 5) || (hour === 15 && minute >= 0 && minute < 5)) {
        showReminderPopup();
      }
    };

    const interval = setInterval(checkAndShowPopup, 60000);
    checkAndShowPopup();

    return () => clearInterval(interval);
  }, [reminders]);

  const reminderColumns = [
    {
      title: '案件编号',
      dataIndex: 'case_number',
      key: 'case_number',
      align: 'center' as const,
      render: (text: string, record: ReminderItem) => text || `案件 #${record.case_id}`,
    },
    {
      title: '案件名称',
      dataIndex: 'case_name',
      key: 'case_name',
      ellipsis: true,
      align: 'center' as const,
    },
    {
      title: '提醒类型',
      dataIndex: 'reminder_type',
      key: 'reminder_type',
      align: 'center' as const,
    },
    {
      title: '截止日期',
      dataIndex: 'deadline',
      key: 'deadline',
      align: 'center' as const,
      render: (date: string, record: ReminderItem) => (
        <Tag
          color={getDeadlineColor(date, record.is_completed)}
          style={record.is_completed ? { backgroundColor: '#f0f0f0', borderColor: '#d9d9d9' } : undefined}
        >
          {dayjs(date).format('YYYY-MM-DD')}
        </Tag>
      ),
    },
    {
      title: '剩余天数',
      key: 'days_remaining',
      align: 'center' as const,
      render: (_: any, record: ReminderItem) => {
        const days = getDaysRemaining(record.deadline);
        return (
          <Tag
            color={getDeadlineColor(record.deadline, record.is_completed)}
            style={record.is_completed ? { backgroundColor: '#f0f0f0', borderColor: '#d9d9d9' } : undefined}
          >
            {record.is_completed ? '已完成' : (days <= 0 ? `已逾期${Math.abs(days)}天` : `剩余${days}天`)}
          </Tag>
        );
      },
    },
    {
      title: '提醒状态',
      key: 'status',
      align: 'center' as const,
      render: (_: any, record: ReminderItem) => (
        <div>
          {record.reminder_count > 0 && <Tag color="orange">已提醒{record.reminder_count}次</Tag>}
          {record.email_sent && <Tag color="blue">邮件</Tag>}
          {record.wechat_sent && <Tag color="green">微信</Tag>}
          {record.enterprise_wechat_sent && <Tag color="purple">企业微信</Tag>}
        </div>
      ),
    },
    {
      title: '完成',
      key: 'complete',
      align: 'center' as const,
      render: (_: any, record: ReminderItem) => (
        <Checkbox
          checked={record.is_completed}
          onChange={() => {
            if (!record.is_completed) {
              completeMutation.mutate(record.id);
            }
          }}
          disabled={record.is_completed}
        />
      ),
    },
  ];

  const notificationColumns = [
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      align: 'center' as const,
    },
    {
      title: '内容',
      dataIndex: 'content',
      key: 'content',
      ellipsis: true,
      align: 'center' as const,
    },
    {
      title: '类型',
      dataIndex: 'notification_type',
      key: 'notification_type',
      align: 'center' as const,
      render: (type: string) => <Tag>{type}</Tag>,
    },
    {
      title: '状态',
      dataIndex: 'is_read',
      key: 'is_read',
      align: 'center' as const,
      render: (isRead: boolean) => (
        <Tag color={isRead ? 'green' : 'red'}>
          {isRead ? '已读' : '未读'}
        </Tag>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      align: 'center' as const,
      render: (date: string) => dayjs(date).format('YYYY-MM-DD HH:mm:ss'),
    },
  ];

  return (
    <div>
      <Modal
        title={
          <span>
            <BellOutlined style={{ color: '#ff4d4f' }} /> 紧急提醒 - 还有{urgentReminders.length}项待处理
          </span>
        }
        open={popupModal}
        onCancel={() => setPopupModal(false)}
        footer={[
          <Button key="close" onClick={() => setPopupModal(false)}>
            关闭
          </Button>
        ]}
        width={600}
      >
        <div style={{ maxHeight: 400, overflow: 'auto' }}>
          {urgentReminders.map(item => (
            <Card
              key={item.id}
              size="small"
              style={{ marginBottom: 8, borderLeft: '3px solid #ff4d4f' }}
              title={
                <span>
                  {item.case_name || `案件 #${item.case_id}`}
                  <Tag color="red" style={{ marginLeft: 8 }}>
                    剩余{getDaysRemaining(item.deadline)}天
                  </Tag>
                </span>
              }
            >
              <Text type="secondary">{item.reminder_type}</Text>
              <div style={{ marginTop: 8 }}>
                <Tag color="blue">截止日期: {dayjs(item.deadline).format('YYYY-MM-DD')}</Tag>
                {item.reminder_count > 0 && <Tag color="orange">已提醒{item.reminder_count}次</Tag>}
              </div>
              <div style={{ marginTop: 8 }}>
                <Button
                  type="primary"
                  size="small"
                  onClick={() => {
                    completeMutation.mutate(item.id);
                    setUrgentReminders(prev => prev.filter(r => r.id !== item.id));
                    if (urgentReminders.length === 1) {
                      setPopupModal(false);
                    }
                  }}
                >
                  标记完成
                </Button>
              </div>
            </Card>
          ))}
        </div>
      </Modal>

      <Card>
        <Tabs
          items={[
            {
              key: 'reminders',
              label: (
                <span>
                  <BellOutlined />
                  期限提醒
                </span>
              ),
              children: (
                <Table
                  columns={reminderColumns}
                  dataSource={sortedReminders}
                  rowKey="id"
                  pagination={{ pageSize: 10 }}
                />
              ),
            },
            {
              key: 'notifications',
              label: (
                <Badge count={notificationsData?.unread_count || 0}>
                  <span>
                    <ClockCircleOutlined />
                    系统通知
                  </span>
                </Badge>
              ),
              children: (
                <Table
                  columns={notificationColumns}
                  dataSource={notificationsData?.notifications}
                  rowKey="id"
                  pagination={{ pageSize: 10 }}
                />
              ),
            },
          ]}
        />
      </Card>
    </div>
  );
};

export default Reminders;