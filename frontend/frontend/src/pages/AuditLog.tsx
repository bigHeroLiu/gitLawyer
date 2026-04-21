import React from 'react';
import { Card, Table, Tag, Select, Input, Space, Button, DatePicker } from 'antd';
import { SearchOutlined, FilterOutlined } from '@ant-design/icons';
import { useQuery } from 'react-query';
import { auditApi, AuditLog } from '@/api';
import dayjs from 'dayjs';
import { useNavigate } from 'react-router-dom';

const { RangePicker } = DatePicker;

const AuditLogPage: React.FC = () => {
  const navigate = useNavigate();
  const [filters, setFilters] = React.useState({
    action: undefined as string | undefined,
    keyword: '',
  });
  const [pagination, setPagination] = React.useState({
    current: 1,
    pageSize: 20,
  });

  const { data, isLoading, refetch } = useQuery(
    ['audit_logs', filters, pagination],
    () => auditApi.getAuditLogs({
      skip: (pagination.current - 1) * pagination.pageSize,
      limit: pagination.pageSize,
      action: filters.action,
      keyword: filters.keyword || undefined,
    })
  );

  const getActionColor = (action: string) => {
    switch (action) {
      case 'CREATE': return 'green';
      case 'UPDATE': return 'blue';
      case 'DELETE': return 'red';
      default: return 'default';
    }
  };

  const columns = [
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (text: string) => dayjs(text).format('YYYY-MM-DD HH:mm:ss'),
    },
    {
      title: '操作人',
      dataIndex: 'username',
      key: 'username',
      width: 100,
    },
    {
      title: '操作类型',
      dataIndex: 'action',
      key: 'action',
      width: 100,
      render: (action: string) => (
        <Tag color={getActionColor(action)}>
          {action === 'CREATE' ? '创建' : action === 'UPDATE' ? '修改' : action === 'DELETE' ? '删除' : action}
        </Tag>
      ),
    },
    {
      title: '案件编号',
      dataIndex: 'case_number',
      key: 'case_number',
      width: 200,
      render: (text: string, record: AuditLog) => text || '-',
    },
    {
      title: '案件名称',
      dataIndex: 'case_name',
      key: 'case_name',
      ellipsis: true,
    },
    {
      title: '修改字段',
      dataIndex: 'field_name',
      key: 'field_name',
      width: 120,
      render: (text: string) => text || '-',
    },
    {
      title: '旧值',
      dataIndex: 'old_value',
      key: 'old_value',
      width: 150,
      ellipsis: true,
      render: (text: string) => text || '-',
    },
    {
      title: '新值',
      dataIndex: 'new_value',
      key: 'new_value',
      width: 150,
      ellipsis: true,
      render: (text: string) => text || '-',
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
      render: (text: string) => text || '-',
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card
        title="操作日志"
        extra={
          <Space>
            <Select
              placeholder="操作类型"
              allowClear
              style={{ width: 120 }}
              value={filters.action}
              onChange={(value) => setFilters({ ...filters, action: value })}
            >
              <Select.Option value="CREATE">创建</Select.Option>
              <Select.Option value="UPDATE">修改</Select.Option>
              <Select.Option value="DELETE">删除</Select.Option>
            </Select>
            <Input.Search
              placeholder="搜索案件编号/名称"
              style={{ width: 200 }}
              allowClear
              onSearch={(value) => setFilters({ ...filters, keyword: value })}
            />
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={data?.logs || []}
          rowKey="id"
          loading={isLoading}
          pagination={{
            current: pagination.current,
            pageSize: pagination.pageSize,
            total: data?.total || 0,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条记录`,
            onChange: (page, pageSize) => {
              setPagination({ current: page, pageSize });
            },
          }}
          onRow={(record) => ({
            onClick: () => {
              if (record.case_id) {
                navigate(`/cases/${record.case_id}`);
              }
            },
            style: { cursor: record.case_id ? 'pointer' : 'default' },
          })}
        />
      </Card>
    </div>
  );
};

export default AuditLogPage;
