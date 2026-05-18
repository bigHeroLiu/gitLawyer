import React, { useState } from 'react';
import { Card, Table, Button, Space, Modal, Form, Input, message, Popconfirm } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { handlerApi } from '@/api';
import type { Handler } from '@/types';

const Handlers: React.FC = () => {
  const queryClient = useQueryClient();
  const [modalVisible, setModalVisible] = useState(false);
  const [editingHandler, setEditingHandler] = useState<Handler | null>(null);
  const [form] = Form.useForm();

  const { data: handlers = [], isLoading } = useQuery(
    ['handlers'],
    handlerApi.getHandlers
  );

  const createMutation = useMutation(handlerApi.createHandler, {
    onSuccess: () => {
      message.success('承办人创建成功');
      setModalVisible(false);
      form.resetFields();
      queryClient.invalidateQueries('handlers');
    },
    onError: (error: any) => {
      message.error(error.response?.data?.detail || '创建失败');
    },
  });

  const updateMutation = useMutation(
    ({ id, name }: { id: number; name: string }) => handlerApi.updateHandler(id, name),
    {
      onSuccess: () => {
        message.success('承办人更新成功');
        setModalVisible(false);
        form.resetFields();
        setEditingHandler(null);
        queryClient.invalidateQueries('handlers');
      },
      onError: (error: any) => {
        message.error(error.response?.data?.detail || '更新失败');
      },
    }
  );

  const deleteMutation = useMutation(handlerApi.deleteHandler, {
    onSuccess: () => {
      message.success('承办人删除成功');
      queryClient.invalidateQueries('handlers');
    },
    onError: () => {
      message.error('删除失败');
    },
  });

  const handleAdd = () => {
    setEditingHandler(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (record: Handler) => {
    setEditingHandler(record);
    form.setFieldsValue({ name: record.name });
    setModalVisible(true);
  };

  const handleDelete = (id: number) => {
    deleteMutation.mutate(id);
  };

  const handleOk = async () => {
    const values = await form.validateFields();
    if (editingHandler) {
      updateMutation.mutate({ id: editingHandler.id, name: values.name });
    } else {
      createMutation.mutate(values.name);
    }
  };

  const columns = [
    {
      title: '序号',
      key: 'index',
      width: 80,
      align: 'center' as const,
      render: (_: any, __: Handler, index: number) => index + 1,
    },
    {
      title: '承办人姓名',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => date ? new Date(date).toLocaleString('zh-CN') : '-',
    },
    {
      title: '操作',
      key: 'action',
      width: 200,
      align: 'center' as const,
      render: (_: any, record: Handler) => (
        <Space>
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Popconfirm
            title="确定要删除该承办人吗？"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <Card
      title="承办人管理"
      extra={
        <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
          新增承办人
        </Button>
      }
    >
      <Table
        columns={columns}
        dataSource={handlers}
        rowKey="id"
        loading={isLoading}
        pagination={false}
      />

      <Modal
        title={editingHandler ? '编辑承办人' : '新增承办人'}
        open={modalVisible}
        onOk={handleOk}
        onCancel={() => {
          setModalVisible(false);
          form.resetFields();
          setEditingHandler(null);
        }}
        confirmLoading={createMutation.isLoading || updateMutation.isLoading}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="name"
            label="承办人姓名"
            rules={[{ required: true, message: '请输入承办人姓名' }]}
          >
            <Input placeholder="请输入承办人姓名" />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
};

export default Handlers;
