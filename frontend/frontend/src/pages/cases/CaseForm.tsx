import React, { useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Form, Input, Select, DatePicker, InputNumber, Button, Space, message, Divider } from 'antd';
import { SaveOutlined, ArrowLeftOutlined } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { caseApi, handlerApi } from '@/api';
import type { Case, Handler } from '@/types';
import dayjs from 'dayjs';

const { TextArea } = Input;
const { Option } = Select;

const CaseForm: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [form] = Form.useForm();
  const isEdit = !!id;

  const { data: caseData } = useQuery(
    ['case', id],
    () => caseApi.getCase(Number(id)),
    { enabled: isEdit }
  );

  const { data: handlers = [] } = useQuery(
    ['handlers'],
    handlerApi.getHandlers
  );

  useEffect(() => {
    if (caseData) {
      form.setFieldsValue({
        ...caseData,
        filing_date: caseData.filing_date ? dayjs(caseData.filing_date) : null,
        first_instance_date: caseData.first_instance_date ? dayjs(caseData.first_instance_date) : null,
        second_instance_date: caseData.second_instance_date ? dayjs(caseData.second_instance_date) : null,
        retrial_date: caseData.retrial_date ? dayjs(caseData.retrial_date) : null,
        execution_date: caseData.execution_date ? dayjs(caseData.execution_date) : null,
        closed_date: caseData.closed_date ? dayjs(caseData.closed_date) : null,
        handlers: caseData.handlers ? JSON.parse(caseData.handlers) : [],
      });
    }
  }, [caseData, form]);

  const createMutation = useMutation(caseApi.createCase, {
    onSuccess: () => {
      message.success('案件创建成功');
      queryClient.invalidateQueries('cases');
      navigate('/cases');
    },
    onError: () => {
      message.error('创建失败');
    },
  });

  const updateMutation = useMutation(
    (data: Partial<Case>) => caseApi.updateCase(Number(id), data),
    {
      onSuccess: () => {
        message.success('案件更新成功');
        queryClient.invalidateQueries(['case', id]);
        queryClient.invalidateQueries('cases');
        navigate(`/cases/${id}`);
      },
      onError: () => {
        message.error('更新失败');
      },
    }
  );

  const handleSubmit = async (values: any) => {
    const data = {
      ...values,
      filing_date: values.filing_date?.format('YYYY-MM-DD'),
      first_instance_date: values.first_instance_date?.format('YYYY-MM-DD'),
      second_instance_date: values.second_instance_date?.format('YYYY-MM-DD'),
      retrial_date: values.retrial_date?.format('YYYY-MM-DD'),
      execution_date: values.execution_date?.format('YYYY-MM-DD'),
      closed_date: values.closed_date?.format('YYYY-MM-DD'),
      handlers: values.handlers && values.handlers.length > 0 ? JSON.stringify(values.handlers) : null,
    };

    if (isEdit) {
      updateMutation.mutate(data);
    } else {
      createMutation.mutate(data);
    }
  };

  return (
    <Card title={isEdit ? '编辑案件' : '新建案件'}>
      <Form
        form={form}
        layout="vertical"
        onFinish={handleSubmit}
        initialValues={{
          case_type: '诉讼-非经销商',
          risk_level: '普通',
          stage: '立案',
          subject_amount: 0,
          claim_amount: 0,
          recovery_amount: 0,
          lawyer_fee: 0,
          is_manual_major: false,
        }}
      >
        <Divider>基本信息</Divider>
        
        <Form.Item
          name="case_number"
          label="案件编号"
          rules={[{ required: true, message: '请输入案件编号' }]}
        >
          <Input placeholder="请输入案件编号" />
        </Form.Item>

        <Form.Item
          name="case_name"
          label="案件名称"
          rules={[{ required: true, message: '请输入案件名称' }]}
        >
          <Input placeholder="请输入案件名称" />
        </Form.Item>

        <Form.Item
          name="case_type"
          label="案件类型"
          rules={[{ required: true, message: '请选择案件类型' }]}
        >
          <Select placeholder="请选择案件类型">
            <Option value="非诉">非诉</Option>
            <Option value="诉讼-非经销商">诉讼-非经销商</Option>
            <Option value="诉讼-经销商">诉讼-经销商</Option>
            <Option value="诉讼-劳动">诉讼-劳动</Option>
            <Option value="知识产权">知识产权</Option>
          </Select>
        </Form.Item>

        <Form.Item
          name="risk_level"
          label="风险等级"
          rules={[{ required: true, message: '请选择风险等级' }]}
        >
          <Select placeholder="请选择风险等级">
            <Option value="重大">重大</Option>
            <Option value="普通">普通</Option>
            <Option value="小额">小额</Option>
          </Select>
        </Form.Item>

        <Form.Item
          name="stage"
          label="案件阶段"
          rules={[{ required: true, message: '请选择案件阶段' }]}
        >
          <Select placeholder="请选择案件阶段">
            <Option value="立案">立案</Option>
            <Option value="一审">一审</Option>
            <Option value="二审">二审</Option>
            <Option value="再审">再审</Option>
            <Option value="执行">执行</Option>
            <Option value="已结案">已结案</Option>
          </Select>
        </Form.Item>

        <Form.Item name="is_manual_major" label="手工标记为重大案件" valuePropName="checked">
          <Select>
            <Option value={true}>是</Option>
            <Option value={false}>否</Option>
          </Select>
        </Form.Item>

        <Divider>当事人信息</Divider>

        <Form.Item name="court_name" label="法院">
          <Input placeholder="请输入法院名称" />
        </Form.Item>

        <Form.Item name="case_number_court" label="案号">
          <Input placeholder="请输入案号" />
        </Form.Item>

        <Form.Item name="plaintiff" label="原告">
          <TextArea rows={2} placeholder="请输入原告信息" />
        </Form.Item>

        <Form.Item name="defendant" label="被告">
          <TextArea rows={2} placeholder="请输入被告信息" />
        </Form.Item>

        <Form.Item name="third_party" label="第三人">
          <TextArea rows={2} placeholder="请输入第三人信息" />
        </Form.Item>

        <Divider>金额信息</Divider>

        <Form.Item name="subject_amount" label="标的额">
          <InputNumber
            style={{ width: '100%' }}
            formatter={value => `¥ ${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
            parser={value => value!.replace(/\¥\s?|(,*)/g, '') as any}
            placeholder="请输入标的额"
          />
        </Form.Item>

        <Form.Item name="claim_amount" label="索赔金额">
          <InputNumber
            style={{ width: '100%' }}
            formatter={value => `¥ ${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
            parser={value => value!.replace(/\¥\s?|(,*)/g, '') as any}
            placeholder="请输入索赔金额"
          />
        </Form.Item>

        <Form.Item name="recovery_amount" label="回款金额">
          <InputNumber
            style={{ width: '100%' }}
            formatter={value => `¥ ${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
            parser={value => value!.replace(/\¥\s?|(,*)/g, '') as any}
            placeholder="请输入回款金额"
          />
        </Form.Item>

        <Divider>日期信息</Divider>

        <Form.Item name="filing_date" label="立案日期">
          <DatePicker style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="first_instance_date" label="一审日期">
          <DatePicker style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="second_instance_date" label="二审日期">
          <DatePicker style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="retrial_date" label="再审日期">
          <DatePicker style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="execution_date" label="执行日期">
          <DatePicker style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="closed_date" label="结案日期">
          <DatePicker style={{ width: '100%' }} />
        </Form.Item>

        <Divider>费用信息</Divider>

        <Form.Item name="lawyer_fee" label="律师费">
          <InputNumber
            style={{ width: '100%' }}
            formatter={value => `¥ ${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
            parser={value => value!.replace(/\¥\s?|(,*)/g, '') as any}
            placeholder="请输入律师费"
          />
        </Form.Item>

        <Form.Item name="handlers" label="承办人">
          <Select
            mode="multiple"
            placeholder="请选择承办人（可多选）"
            allowClear
            maxTagCount="responsive"
          >
            {handlers.map((h: Handler) => (
              <Option key={h.id} value={h.name}>{h.name}</Option>
            ))}
          </Select>
        </Form.Item>

        <Form.Item name="property_preservation" label="财产保全">
          <TextArea rows={4} placeholder="请输入财产保全信息，如保全金额、保全法院、保全裁定号等" />
        </Form.Item>

        <Divider>其他信息</Divider>

        <Form.Item name="summary" label="案件摘要">
          <TextArea rows={4} placeholder="请输入案件摘要" />
        </Form.Item>

        <Form.Item name="current_status" label="当前状态">
          <TextArea rows={4} placeholder="请输入当前状态" />
        </Form.Item>

        <Form.Item name="next_action" label="下一步行动">
          <TextArea rows={4} placeholder="请输入下一步行动" />
        </Form.Item>

        <Form.Item>
          <Space>
            <Button
              type="primary"
              htmlType="submit"
              icon={<SaveOutlined />}
              loading={createMutation.isLoading || updateMutation.isLoading}
            >
              {isEdit ? '更新' : '创建'}
            </Button>
            <Button icon={<ArrowLeftOutlined />} onClick={() => navigate(-1)}>
              返回
            </Button>
          </Space>
        </Form.Item>
      </Form>
    </Card>
  );
};

export default CaseForm;
