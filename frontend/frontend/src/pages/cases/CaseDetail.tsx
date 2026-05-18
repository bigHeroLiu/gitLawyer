import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Descriptions, Tag, Button, Space, Tabs, Table, Upload, message, Modal, Empty, Select } from 'antd';
import { EditOutlined, ArrowLeftOutlined, UploadOutlined, DeleteOutlined, FileTextOutlined, DownloadOutlined, EyeOutlined } from '@ant-design/icons';
import { useQuery, useMutation } from 'react-query';
import { caseApi, documentApi } from '@/api';
import type { CaseDocument } from '@/types';
import dayjs from 'dayjs';

const CaseDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [uploading, setUploading] = useState(false);
  const [uploadCategory, setUploadCategory] = useState('法院文书');
  const [previewVisible, setPreviewVisible] = useState(false);
  const [previewTitle, setPreviewTitle] = useState('');
  const [previewUrl, setPreviewUrl] = useState('');
  const [previewType, setPreviewType] = useState<'pdf' | 'image' | 'text' | 'unsupported'>('pdf');
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewDocId, setPreviewDocId] = useState<number | null>(null);

  const caseId = Number(id);

  const { data: caseData, isLoading } = useQuery(
    ['case', id],
    () => caseApi.getCase(caseId)
  );

  const { data: documentsData, refetch: refetchDocuments } = useQuery(
    ['caseDocuments', id],
    () => documentApi.getCaseDocuments(caseId)
  );

  const uploadMutation = useMutation(
    (file: File) => documentApi.upload(caseId, file, undefined, uploadCategory),
    {
      onSuccess: () => {
        message.success('文件上传成功');
        refetchDocuments();
      },
      onError: () => {
        message.error('上传失败');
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

  const getPreviewType = (doc: CaseDocument): 'pdf' | 'image' | 'text' | 'unsupported' => {
    const ext = (doc.file_extension || '').toLowerCase();
    if (['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'].includes(ext)) return 'image';
    if (ext === '.pdf') return 'pdf';
    if (['.txt'].includes(ext)) return 'text';
    return 'unsupported';
  };

  const handlePreview = async (doc: CaseDocument) => {
    setPreviewTitle(doc.document_name);
    setPreviewDocId(doc.id);
    setPreviewLoading(true);
    setPreviewVisible(true);
    const type = getPreviewType(doc);
    setPreviewType(type);
    const url = documentApi.getDownloadUrl(doc.id);
    setPreviewUrl(url);
    setPreviewLoading(false);
  };

  const handleDownload = async (doc: CaseDocument) => {
    try {
      const blob = await documentApi.downloadDocument(doc.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = doc.document_name;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      message.error('下载失败');
    }
  };

  const getRiskColor = (level: string) => {
    return level === '重大' ? 'red' : level === '普通' ? 'blue' : 'green';
  };

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return '-';
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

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
          <Button 
            type="link" 
            size="small" 
            icon={<EyeOutlined />}
            onClick={() => handlePreview(record)}
          >
            预览
          </Button>
          <Button 
            type="link" 
            size="small" 
            icon={<DownloadOutlined />}
            onClick={() => handleDownload(record)}
          >
            下载
          </Button>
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
                  <Descriptions.Item label="律师费">
                    {caseData?.lawyer_fee ? `¥${caseData.lawyer_fee.toLocaleString()}` : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="承办人" span={2}>
                    {caseData?.handlers ? JSON.parse(caseData.handlers).join('、') : '-'}
                  </Descriptions.Item>
                  <Descriptions.Item label="财产保全" span={2}>
                    {caseData?.property_preservation || '-'}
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
              key: 'documents',
              label: `附件管理 (${documentsData?.length || 0})`,
              children: (
                <div>
                  <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Space>
                      <Select
                        value={uploadCategory}
                        onChange={setUploadCategory}
                        style={{ width: 140 }}
                        options={[
                          { value: '法院文书', label: '法院文书' },
                          { value: '我方材料', label: '我方材料' },
                          { value: '对方材料', label: '对方材料' },
                          { value: '第三方材料', label: '第三方材料' },
                        ]}
                      />
                      <Upload
                        multiple
                        beforeUpload={handleMultipleUpload}
                        showUploadList={false}
                        accept=".pdf,.doc,.docx,.txt,.xls,.xlsx,.jpg,.jpeg,.png"
                      >
                        <Button type="primary" icon={<UploadOutlined />} loading={uploading}>
                          上传附件
                        </Button>
                      </Upload>
                    </Space>
                    <span style={{ color: '#888' }}>
                      支持 PDF、Word、Excel、TXT、图片等格式
                    </span>
                  </div>
                  {(['法院文书', '我方材料', '对方材料', '第三方材料'] as const).map((category) => {
                    const docs = documentsData?.filter((d: CaseDocument) => d.document_category === category) || [];
                    return (
                      <div key={category} style={{ marginBottom: 24 }}>
                        <div style={{ fontWeight: 'bold', fontSize: 16, marginBottom: 8, borderLeft: '4px solid #1890ff', paddingLeft: 8 }}>
                          {category} ({docs.length})
                        </div>
                        <Table
                          columns={documentColumns}
                          dataSource={docs}
                          rowKey="id"
                          pagination={{ pageSize: 5 }}
                          locale={{ emptyText: <Empty description={`暂无${category}`} /> }}
                          size="small"
                        />
                      </div>
                    );
                  })}
                </div>
              ),
            },
          ]}
        />
      </Card>

      <Modal
        title={`预览 - ${previewTitle}`}
        open={previewVisible}
        onCancel={() => setPreviewVisible(false)}
        footer={null}
        width={900}
        style={{ top: 20 }}
        styles={{ body: { padding: 0, height: '75vh', overflow: 'hidden' } }}
      >
        <div style={{ height: '75vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          {previewLoading ? (
            <div>加载中...</div>
          ) : previewType === 'pdf' ? (
            <iframe
              src={previewUrl}
              style={{ width: '100%', height: '100%', border: 'none' }}
              title={previewTitle}
            />
          ) : previewType === 'image' ? (
            <img
              src={previewUrl}
              alt={previewTitle}
              style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }}
            />
          ) : previewType === 'text' ? (
            <iframe
              src={previewUrl}
              style={{ width: '100%', height: '100%', border: 'none', background: '#fff' }}
              title={previewTitle}
            />
          ) : (
            <div style={{ textAlign: 'center', padding: 40 }}>
              <p style={{ marginBottom: 16, color: '#999' }}>该文件类型不支持在线预览</p>
              <Button type="primary" icon={<DownloadOutlined />} onClick={() => previewDocId && handleDownload(documentsData?.find(d => d.id === previewDocId)!)}>
                下载后查看
              </Button>
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
};

export default CaseDetail;
