import React, { useState, useEffect } from 'react';
import { Card, Form, Input, Button, InputNumber, message, Space, Divider, Alert, Table, Tag, Modal, Select, Popconfirm } from 'antd';
import { MailOutlined, SendOutlined, SaveOutlined, PlusOutlined, DeleteOutlined, TeamOutlined } from '@ant-design/icons';
import { settingsApi, EmailConfig } from '@/api';

interface Recipient {
  email: string;
  name: string;
  role: string;
  is_active: boolean;
  key?: string;
}

const Settings: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [testing, setTesting] = useState(false);
  const [config, setConfig] = useState<EmailConfig | null>(null);
  const [recipients, setRecipients] = useState<Recipient[]>([]);
  const [recipientModalVisible, setRecipientModalVisible] = useState(false);
  const [editingRecipient, setEditingRecipient] = useState<Recipient | null>(null);
  const [recipientForm] = Form.useForm();

  useEffect(() => {
    loadConfig();
    loadRecipients();
  }, []);

  const loadConfig = async () => {
    try {
      const data = await settingsApi.getEmailConfig();
      setConfig(data);
      form.setFieldsValue({
        smtp_host: data.smtp_host,
        smtp_port: data.smtp_port,
        smtp_user: data.smtp_user,
        smtp_password: data.smtp_password,
        emails_from_email: data.emails_from_email,
        emails_from_name: data.emails_from_name,
      });
    } catch (error) {
      message.error('加载配置失败');
    }
  };

  const loadRecipients = async () => {
    try {
      const data = await settingsApi.getEmailRecipients();
      setRecipients(data.map((r: any, index: number) => ({ ...r, key: r.email || index })));
    } catch (error) {
      message.error('加载收件人失败');
    }
  };

  const handleSave = async (values: any) => {
    setLoading(true);
    try {
      await settingsApi.saveEmailConfig(values);
      message.success('配置保存成功！请重启后端服务使配置生效');
    } catch (error) {
      message.error('保存失败');
    } finally {
      setLoading(false);
    }
  };

  const handleTest = async () => {
    const values = form.getFieldsValue(['smtp_host', 'smtp_user', 'smtp_password']);
    if (!values.smtp_host || !values.smtp_user || !values.smtp_password) {
      message.warning('请先填写完整的SMTP配置');
      return;
    }

    const testEmail = form.getFieldValue('test_email');
    if (!testEmail) {
      message.warning('请输入测试收件邮箱');
      return;
    }

    setTesting(true);
    try {
      const result = await settingsApi.testEmail(testEmail);
      if (result.success) {
        message.success(result.message);
      } else {
        message.error(result.message);
      }
    } catch (error: any) {
      message.error(error?.response?.data?.message || '测试失败');
    } finally {
      setTesting(false);
    }
  };

  const handleSaveRecipients = async () => {
    try {
      const activeRecipients = recipients.filter(r => r.is_active);
      await settingsApi.saveEmailRecipients(activeRecipients);
      message.success('收件人保存成功');
    } catch (error) {
      message.error('保存收件人失败');
    }
  };

  const handleTestToRecipients = async () => {
    if (recipients.filter(r => r.is_active).length === 0) {
      message.warning('请先添加收件人');
      return;
    }
    setTesting(true);
    try {
      const result = await settingsApi.testEmailToRecipients();
      if (result.success) {
        message.success(result.message);
      } else {
        message.error(result.message);
      }
    } catch (error: any) {
      message.error(error?.response?.data?.message || '发送失败');
    } finally {
      setTesting(false);
    }
  };

  const handleAddRecipient = () => {
    setEditingRecipient(null);
    recipientForm.resetFields();
    setRecipientModalVisible(true);
  };

  const handleEditRecipient = (record: Recipient) => {
    setEditingRecipient(record);
    recipientForm.setFieldsValue(record);
    setRecipientModalVisible(true);
  };

  const handleDeleteRecipient = (email: string) => {
    setRecipients(recipients.filter(r => r.email !== email));
  };

  const handleRecipientSubmit = async () => {
    try {
      const values = await recipientForm.validateFields();
      if (editingRecipient) {
        setRecipients(recipients.map(r => r.email === editingRecipient.email ? { ...values, key: values.email } : r));
      } else {
        if (recipients.find(r => r.email === values.email)) {
          message.warning('该邮箱已存在');
          return;
        }
        setRecipients([...recipients, { ...values, key: values.email }]);
      }
      setRecipientModalVisible(false);
    } catch (error) {
      // validation error
    }
  };

  const recipientColumns = [
    {
      title: '姓名',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      render: (role: string) => {
        const roleMap: Record<string, { color: string; text: string }> = {
          '部门负责人': { color: 'red', text: '部门负责人' },
          '法务专员': { color: 'blue', text: '法务专员' },
          '律师': { color: 'green', text: '律师' },
          '其他': { color: 'default', text: '其他' },
        };
        const config = roleMap[role] || roleMap['其他'];
        return <Tag color={config.color}>{config.text}</Tag>;
      },
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (isActive: boolean) => (
        <Tag color={isActive ? 'green' : 'default'}>{isActive ? '启用' : '禁用'}</Tag>
      ),
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: Recipient) => (
        <Space>
          <Button type="link" size="small" onClick={() => handleEditRecipient(record)}>编辑</Button>
          <Popconfirm title="确定删除?" onConfirm={() => handleDeleteRecipient(record.email)}>
            <Button type="link" size="small" danger>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ maxWidth: 900, margin: '0 auto' }}>
      <Card title={<><MailOutlined /> 邮件服务器配置</>}>
        <Alert
          message="配置说明"
          description="配置SMTP服务器后，系统将在案件到期前自动发送邮件提醒给收件人列表中的人员。配置完成后请重启后端服务。"
          type="info"
          showIcon
          style={{ marginBottom: 24 }}
        />

        <Form
          form={form}
          layout="vertical"
          onFinish={handleSave}
        >
          <Divider orientation="left">SMTP服务器</Divider>
          
          <Form.Item
            label="SMTP服务器地址"
            name="smtp_host"
            rules={[{ required: true, message: '请输入SMTP服务器地址' }]}
          >
            <Input placeholder="如: smtp.exmail.qq.com" />
          </Form.Item>

          <Form.Item
            label="SMTP端口"
            name="smtp_port"
            rules={[{ required: true, message: '请输入SMTP端口' }]}
          >
            <InputNumber min={1} max={65535} defaultValue={587} style={{ width: '100%' }} />
          </Form.Item>

          <Form.Item
            label="邮箱账号"
            name="smtp_user"
            rules={[{ required: true, message: '请输入邮箱账号' }]}
          >
            <Input placeholder="如: evan@manwahgroup.com" />
          </Form.Item>

          <Form.Item
            label="邮箱密码"
            name="smtp_password"
            rules={[{ required: true, message: '请输入邮箱密码或授权码' }]}
          >
            <Input.Password placeholder="请输入密码或授权码" />
          </Form.Item>

          <Divider orientation="left">发件人设置</Divider>

          <Form.Item
            label="发件人邮箱"
            name="emails_from_email"
            rules={[
              { required: true, message: '请输入发件人邮箱' },
              { type: 'email', message: '请输入有效的邮箱地址' }
            ]}
          >
            <Input placeholder="如: evan@manwahgroup.com" />
          </Form.Item>

          <Form.Item
            label="发件人名称"
            name="emails_from_name"
          >
            <Input placeholder="如: 法务台账系统" />
          </Form.Item>

          <Divider orientation="left">测试发送</Divider>

          <Form.Item
            label="测试收件邮箱"
            name="test_email"
          >
            <Input placeholder="输入一个邮箱地址用于测试" />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button 
                type="primary" 
                htmlType="submit" 
                icon={<SaveOutlined />}
                loading={loading}
              >
                保存配置
              </Button>
              <Button 
                icon={<SendOutlined />}
                onClick={handleTest}
                loading={testing}
              >
                发送测试邮件
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>

      <Card 
        title={<><TeamOutlined /> 邮件收件人管理</>} 
        style={{ marginTop: 16 }}
        extra={
          <Space>
            <Button type="primary" icon={<PlusOutlined />} onClick={handleAddRecipient}>
              添加收件人
            </Button>
            <Button icon={<SaveOutlined />} onClick={handleSaveRecipients}>
              保存收件人
            </Button>
            <Button icon={<SendOutlined />} onClick={handleTestToRecipients} loading={testing}>
              群发测试
            </Button>
          </Space>
        }
      >
        <Alert
          message="收件人说明"
          description="添加需要接收案件提醒的人员，案件到期前会自动发送邮件通知。保存后需重启后端服务生效。"
          type="info"
          showIcon
          style={{ marginBottom: 16 }}
        />

        <Table
          columns={recipientColumns}
          dataSource={recipients}
          pagination={false}
          locale={{ emptyText: '暂无收件人，请点击"添加收件人"按钮添加' }}
        />
      </Card>

      <Card title="常用SMTP配置参考" style={{ marginTop: 16 }}>
        <div style={{ fontSize: 14, color: '#666' }}>
          <p><strong>腾讯企业邮箱:</strong> smtp.exmail.qq.com (端口 587)</p>
          <p><strong>QQ邮箱:</strong> smtp.qq.com (端口 587)</p>
          <p><strong>163邮箱:</strong> smtp.163.com (端口 587)</p>
          <p><strong>126邮箱:</strong> smtp.126.com (端口 587)</p>
          <p><strong>Gmail:</strong> smtp.gmail.com (端口 587，需要启用两步验证)</p>
          <p style={{ marginTop: 8, color: '#1890ff' }}>注意: 如果使用QQ邮箱或网易邮箱，需要使用授权码而不是登录密码</p>
        </div>
      </Card>

      <Modal
        title={editingRecipient ? '编辑收件人' : '添加收件人'}
        open={recipientModalVisible}
        onOk={handleRecipientSubmit}
        onCancel={() => setRecipientModalVisible(false)}
      >
        <Form form={recipientForm} layout="vertical">
          <Form.Item
            label="姓名"
            name="name"
            rules={[{ required: true, message: '请输入姓名' }]}
          >
            <Input placeholder="请输入收件人姓名" />
          </Form.Item>
          <Form.Item
            label="邮箱"
            name="email"
            rules={[
              { required: true, message: '请输入邮箱' },
              { type: 'email', message: '请输入有效的邮箱地址' }
            ]}
          >
            <Input placeholder="请输入收件人邮箱" disabled={!!editingRecipient} />
          </Form.Item>
          <Form.Item
            label="角色"
            name="role"
            rules={[{ required: true, message: '请选择角色' }]}
          >
            <Select placeholder="请选择角色">
              <Select.Option value="部门负责人">部门负责人</Select.Option>
              <Select.Option value="法务专员">法务专员</Select.Option>
              <Select.Option value="律师">律师</Select.Option>
              <Select.Option value="其他">其他</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item
            label="状态"
            name="is_active"
            initialValue={true}
          >
            <Select>
              <Select.Option value={true}>启用</Select.Option>
              <Select.Option value={false}>禁用</Select.Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Settings;
