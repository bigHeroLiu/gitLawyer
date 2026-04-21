import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Descriptions, Tag, Button, Space, Tabs, Table, Upload, message, Modal, Empty, Progress } from 'antd';
import { EditOutlined, ArrowLeftOutlined, UploadOutlined, DeleteOutlined, FileTextOutlined, PlayCircleOutlined, ReloadOutlined } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { caseApi, documentApi } from '@/api';
import type { CaseProgress, CaseDocument } from '@/types';
import dayjs from 'dayjs';
import * as diff from 'diff';

const CaseDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [uploading, setUploading] = useState(false);
  const [parseLoading, setParseLoading] = useState<number | null>(null);
  const [batchParseLoading, setBatchParseLoading] = useState(false);
  const [previewVisible, setPreviewVisible] = useState(false);
  const [previewContent, setPreviewContent] = useState<string>('');
  const [previewTitle, setPreviewTitle] = useState<string>('');

  const caseId = Number(id);

  const { data: caseData, isLoading } = useQuery(
    ['case', id],
    () => caseApi.getCase(caseId)
  );

  const { data: progressData } = useQuery(
    ['caseProgress', id],
    () => caseApi.getProgress(caseId)
  );

  const { data: documentsData, refetch: refetchDocuments } = useQuery(
    ['caseDocuments', id],
    () => documentApi.getCaseDocuments(caseId)
  );

  const uploadMutation = useMutation(
    (file: File) => documentApi.upload(caseId, file),
    {
      onSuccess: () => {
        message.success('文件上传成功');
      },
      onError: () => {
        message.error('上传失败');
      },
    }
  );

  const parseMutation = useMutation(
    (docId: number) => documentApi.parseDocument(docId),
    {
      onSuccess: (data) => {
        if (data.status === 'completed') {
          message.success('AI解析成功');
        } else {
          message.warning(data.message || '解析失败');
        }
        refetchDocuments();
      },
      onError: () => {
        message.error('解析请求失败');
      },
    }
  );

  const deleteMutation = useMutation(
    (docId: number) => documentApi.deleteDocument(docId),
    {
      onSuccess: () => {
        message.success('文档已删除');
        refetchDocuments();
      },
      onError: () => {
        message.error('删除失败');
      },
    }
  );

  const handleUpload = async (file: File) => {
    setUploading(true);
    try {
      await uploadMutation.mutateAsync(file);
    } finally {
      setUploading(false);
    }
    return false;
  };

  const handleMultipleUpload = async (file: File) => {
    setUploading(true);
    try {
      await uploadMutation.mutateAsync(file);
      refetchDocuments();
    } catch (error) {
      console.error('上传失败:', error);
    } finally {
      setUploading(false);
    }
    return false;
  };

  const handleParse = (docId: number) => {
    setParseLoading(docId);
    parseMutation.mutate(docId);
  };

  const handleBatchParse = async () => {
    const pendingDocs = documentsData?.filter(d => d.ai_parse_status === 'pending' || d.ai_parse_status === 'failed') || [];
    if (pendingDocs.length === 0) {
      message.info('没有待解析的文档');
      return;
    }

    setBatchParseLoading(true);
    let successCount = 0;
    let failCount = 0;

    for (const doc of pendingDocs) {
      try {
        await parseMutation.mutateAsync(doc.id);
        successCount++;
      } catch {
        failCount++;
      }
    }

    setBatchParseLoading(false);
    refetchDocuments();

    if (failCount === 0) {
      message.success(`成功解析 ${successCount} 个文档`);
    } else {
      message.warning(`成功 ${successCount} 个，失败 ${failCount} 个`);
    }
  };

  const handlePreview = (doc: CaseDocument) => {
    if (doc.ai_parse_result) {
      try {
        const result = JSON.parse(doc.ai_parse_result);
        setPreviewContent(JSON.stringify(result, null, 2));
      } catch {
        setPreviewContent(doc.ai_parse_result);
      }
      setPreviewTitle(doc.document_name);
      setPreviewVisible(true);
    }
  };

  const getRiskColor = (level: string) => {
    return level === '重大' ? 'red' : level === '普通' ? 'blue' : 'green';
  };

  const renderDiff = (previous: string | undefined, current: string) => {
    if (!previous) return current;
    
    const changes = diff.diffWords(previous, current);
    return (
      <div>
        {changes.map((part: any, index: number) => (
          <span
            key={index}
            style={{
              backgroundColor: part.added ? '#e6f7ff' : part.removed ? '#fff1f0' : 'transparent',
              textDecoration: part.removed ? 'line-through' : 'none',
            }}
          >
            {part.value}
          </span>
        ))}
      </div>
    );
  };

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return '-';
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const getParseStatusTag = (doc: CaseDocument) => {
    switch (doc.ai_parse_status) {
      case 'pending':
        return <Tag>待解析</Tag>;
      case 'processing':
        return <Tag color="processing">解析中</Tag>;
      case 'completed':
        return <Tag color="success">已解析</Tag>;
      case 'failed':
        return <Tag color="error">解析失败</Tag>;
      default:
        return <Tag>{doc.ai_parse_status}</Tag>;
    }
  };

  const pendingCount = documentsData?.filter(d => d.ai_parse_status === 'pending' || d.ai_parse_status === 'failed').length || 0;

  const documentColumns = [
    {
      title: '文档名称',
      dataIndex: 'document_name',
      key: 'document_name',
      render: (name: string, record: CaseDocument) => (
        <Space>
          <FileTextOutlined />
          <a onClick={() => handlePreview(record)}>{name}</a>
        </Space>
      ),
    },
    {
      title: '类型',
      dataIndex: 'document_type',
      key: 'document_type',
      width: 80,
      render: (type: string) => <Tag>{type || '-'}</Tag>,
    },
    {
      title: '大小',
      dataIndex: 'file_size',
      key: 'file_size',
      width: 100,
      render: (size: number) => formatFileSize(size),
    },
    {
      title: '解析状态',
      key: 'parse_status',
      width: 100,
      render: (_: any, record: CaseDocument) => getParseStatusTag(record),
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (date: string) => dayjs(date).format('YYYY-MM-DD HH:mm'),
    },
    {
      title: '操作',
      key: 'action',
      width: 180,
      render: (_: any, record: CaseDocument) => (
        <Space>
          {record.ai_parse_status !== 'processing' && (
            <Button 
              type="link" 
              size="small" 
              icon={<PlayCircleOutlined />}
              onClick={() => handleParse(record.id)}
              loading={parseLoading === record.id}
            >
              解析
            </Button>
          )}
          <Button 
            type="link" 
            size="small" 
            danger 
            icon={<DeleteOutlined />}
            onClick={() => Modal.confirm({
              title: '确认删除',
              content: `确定要删除 "${record.document_name}" 吗？`,
              onOk: () => deleteMutation.mutate(record.id),
            })}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ];

  const progressColumns = [
    {
      title: '日期',
      dataIndex: 'progress_date',
      key: 'progress_date',
      width: 120,
      render: (date: string) => dayjs(date).format('YYYY-MM-DD'),
    },
    {
      title: '阶段',
      dataIndex: 'stage',
      key: 'stage',
      width: 100,
      render: (stage: string) => stage ? <Tag color="purple">{stage}</Tag> : '-',
    },
    {
      title: '进展内容',
      dataIndex: 'content',
      key: 'content',
      render: (content: string, record: CaseProgress) => 
        renderDiff(record.previous_content, content),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (date: string) => dayjs(date).format('YYYY-MM-DD HH:mm:ss'),
    },
  ];

  if (isLoading) return <div>加载中...</div>;

  return (
    <div>
      <Card>
        <Space style={{ marginBottom: 16 }}>
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/cases')}>
            返回列表
          </Button>
          <Button
            type="primary"
            icon={<EditOutlined />}
            onClick={() => navigate(`/cases/${id}/edit`)}
          >
            编辑
          </Button>
        </Space>

        <Tabs
          items={[
            {
              key: 'basic',
              label: '基本信息',
              children: (
                <Descriptions bordered column={2}>
                  <Descriptions.Item label="案件编号">{caseData?.case_number}</Descriptions.Item>
                  <Descriptions.Item label="案件名称">{caseData?.case_name}</Descriptions.Item>
                  <Descriptions.Item label="案件类型">
                    <Tag>{caseData?.case_type}</Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="风险等级">
                    <Tag color={getRiskColor(caseData?.risk_level || '')}>
                      {caseData?.risk_level}
                    </Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="案件阶段">
                    <Tag color="purple">{caseData?.stage}</Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="法院">{caseData?.court_name || '-'}</Descriptions.Item>
                  <Descriptions.Item label="案号">{caseData?.case_number_court || '-'}</Descriptions.Item>
                  <Descriptions.Item label="原告">{caseData?.plaintiff || '-'}</Descriptions.Item>
                  <Descriptions.Item label="被告">{caseData?.defendant || '-'}</Descriptions.Item>
                  <Descriptions.Item label="第三人">{caseData?.third_party || '-'}</Descriptions.Item>
                  <Descriptions.Item label="标的额">
                    {caseData?.subject_amount ? `¥${caseData.subject_amount.toLocaleString()}` : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="索赔金额">
                    {caseData?.claim_amount ? `¥${caseData.claim_amount.toLocaleString()}` : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="回款金额">
                    {caseData?.recovery_amount ? `¥${caseData.recovery_amount.toLocaleString()}` : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="立案日期">
                    {caseData?.filing_date ? dayjs(caseData.filing_date).format('YYYY-MM-DD') : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="一审日期">
                    {caseData?.first_instance_date ? dayjs(caseData.first_instance_date).format('YYYY-MM-DD') : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="二审日期">
                    {caseData?.second_instance_date ? dayjs(caseData.second_instance_date).format('YYYY-MM-DD') : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="再审日期">
                    {caseData?.retrial_date ? dayjs(caseData.retrial_date).format('YYYY-MM-DD') : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="执行日期">
                    {caseData?.execution_date ? dayjs(caseData.execution_date).format('YYYY-MM-DD') : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="结案日期">
                    {caseData?.closed_date ? dayjs(caseData.closed_date).format('YYYY-MM-DD') : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="律师">{caseData?.lawyer_name || '-'}</Descriptions.Item>
                  <Descriptions.Item label="律所">{caseData?.lawyer_firm || '-'}</Descriptions.Item>
                  <Descriptions.Item label="律师费">
                    {caseData?.lawyer_fee ? `¥${caseData.lawyer_fee.toLocaleString()}` : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="案件摘要" span={2}>
                    {caseData?.summary || '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="当前状态" span={2}>
                    {caseData?.current_status || '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="下一步行动" span={2}>
                    {caseData?.next_action || '-'}
                  </Descriptions.Item>
                </Descriptions>
              ),
            },
            {
              key: 'deadlines',
              label: '期限管理',
              children: (
                <Descriptions bordered column={2}>
                  <Descriptions.Item label="举证期限">
                    {caseData?.evidence_deadline ? (
                      <Space>
                        {dayjs(caseData.evidence_deadline).format('YYYY-MM-DD')}
                        <Tag color={
                          dayjs(caseData.evidence_deadline).diff(dayjs(), 'day') <= 0 ? 'red' :
                          dayjs(caseData.evidence_deadline).diff(dayjs(), 'day') <= 3 ? 'orange' :
                          dayjs(caseData.evidence_deadline).diff(dayjs(), 'day') <= 7 ? 'yellow' : 'green'
                        }>
                          {dayjs(caseData.evidence_deadline).diff(dayjs(), 'day') <= 0 
                            ? `已逾期${Math.abs(dayjs(caseData.evidence_deadline).diff(dayjs(), 'day'))}天`
                            : `剩余${dayjs(caseData.evidence_deadline).diff(dayjs(), 'day')}天`
                          }
                        </Tag>
                      </Space>
                    ) : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="上诉期限">
                    {caseData?.appeal_deadline ? (
                      <Space>
                        {dayjs(caseData.appeal_deadline).format('YYYY-MM-DD')}
                        <Tag color={
                          dayjs(caseData.appeal_deadline).diff(dayjs(), 'day') <= 0 ? 'red' :
                          dayjs(caseData.appeal_deadline).diff(dayjs(), 'day') <= 3 ? 'orange' :
                          dayjs(caseData.appeal_deadline).diff(dayjs(), 'day') <= 7 ? 'yellow' : 'green'
                        }>
                          {dayjs(caseData.appeal_deadline).diff(dayjs(), 'day') <= 0 
                            ? `已逾期${Math.abs(dayjs(caseData.appeal_deadline).diff(dayjs(), 'day'))}天`
                            : `剩余${dayjs(caseData.appeal_deadline).diff(dayjs(), 'day')}天`
                          }
                        </Tag>
                      </Space>
                    ) : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="再审申请期限">
                    {caseData?.retrial_deadline ? (
                      <Space>
                        {dayjs(caseData.retrial_deadline).format('YYYY-MM-DD')}
                        <Tag color={
                          dayjs(caseData.retrial_deadline).diff(dayjs(), 'day') <= 0 ? 'red' :
                          dayjs(caseData.retrial_deadline).diff(dayjs(), 'day') <= 3 ? 'orange' :
                          dayjs(caseData.retrial_deadline).diff(dayjs(), 'day') <= 7 ? 'yellow' : 'green'
                        }>
                          {dayjs(caseData.retrial_deadline).diff(dayjs(), 'day') <= 0 
                            ? `已逾期${Math.abs(dayjs(caseData.retrial_deadline).diff(dayjs(), 'day'))}天`
                            : `剩余${dayjs(caseData.retrial_deadline).diff(dayjs(), 'day')}天`
                          }
                        </Tag>
                      </Space>
                    ) : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="申请执行期限">
                    {caseData?.execution_deadline ? (
                      <Space>
                        {dayjs(caseData.execution_deadline).format('YYYY-MM-DD')}
                        <Tag color={
                          dayjs(caseData.execution_deadline).diff(dayjs(), 'day') <= 0 ? 'red' :
                          dayjs(caseData.execution_deadline).diff(dayjs(), 'day') <= 3 ? 'orange' :
                          dayjs(caseData.execution_deadline).diff(dayjs(), 'day') <= 7 ? 'yellow' : 'green'
                        }>
                          {dayjs(caseData.execution_deadline).diff(dayjs(), 'day') <= 0 
                            ? `已逾期${Math.abs(dayjs(caseData.execution_deadline).diff(dayjs(), 'day'))}天`
                            : `剩余${dayjs(caseData.execution_deadline).diff(dayjs(), 'day')}天`
                          }
                        </Tag>
                      </Space>
                    ) : '-'}
                  </Descriptions.Item>
                </Descriptions>
              ),
            },
            {
              key: 'documents',
              label: `附件管理 (${documentsData?.length || 0})`,
              children: (
                <div>
                  <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Space>
                      <Upload
                        multiple
                        beforeUpload={handleMultipleUpload}
                        showUploadList={false}
                        accept=".pdf,.doc,.docx,.txt,.xls,.xlsx,.jpg,.jpeg,.png"
                      >
                        <Button type="primary" icon={<UploadOutlined />} loading={uploading}>
                          批量上传附件
                        </Button>
                      </Upload>
                      <Button 
                        icon={<ReloadOutlined />} 
                        onClick={handleBatchParse}
                        loading={batchParseLoading}
                        disabled={pendingCount === 0}
                      >
                        批量AI解析 ({pendingCount})
                      </Button>
                    </Space>
                    <span style={{ color: '#888' }}>
                      支持 PDF、Word、Excel、TXT、图片等格式
                    </span>
                  </div>
                  <Table
                    columns={documentColumns}
                    dataSource={documentsData}
                    rowKey="id"
                    pagination={{ pageSize: 10 }}
                    locale={{ emptyText: <Empty description="暂无附件，请上传" /> }}
                  />
                </div>
              ),
            },
            {
              key: 'progress',
              label: '案件进展',
              children: (
                <Table
                  columns={progressColumns}
                  dataSource={progressData}
                  rowKey="id"
                  pagination={false}
                />
              ),
            },
          ]}
        />
      </Card>

      <Modal
        title={`AI解析结果 - ${previewTitle}`}
        open={previewVisible}
        onCancel={() => setPreviewVisible(false)}
        footer={[
          <Button key="close" onClick={() => setPreviewVisible(false)}>
            关闭
          </Button>,
        ]}
        width={800}
      >
        <pre style={{ 
          background: '#f5f5f5', 
          padding: 16, 
          borderRadius: 4,
          maxHeight: 500,
          overflow: 'auto',
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-word'
        }}>
          {previewContent}
        </pre>
      </Modal>
    </div>
  );
};

export default CaseDetail;
