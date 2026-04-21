import React, { useState } from 'react';
import { Table, Card, Button, Space, Tag, Input, Select, Modal, message, Upload, Progress, TableProps } from 'antd';
import { PlusOutlined, SearchOutlined, UploadOutlined, FileTextOutlined, DeleteOutlined, DownloadOutlined, ReloadOutlined } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { useNavigate } from 'react-router-dom';
import { caseApi, documentApi } from '@/api';
import type { Case, CaseDocument } from '@/types';
import dayjs from 'dayjs';

interface ParsedCase {
  case_number?: string;
  case_name?: string;
  case_type?: string;
  risk_level?: string;
  stage?: string;
  subject_amount?: number;
  claim_amount?: number;
  recovery_amount?: number;
  plaintiff?: string;
  defendant?: string;
  third_party?: string;
  court_name?: string;
  case_number_court?: string;
  lawyer_name?: string;
  lawyer_firm?: string;
  summary?: string;
  current_status?: string;
  next_action?: string;
  filing_date?: string;
  closed_date?: string;
  _raw_fields?: string[];
  error?: string;
}

interface UploadDocument extends CaseDocument {
  parsedCases?: ParsedCase[];
}

const CaseList: React.FC = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [filters, setFilters] = useState({
    case_type: undefined,
    risk_level: undefined,
    stage: undefined,
    keyword: '',
  });
  const [pagination, setPagination] = useState({ current: 1, pageSize: 10 });
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [uploadDocs, setUploadDocs] = useState<UploadDocument[]>([]);
  const [uploading, setUploading] = useState(false);
  const [parsing, setParsing] = useState(false);
  const [parseProgress, setParseProgress] = useState(0);
  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([]);

  const { data, isLoading, refetch } = useQuery(
    ['cases', filters, pagination],
    () => caseApi.getCases({
      ...filters,
      skip: (pagination.current - 1) * pagination.pageSize,
      limit: pagination.pageSize,
    })
  );

  const deleteMutation = useMutation(caseApi.deleteCase, {
    onSuccess: () => {
      message.success('案件已删除');
      queryClient.invalidateQueries('cases');
    },
    onError: () => {
      message.error('删除失败');
    },
  });

  const uploadMutation = useMutation(
    (file: File) => documentApi.upload(0, file),
  );

  const parseExcelMutation = useMutation(
    (docId: number) => documentApi.parseExcelToCases(docId),
  );

  const createCaseMutation = useMutation(
    (caseData: Partial<Case>) => caseApi.createCase(caseData),
    {
      onSuccess: () => {
        message.success('案件创建成功');
        queryClient.invalidateQueries('cases');
      },
    }
  );

  const batchDeleteMutation = useMutation(caseApi.batchDeleteCases, {
    onSuccess: (data) => {
      message.success(data.message);
      queryClient.invalidateQueries('cases');
      setSelectedRowKeys([]);
    },
    onError: () => {
      message.error('批量删除失败');
    },
  });

  const handleDelete = (id: number) => {
    Modal.confirm({
      title: '确认删除',
      content: '确定要删除这个案件吗？',
      onOk: () => deleteMutation.mutate(id),
    });
  };

  const handleBatchDelete = () => {
    if (selectedRowKeys.length === 0) {
      message.warning('请选择要删除的案件');
      return;
    }
    
    Modal.confirm({
      title: '批量删除',
      content: `确定要删除选中的 ${selectedRowKeys.length} 个案件吗？`,
      onOk: () => batchDeleteMutation.mutate(selectedRowKeys.map(key => Number(key))),
    });
  };

  const handleExport = async () => {
    try {
      const blob = await caseApi.exportCases(filters);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `案件导出_${dayjs().format('YYYYMMDD')}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      message.success('导出成功');
    } catch (error) {
      message.error('导出失败');
    }
  };

  const handleUpload = async (file: any) => {
    setUploading(true);
    try {
      const result = await uploadMutation.mutateAsync(file);
      setUploadDocs(prev => [...prev, {
        id: result.id,
        case_id: result.case_id,
        document_name: result.document_name,
        document_type: result.document_type,
        file_path: '',
        file_size: result.file_size,
        version: 1,
        ai_parsed: false,
        ai_parse_status: 'pending',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      }]);
      message.success(`上传成功: ${file.name}`);
    } catch (e: any) {
      message.error(`上传失败: ${file.name} - ${e.message || '未知错误'}`);
    } finally {
      setUploading(false);
    }
    return false;
  };

  const handleBatchParse = async () => {
    const excelDocs = uploadDocs.filter(d => d.document_type === 'excel' && (!d.parsedCases || d.parsedCases.length === 0));
    
    if (excelDocs.length === 0) {
      message.info('没有待解析的Excel文档');
      return;
    }

    setParsing(true);
    setParseProgress(0);

    const totalDocs = excelDocs.length;
    let successCount = 0;
    let totalCases = 0;

    for (let i = 0; i < excelDocs.length; i++) {
      const doc = excelDocs[i];
      try {
        const result = await parseExcelMutation.mutateAsync(doc.id);
        
        if (result.status === 'completed' && result.cases) {
          const docIndex = uploadDocs.findIndex(d => d.id === doc.id);
          if (docIndex >= 0) {
            const updatedDocs = [...uploadDocs];
            updatedDocs[docIndex] = {
              ...updatedDocs[docIndex],
              ai_parse_status: 'completed',
              parsedCases: result.cases,
            };
            setUploadDocs(updatedDocs);
          }
          successCount++;
          totalCases += result.cases.length;
        }
        
        setParseProgress(Math.round(((i + 1) / totalDocs) * 100));
      } catch (e) {
        // continue
      }
    }

    setParsing(false);
    
    if (totalCases > 0) {
      message.success(`成功解析 ${successCount} 个Excel文件，共 ${totalCases} 条案件数据`);
    } else {
      message.warning('解析失败或没有找到案件数据');
    }
  };

  const handleCreateAllCases = async () => {
    const allCases: ParsedCase[] = [];
    uploadDocs.forEach(doc => {
      if (doc.parsedCases) {
        doc.parsedCases.forEach(c => {
          if (!c.error) {
            allCases.push(c);
          }
        });
      }
    });

    if (allCases.length === 0) {
      message.info('没有可创建的案件');
      return;
    }

    let newCount = 0;
    let existingCount = 0;
    let failCount = 0;

    for (const caseData of allCases) {
      try {
        const newCase: Partial<Case> = {
          case_number: caseData.case_number || '',
          case_name: caseData.case_name || caseData.summary?.substring(0, 50) || '未命名案件',
          case_type: caseData.case_type || '',
          risk_level: caseData.risk_level || '普通',
          stage: caseData.stage || '立案',
          subject_amount: typeof caseData.subject_amount === 'number' ? caseData.subject_amount : parseAmount(caseData.subject_amount),
          claim_amount: typeof caseData.claim_amount === 'number' ? caseData.claim_amount : parseAmount(caseData.claim_amount),
          recovery_amount: typeof caseData.recovery_amount === 'number' ? caseData.recovery_amount : parseAmount(caseData.recovery_amount),
          plaintiff: caseData.plaintiff || '',
          defendant: caseData.defendant || '',
          third_party: caseData.third_party || '',
          court_name: caseData.court_name || '',
          case_number_court: caseData.case_number_court || caseData.case_number || '',
          lawyer_name: caseData.lawyer_name || '',
          lawyer_firm: caseData.lawyer_firm || '',
          summary: caseData.summary || '',
          current_status: caseData.current_status || '',
          next_action: caseData.next_action || '',
          filing_date: caseData.filing_date || undefined,
          closed_date: caseData.closed_date || undefined,
        };

        const result = await createCaseMutation.mutateAsync(newCase);
        if (result.is_new) {
          newCount++;
        } else {
          existingCount++;
        }
      } catch (e) {
        failCount++;
      }
    }

    const totalProcessed = newCount + existingCount;
    if (totalProcessed > 0) {
      let msg = `成功处理 ${totalProcessed} 个案件`;
      if (existingCount > 0) {
        msg += `（其中 ${existingCount} 个为更新已有案件）`;
      }
      if (failCount > 0) {
        msg += `，失败 ${failCount} 个`;
      }
      message.success(msg);
      setUploadDocs([]);
      setFilters({
        case_type: undefined,
        risk_level: undefined,
        stage: undefined,
        keyword: '',
      });
      setPagination({ current: 1, pageSize: pagination.pageSize });
      setTimeout(() => {
        refetch();
      }, 0);
    } else {
      message.error('创建案件失败');
    }
  };

  const handleRemoveDoc = (docId: number) => {
    setUploadDocs(uploadDocs.filter(d => d.id !== docId));
  };

  const parseAmount = (value: any): number => {
    if (!value) return 0;
    if (typeof value === 'number') return value;
    const num = String(value).replace(/[^0-9.]/g, '');
    return parseFloat(num) || 0;
  };

  const columns: TableProps<Case>['columns'] = [
    {
      title: '案件编号',
      dataIndex: 'case_number',
      key: 'case_number',
      width: 150,
      align: 'center',
    },
    {
      title: '案件名称',
      dataIndex: 'case_name',
      key: 'case_name',
      width: 200,
      align: 'center',
    },
    {
      title: '案件类型',
      dataIndex: 'case_type',
      key: 'case_type',
      width: 120,
      align: 'center',
      render: (type: string) => <Tag>{type}</Tag>,
    },
    {
      title: '风险等级',
      dataIndex: 'risk_level',
      key: 'risk_level',
      width: 100,
      align: 'center',
      render: (level: string) => {
        const color = level === '重大' ? 'red' : level === '普通' ? 'blue' : 'green';
        return <Tag color={color}>{level}</Tag>;
      },
    },
    {
      title: '阶段',
      dataIndex: 'stage',
      key: 'stage',
      width: 100,
      align: 'center',
      render: (stage: string) => <Tag color="purple">{stage}</Tag>,
    },
    {
      title: '标的额',
      dataIndex: 'subject_amount',
      key: 'subject_amount',
      width: 120,
      align: 'center',
      render: (amount: number) => amount && amount > 0 ? `¥${amount.toLocaleString()}` : null,
    },
    {
      title: '立案日期',
      dataIndex: 'filing_date',
      key: 'filing_date',
      width: 120,
      align: 'center',
      render: (date: string) => date ? dayjs(date).format('YYYY-MM-DD') : null,
    },
    {
      title: '操作',
      key: 'action',
      width: 200,
      align: 'center',
      render: (_: any, record: Case) => (
        <Space>
          <Button type="link" onClick={() => navigate(`/cases/${record.id}`)}>
            查看
          </Button>
          <Button type="link" onClick={() => navigate(`/cases/${record.id}/edit`)}>
            编辑
          </Button>
          <Button type="link" danger onClick={() => handleDelete(record.id)}>
            删除
          </Button>
        </Space>
      ),
    },
  ];

  const uploadColumns = [
    {
      title: '文档名称',
      dataIndex: 'document_name',
      key: 'document_name',
      align: 'center',
    },
    {
      title: '类型',
      dataIndex: 'document_type',
      key: 'document_type',
      align: 'center',
      render: (type: string) => <Tag color={type === 'excel' ? 'green' : 'blue'}>{type}</Tag>,
    },
    {
      title: '解析状态',
      key: 'parse_status',
      align: 'center',
      render: (_: any, record: UploadDocument) => {
        if (record.parsedCases && record.parsedCases.length > 0) {
          return <Tag color="success">已解析 ({record.parsedCases.length}条)</Tag>;
        }
        switch (record.ai_parse_status) {
          case 'pending':
            return <Tag>待解析</Tag>;
          case 'processing':
            return <Tag color="processing">解析中</Tag>;
          case 'completed':
            return <Tag color="success">已解析</Tag>;
          case 'failed':
            return <Tag color="error">解析失败</Tag>;
          default:
            return <Tag>{record.ai_parse_status}</Tag>;
        }
      },
    },
    {
      title: '操作',
      key: 'action',
      align: 'center',
      render: (_: any, record: UploadDocument) => (
        <Button
          type="link"
          danger
          size="small"
          icon={<DeleteOutlined />}
          onClick={() => handleRemoveDoc(record.id)}
        >
          移除
        </Button>
      ),
    },
  ];

  const parsedCaseColumns = [
    {
      title: '案件编号',
      dataIndex: 'case_number',
      key: 'case_number',
      width: 120,
      align: 'center',
    },
    {
      title: '案件名称',
      dataIndex: 'case_name',
      key: 'case_name',
      width: 150,
      ellipsis: true,
      align: 'center',
    },
    {
      title: '类型',
      dataIndex: 'case_type',
      key: 'case_type',
      width: 100,
      align: 'center',
      render: (type: string) => type ? <Tag>{type}</Tag> : '-',
    },
    {
      title: '风险',
      dataIndex: 'risk_level',
      key: 'risk_level',
      width: 70,
      align: 'center',
      render: (level: string) => {
        if (!level) return '-';
        const color = level === '重大' ? 'red' : level === '普通' ? 'blue' : 'green';
        return <Tag color={color}>{level}</Tag>;
      },
    },
    {
      title: '阶段',
      dataIndex: 'stage',
      key: 'stage',
      width: 70,
      align: 'center',
      render: (stage: string) => stage ? <Tag color="purple">{stage}</Tag> : '-',
    },
    {
      title: '原告',
      dataIndex: 'plaintiff',
      key: 'plaintiff',
      width: 100,
      ellipsis: true,
      align: 'center',
    },
    {
      title: '被告',
      dataIndex: 'defendant',
      key: 'defendant',
      width: 100,
      ellipsis: true,
      align: 'center',
    },
    {
      title: '标的额',
      dataIndex: 'subject_amount',
      key: 'subject_amount',
      width: 100,
      align: 'center',
      render: (amount: any) => amount && parseAmount(amount) > 0 ? `¥${parseAmount(amount).toLocaleString()}` : '-',
    },
    {
      title: '回款',
      dataIndex: 'recovery_amount',
      key: 'recovery_amount',
      width: 100,
      align: 'center',
      render: (amount: any) => amount && parseAmount(amount) > 0 ? `¥${parseAmount(amount).toLocaleString()}` : '-',
    },
    {
      title: '状态',
      key: 'status',
      width: 80,
      align: 'center',
      render: (_: any, record: ParsedCase) => (
        record.error ? <Tag color="error">解析失败</Tag> : <Tag color="success">正常</Tag>
      ),
    },
  ];

  const excelDocs = uploadDocs.filter(d => d.document_type === 'excel');
  const parsedCasesCount = uploadDocs.reduce((sum, doc) => sum + (doc.parsedCases?.length || 0), 0);
  const validCasesCount = uploadDocs.reduce((sum, doc) => sum + (doc.parsedCases?.filter(c => !c.error).length || 0), 0);

  return (
    <div>
      <Card>
        <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
          <Space wrap size="middle">
            <Input
              placeholder="搜索案件编号或名称"
              prefix={<SearchOutlined />}
              value={filters.keyword}
              onChange={(e) => setFilters({ ...filters, keyword: e.target.value })}
              style={{ width: 200, minWidth: 150 }}
              allowClear
            />
            <Button icon={<ReloadOutlined />} onClick={() => { setFilters({...filters, keyword: ''}); refetch(); }}>
              刷新
            </Button>
            <Select
              placeholder="案件类型"
              allowClear
              style={{ width: 150 }}
              value={filters.case_type}
              onChange={(value) => setFilters({ ...filters, case_type: value })}
              options={[
                { label: '非诉', value: '非诉' },
                { label: '诉讼-非经销商', value: '诉讼-非经销商' },
                { label: '诉讼-经销商', value: '诉讼-经销商' },
                { label: '诉讼-劳动', value: '诉讼-劳动' },
                { label: '知识产权', value: '知识产权' },
              ]}
            />
            <Select
              placeholder="风险等级"
              allowClear
              style={{ width: 100 }}
              value={filters.risk_level}
              onChange={(value) => setFilters({ ...filters, risk_level: value })}
              options={[
                { label: '重大', value: '重大' },
                { label: '普通', value: '普通' },
                { label: '小额', value: '小额' },
              ]}
            />
            <Select
              placeholder="案件阶段"
              allowClear
              style={{ width: 100 }}
              value={filters.stage}
              onChange={(value) => setFilters({ ...filters, stage: value })}
              options={[
                { label: '立案', value: '立案' },
                { label: '一审', value: '一审' },
                { label: '二审', value: '二审' },
                { label: '再审', value: '再审' },
                { label: '已结案', value: '已结案' },
              ]}
            />
            {selectedRowKeys.length > 0 && (
              <Button
                danger
                icon={<DeleteOutlined />}
                onClick={handleBatchDelete}
              >
                批量删除 ({selectedRowKeys.length})
              </Button>
            )}
          </Space>
          <Space wrap size="middle">
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => navigate('/cases/new')}
            >
              新建
            </Button>
            <Button
              icon={<UploadOutlined />}
              onClick={() => setUploadModalVisible(true)}
            >
              上传
            </Button>
            <Button
              icon={<DownloadOutlined />}
              onClick={handleExport}
            >
              导出
            </Button>
          </Space>
        </div>

        <Table
          columns={columns}
          dataSource={data?.cases}
          rowKey="id"
          loading={isLoading}
          rowSelection={{
            selectedRowKeys,
            onChange: (keys) => setSelectedRowKeys(keys),
            selections: [
              Table.SELECTION_ALL,
              Table.SELECTION_INVERT
            ],
          }}
          pagination={{
            current: pagination.current,
            pageSize: pagination.pageSize,
            total: data?.total,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 条`,
            onChange: (page, pageSize) => setPagination({ current: page, pageSize }),
          }}
        />
      </Card>

      <Modal
        title="上传文档导入案件"
        open={uploadModalVisible}
        onCancel={() => setUploadModalVisible(false)}
        width={1000}
        footer={[
          <Button key="close" onClick={() => setUploadModalVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        <div style={{ marginBottom: 16 }}>
          <Space>
            <Upload
              multiple
              beforeUpload={handleUpload}
              showUploadList={false}
              accept=".xls,.xlsx"
            >
              <Button type="primary" icon={<UploadOutlined />} loading={uploading}>
                选择Excel文件
              </Button>
            </Upload>
            <Button 
              icon={<FileTextOutlined />} 
              onClick={handleBatchParse}
              loading={parsing}
              disabled={excelDocs.length === 0}
            >
              批量AI解析Excel
            </Button>
            <Button 
              type="primary"
              onClick={handleCreateAllCases}
              disabled={validCasesCount === 0}
            >
              批量创建案件 ({validCasesCount}条)
            </Button>
          </Space>
          <span style={{ marginLeft: 16, color: '#888' }}>
            请上传Excel文件（.xls 或 .xlsx）
          </span>
        </div>

        {parsing && (
          <Progress percent={parseProgress} status="active" style={{ marginBottom: 16 }} />
        )}

        <Table
          columns={uploadColumns}
          dataSource={uploadDocs}
          rowKey="id"
          pagination={false}
          locale={{ emptyText: '请上传Excel文件' }}
          expandable={{
            expandedRowRender: (record) => record.parsedCases && record.parsedCases.length > 0 ? (
              <Table
                columns={parsedCaseColumns}
                dataSource={record.parsedCases}
                rowKey={(_, index) => String(index)}
                pagination={false}
                size="small"
              />
            ) : null,
            rowExpandable: (record) => record.parsedCases && record.parsedCases.length > 0,
          }}
        />
      </Modal>
    </div>
  );
};

export default CaseList;
