import React, { useState } from 'react';
import { Table, Button, Space, Modal, Form, Input, DatePicker, InputNumber, message, Popconfirm } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined, SearchOutlined, ReloadOutlined } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { courtReminderApi, userApi } from '@/api';
import type { CourtReminder } from '@/types';
import dayjs from 'dayjs';
import type { ColumnsType } from 'antd/es/table';

const { RangePicker } = DatePicker;

const CourtReminders: React.FC = () => {
  const queryClient = useQueryClient();
  const [form] = Form.useForm();
  const [modalVisible, setModalVisible] = useState(false);
  const [editingRecord, setEditingRecord] = useState<CourtReminder | null>(null);
  const [filters, setFilters] = useState({ keyword: '', court_date_from: '', court_date_to: '', handler_id: undefined as number | undefined });

  const { data: courtReminders, isLoading } = useQuery(
    ['courtReminders', filters],
    () => courtReminderApi.getCourtReminders({
      keyword: filters.keyword || undefined,
      court_date_from: filters.court_date_from || undefined,
      court_date_to: filters.court_date_to || undefined,
      handler_id: filters.handler_id,
      limit: 100,
    })
  );

  const { data: users } = useQuery('users', () => userApi.getUsers());

  const createMutation = useMutation(courtReminderApi.createCourtReminder, {
    onSuccess: () => {
      queryClient.invalidateQueries('courtReminders');
      setModalVisible(false);
      form.resetFields();
      message.success('添加成功');
    },
    onError: () => { message.error('添加失败'); },
  });

  const updateMutation = useMutation(
    ({ id, data }: { id: number; data: Partial<CourtReminder> }) => courtReminderApi.updateCourtReminder(id, data),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('courtReminders');
        setModalVisible(false);
        setEditingRecord(null);
        form.resetFields();
        message.success('修改成功');
      },
      onError: () => { message.error('修改失败'); },
    }
  );

  const deleteMutation = useMutation(courtReminderApi.deleteCourtReminder, {
    onSuccess: () => {
      queryClient.invalidateQueries('courtReminders');
      message.success('删除成功');
    },
    onError: () => { message.error('删除失败'); },
  });

  const handleAdd = () => {
    setEditingRecord(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (record: CourtReminder) => {
    setEditingRecord(record);
    form.setFieldsValue({
      court_date: dayjs(record.court_date),
      court_name: record.court_name,
      handler_id: record.handler_id,
      court_time: record.court_time,
      subject_amount: record.subject_amount,
      case_name: record.case_name,
      plaintiff: record.plaintiff,
      defendant: record.defendant,
    });
    setModalVisible(true);
  };

  const handleDelete = (id: number) => {
    deleteMutation.mutate(id);
  };

  const handleSubmit = async (values: any) => {
    const data = {
      ...values,
      court_date: values.court_date.format('YYYY-MM-DD'),
      court_time: values.court_time || null,
      subject_amount: values.subject_amount || 0,
    };
    if (editingRecord) {
      updateMutation.mutate({ id: editingRecord.id, data });
    } else {
      createMutation.mutate(data);
    }
  };

  const handleSearch = () => {
    queryClient.invalidateQueries('courtReminders');
  };

  const handleReset = () => {
    setFilters({ keyword: '', court_date_from: '', court_date_to: '', handler_id: undefined });
    queryClient.invalidateQueries('courtReminders');
  };

  const columns: ColumnsType<CourtReminder> = [
    {
      title: '序号',
      key: 'index',
      width: 60,
      render: (_: any, __: any, index: number) => index + 1,
    },
    {
      title: '开庭日期',
      dataIndex: 'court_date',
      key: 'court_date',
      width: 120,
      sorter: (a, b) => dayjs(a.court_date).valueOf() - dayjs(b.court_date).valueOf(),
      defaultSortOrder: 'ascend',
    },
    {
      title: '审理状态',
      dataIndex: 'hearing_status',
      key: 'hearing_status',
      width: 100,
      render: (val: string) => val || '-',
    },
    {
      title: '审理法院',
      dataIndex: 'court_name',
      key: 'court_name',
      width: 200,
      ellipsis: true,
    },
    {
      title: '承办人',
      key: 'handler',
      width: 140,
      render: (record: CourtReminder) => {
        const user = users?.find((u) => u.id === record.handler_id);
        return user ? `${user.full_name}(${user.phone || ''})` : '-';
      },
    },
    {
      title: '开庭时间',
      dataIndex: 'court_time',
      key: 'court_time',
      width: 100,
    },
    {
      title: '标的额',
      dataIndex: 'subject_amount',
      key: 'subject_amount',
      width: 120,
      render: (val: number) => val ? `¥${val.toLocaleString()}` : '-',
    },
    {
      title: '案件名称',
      dataIndex: 'case_name',
      key: 'case_name',
      width: 200,
      ellipsis: true,
    },
    {
      title: '原告',
      dataIndex: 'plaintiff',
      key: 'plaintiff',
      width: 200,
      ellipsis: true,
    },
    {
      title: '被告',
      dataIndex: 'defendant',
      key: 'defendant',
      width: 200,
      ellipsis: true,
    },
    {
      title: '操作',
      key: 'action',
      width: 140,
      fixed: 'right' as const,
      render: (_: any, record: CourtReminder) => (
        <Space>
          <Button type="primary" icon={<EditOutlined />} size="small" onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Popconfirm title="确定要删除这条开庭提醒吗？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
            <Button danger icon={<DeleteOutlined />} size="small">
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Space style={{ marginBottom: 16, flexWrap: 'wrap' }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
          新增
        </Button>
        <Input
          placeholder="搜索案件名称/法院/原告/被告"
          style={{ width: 250 }}
          prefix={<SearchOutlined />}
          value={filters.keyword}
          onChange={(e) => setFilters({ ...filters, keyword: e.target.value })}
          onPressEnter={handleSearch}
        />
        <RangePicker
          value={filters.court_date_from && filters.court_date_to ? [dayjs(filters.court_date_from), dayjs(filters.court_date_to)] : null}
          onChange={(dates) => {
            setFilters({
              ...filters,
              court_date_from: dates?.[0]?.format('YYYY-MM-DD') || '',
              court_date_to: dates?.[1]?.format('YYYY-MM-DD') || '',
            });
          }}
          placeholder={['开庭日期起', '开庭日期止']}
        />
        <Button icon={<SearchOutlined />} onClick={handleSearch}>筛选</Button>
        <Button icon={<ReloadOutlined />} onClick={handleReset}>重置</Button>
      </Space>

      <Table
        columns={columns}
        dataSource={courtReminders || []}
        loading={isLoading}
        rowKey="id"
        pagination={{ pageSize: 20, showSizeChanger: true, showTotal: (total) => `共 ${total} 条` }}
        scroll={{ x: 1200 }}
      />

      <Modal
        title={editingRecord ? '编辑开庭提醒' : '新增开庭提醒'}
        open={modalVisible}
        onCancel={() => { setModalVisible(false); setEditingRecord(null); form.resetFields(); }}
        onOk={() => form.submit()}
        confirmLoading={createMutation.isLoading || updateMutation.isLoading}
        width={600}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="court_date" label="开庭日期" rules={[{ required: true, message: '请选择开庭日期' }]}>
            <DatePicker style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="court_name" label="审理法院">
            <Input placeholder="请输入审理法院" />
          </Form.Item>
          <Form.Item name="handler_id" label="承办人" rules={[{ required: true, message: '请选择承办人' }]}>
            <select style={{ width: '100%', padding: '4px 8px', border: '1px solid #d9d9d9', borderRadius: 4 }}>
              <option value="">请选择承办人</option>
              {users?.map((u) => (
                <option key={u.id} value={u.id}>{u.full_name}</option>
              ))}
            </select>
          </Form.Item>
          <Form.Item name="court_time" label="开庭时间">
            <Input placeholder="如 14:30" />
          </Form.Item>
          <Form.Item name="subject_amount" label="标的额">
            <InputNumber style={{ width: '100%' }} formatter={(value) => `¥ ${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')} parser={(value) => value!.replace(/\¥\s?|(,*)/g, '') as any} placeholder="请输入标的额" />
          </Form.Item>
          <Form.Item name="case_name" label="案件名称">
            <Input placeholder="请输入案件名称" />
          </Form.Item>
          <Form.Item name="plaintiff" label="原告">
            <Input placeholder="请输入原告" />
          </Form.Item>
          <Form.Item name="defendant" label="被告">
            <Input placeholder="请输入被告" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default CourtReminders;
