import React, { useState } from 'react';
import { Table, Button, Modal, Form, Input, Select, message, Popconfirm } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { authApi, userApi } from '@/api';
import type { User } from '@/types';

const { Option } = Select;

const Users: React.FC = () => {
  const queryClient = useQueryClient();
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [editingUser, setEditingUser] = useState<User | null>(null);
  const [form] = Form.useForm();

  // 获取当前用户信息
  const { data: currentUser } = useQuery('currentUser', () => authApi.getCurrentUser());

  const isAdmin = currentUser?.role === '部门负责人';

  // 获取用户列表
  const { data: users, isLoading } = useQuery('users', () => userApi.getUsers());

  // 创建用户
  const createUserMutation = useMutation(userApi.createUser, {
    onSuccess: () => {
      message.success('用户创建成功');
      setIsModalVisible(false);
      form.resetFields();
      queryClient.invalidateQueries('users');
    },
    onError: () => {
      message.error('用户创建失败');
    },
  });

  // 更新用户
  const updateUserMutation = useMutation(userApi.updateUser, {
    onSuccess: () => {
      message.success('用户更新成功');
      setIsModalVisible(false);
      form.resetFields();
      setEditingUser(null);
      queryClient.invalidateQueries('users');
    },
    onError: () => {
      message.error('用户更新失败');
    },
  });

  // 删除用户
  const deleteUserMutation = useMutation(userApi.deleteUser, {
    onSuccess: () => {
      message.success('用户删除成功');
      queryClient.invalidateQueries('users');
    },
    onError: () => {
      message.error('用户删除失败');
    },
  });

  const showModal = (user?: User) => {
    if (user) {
      setEditingUser(user);
      form.setFieldsValue({
        username: user.username,
        full_name: user.full_name,
        role: user.role,
        department: user.department,
        email: user.email,
      });
    } else {
      setEditingUser(null);
      form.resetFields();
    }
    setIsModalVisible(true);
  };

  const handleOk = async () => {
    try {
      const values = await form.validateFields();
      if (editingUser) {
        updateUserMutation.mutate({ id: editingUser.id, ...values });
      } else {
        createUserMutation.mutate(values);
      }
    } catch (error) {
      console.error('Validation failed:', error);
    }
  };

  const handleCancel = () => {
    setIsModalVisible(false);
    form.resetFields();
    setEditingUser(null);
  };

  const handleDelete = (id: number) => {
    deleteUserMutation.mutate(id);
  };

  const columns = [
    {
      title: '账号',
      dataIndex: 'username',
      key: 'username',
    },
    {
      title: '姓名',
      dataIndex: 'full_name',
      key: 'full_name',
    },
    {
      title: '职务',
      dataIndex: 'role',
      key: 'role',
      render: (role: string) => {
        switch (role) {
          case '部门负责人':
            return '管理员';
          case '承办人':
            return '员工';
          case '管理层':
            return '管理层';
          default:
            return role;
        }
      },
    },
    {
      title: '部门',
      dataIndex: 'department',
      key: 'department',
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: User) => (
        <>
          <Button
            type="primary"
            icon={<EditOutlined />}
            size="small"
            style={{ marginRight: 8 }}
            onClick={() => showModal(record)}
          >
            编辑
          </Button>
          {isAdmin && (
            <Popconfirm
              title="确定要删除这个用户吗？"
              onConfirm={() => handleDelete(record.id)}
              okText="确定"
              cancelText="取消"
            >
              <Button danger icon={<DeleteOutlined />} size="small">
                删除
              </Button>
            </Popconfirm>
          )}
        </>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2>员工管理</h2>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => showModal()}>
          新增员工
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={users}
        rowKey="id"
        loading={isLoading}
        pagination={{ pageSize: 10 }}
      />

      <Modal
        title={editingUser ? '编辑员工' : '新增员工'}
        open={isModalVisible}
        onOk={handleOk}
        onCancel={handleCancel}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={{
            department: '法务部',
            role: '承办人',
          }}
        >
          <Form.Item
            name="username"
            label="账号"
            rules={[{ required: true, message: '请输入账号' }]}
          >
            <Input placeholder="请输入账号" />
          </Form.Item>

          {!editingUser && (
            <Form.Item
              name="password"
              label="密码"
              rules={[{ required: true, message: '请输入密码' }]}
            >
              <Input.Password placeholder="请输入密码" />
            </Form.Item>
          )}

          <Form.Item
            name="full_name"
            label="姓名"
            rules={[{ required: true, message: '请输入姓名' }]}
          >
            <Input placeholder="请输入姓名" />
          </Form.Item>

          <Form.Item
            name="role"
            label="职务"
            rules={[{ required: true, message: '请选择职务' }]}
          >
            <Select placeholder="请选择职务">
              <Option value="部门负责人">管理员</Option>
              <Option value="承办人">员工</Option>
              <Option value="管理层">管理层</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="department"
            label="部门"
            rules={[{ required: true, message: '请输入部门' }]}
          >
            <Input placeholder="请输入部门" />
          </Form.Item>

          <Form.Item
            name="email"
            label="邮箱"
            rules={[{ required: true, message: '请输入邮箱' }, { type: 'email', message: '请输入正确的邮箱格式' }]}
          >
            <Input placeholder="请输入邮箱" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Users;