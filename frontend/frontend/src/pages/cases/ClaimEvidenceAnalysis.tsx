import React, { useState } from 'react';
import { Card, Tag, Space, Typography, Badge, Row, Col, Divider, Button, Empty, Steps, Table, Modal, List } from 'antd';
import {
  FileTextOutlined,
  SafetyCertificateOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  SwapOutlined,
  BookOutlined,
  TeamOutlined,
  UserOutlined,
  ArrowLeftOutlined,
  ReloadOutlined,
  EyeOutlined,
  FileSearchOutlined,
  InfoCircleOutlined,
} from '@ant-design/icons';
import { matchLegalArticlesFromText, searchLegalArticles, type LegalArticle } from './LegalBasisData';

const { Title, Text, Paragraph } = Typography;
const { Step } = Steps;

// ==================== 类型定义 ====================

interface ClaimPoint {
  id: number;
  number: string;
  content: string;
  legalBasis: string[];
  amount?: string;
  type: 'our' | 'opponent';
}

interface Evidence {
  id: number;
  name: string;
  category: string;
  source: string;
  proveContent: string;
  status: 'valid' | 'invalid' | 'pending' | 'challenged';
  pages?: string;
  remark?: string;
}

interface EvidenceConflict {
  id: number;
  focusPoint: string;
  ourEvidence: Evidence[];
  opponentEvidence: Evidence[];
  ourArgument: string;
  opponentArgument: string;
  analysis: string;
  advantage: 'our' | 'opponent' | 'neutral';
}

interface ClaimEvidenceData {
  ourClaims: ClaimPoint[];
  opponentClaims: ClaimPoint[];
  ourEvidence: Evidence[];
  opponentEvidence: Evidence[];
  conflicts: EvidenceConflict[];
}

// ==================== 辅助函数 ====================

const getStatusConfig = (status: Evidence['status']) => {
  switch (status) {
    case 'valid':
      return { color: '#237804', bg: '#f6ffed', border: '#b7eb8f', text: '有效', icon: <CheckCircleOutlined /> };
    case 'invalid':
      return { color: '#cf1322', bg: '#fff2f0', border: '#ffccc7', text: '无效', icon: <CloseCircleOutlined /> };
    case 'pending':
      return { color: '#d48806', bg: '#fffbe6', border: '#ffe58f', text: '待核实', icon: <FileSearchOutlined /> };
    case 'challenged':
      return { color: '#096dd9', bg: '#e6f7ff', border: '#91d5ff', text: '被质疑', icon: <EyeOutlined /> };
    default:
      return { color: '#595959', bg: '#f5f5f5', border: '#d9d9d9', text: '未知', icon: <FileTextOutlined /> };
  }
};

// ==================== 子组件 ====================

// 法条详情弹窗组件
const LegalBasisModal: React.FC<{
  visible: boolean;
  articles: LegalArticle[];
  onClose: () => void;
}> = ({ visible, articles, onClose }) => {
  return (
    <Modal
      title={
        <Space>
          <BookOutlined style={{ color: '#1890ff' }} />
          <span>法条详情</span>
        </Space>
      }
      open={visible}
      onCancel={onClose}
      footer={[
        <Button key="close" type="primary" onClick={onClose}>
          关闭
        </Button>,
      ]}
      width={720}
      styles={{ body: { maxHeight: '60vh', overflow: 'auto', padding: '20px 24px' } }}
    >
      {articles.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '40px 20px' }}>
          <Empty
            description={
              <span style={{ fontSize: 14, color: '#666' }}>
                该法条暂未收录到数据库
                <br />
                <span style={{ fontSize: 12, color: '#999' }}>
                  我们正在持续完善法条库，敬请期待
                </span>
              </span>
            }
          />
        </div>
      ) : (
        <List
          itemLayout="vertical"
          dataSource={articles}
          renderItem={(article) => (
            <List.Item style={{ padding: '16px 0', borderBottom: '1px solid #f0f0f0' }}>
              <div>
                <div style={{ marginBottom: 12 }}>
                  <Tag color={article.id.startsWith('placeholder-') ? 'orange' : 'blue'} style={{ fontSize: 13, fontWeight: 'bold', marginBottom: 8 }}>
                    {article.lawName}
                  </Tag>
                  <Title level={5} style={{ margin: '8px 0 4px 0', color: '#1f1f1f' }}>
                    {article.articleNumber} {article.title}
                  </Title>
                </div>
                <Card
                  size="small"
                  style={{
                    background: article.id.startsWith('placeholder-') ? '#fff7e6' : '#f6ffed',
                    border: article.id.startsWith('placeholder-') ? '1px solid #ffd591' : '1px solid #b7eb8f',
                    marginBottom: 12,
                  }}
                  styles={{ body: { padding: '12px 16px' } }}
                >
                  <Paragraph style={{ fontSize: 14, lineHeight: 1.8, margin: 0, color: '#1f1f1f' }}>
                    {article.content}
                  </Paragraph>
                </Card>
                {article.interpretation && (
                  <div style={{ background: article.id.startsWith('placeholder-') ? '#fff1f0' : '#e6f7ff', padding: '12px 16px', borderRadius: 6, border: article.id.startsWith('placeholder-') ? '1px solid #ffa39e' : '1px solid #91d5ff' }}>
                    <Space style={{ marginBottom: 8 }}>
                      <InfoCircleOutlined style={{ color: article.id.startsWith('placeholder-') ? '#fa541c' : '#1890ff' }} />
                      <Text strong style={{ color: article.id.startsWith('placeholder-') ? '#fa541c' : '#1890ff', fontSize: 13 }}>
                        {article.id.startsWith('placeholder-') ? '温馨提示' : '实务解读'}
                      </Text>
                    </Space>
                    <Paragraph style={{ fontSize: 13, lineHeight: 1.7, margin: 0, color: '#555' }}>
                      {article.interpretation}
                    </Paragraph>
                  </div>
                )}
              </div>
            </List.Item>
          )}
        />
      )}
    </Modal>
  );
};

// 可点击的法条标签组件
const LegalBasisTag: React.FC<{ basisText: string }> = ({ basisText }) => {
  const [modalVisible, setModalVisible] = useState(false);
  const [matchedArticles, setMatchedArticles] = useState<LegalArticle[]>([]);

  const handleClick = () => {
    let results: LegalArticle[] = [];
    
    // 1. 首先尝试从文本中精确匹配法条（支持《xxx法》第X条格式）
    const exactMatch = matchLegalArticlesFromText(basisText);
    if (exactMatch.length > 0) {
      results = exactMatch;
    } else {
      // 2. 如果没有精确匹配，尝试提取文章号并搜索
      const articleMatch = basisText.match(/第([一二三四五六七八九十百千\d]+条)/);
      if (articleMatch) {
        const articleNumber = articleMatch[1];
        const byArticleNumber = searchLegalArticles(articleNumber);
        if (byArticleNumber.length > 0) {
          results = byArticleNumber;
        } else {
          // 3. 提取纯数字部分搜索（如 "509"）
          const numericMatch = articleNumber.match(/(\d+)/);
          if (numericMatch) {
            results = searchLegalArticles(numericMatch[1]);
          }
        }
      }
      
      // 4. 如果还是没有结果，尝试用清理后的关键词搜索
      if (results.length === 0) {
        const keywords = basisText.replace(/[《》第条（）()]/g, '').trim();
        if (keywords.length > 0) {
          results = searchLegalArticles(keywords);
        }
      }
    }

    // 5. 如果所有搜索都没有匹配到，基于标签文本生成占位内容，确保弹窗永远不为空
    if (results.length === 0 && basisText.trim().length > 0) {
      const lawNameMatch = basisText.match(/《([^》]+)》/);
      const articleNumberMatch = basisText.match(/第([一二三四五六七八九十百千\d]+条)/);
      
      const lawName = lawNameMatch ? `《${lawNameMatch[1]}》` : '相关法律';
      const articleNumber = articleNumberMatch ? `第${articleNumberMatch[1]}` : '';
      
      results = [{
        id: `placeholder-${basisText}`,
        lawName,
        articleNumber: articleNumber || basisText,
        title: '法条引用',
        content: `本处引用了${lawName}${articleNumber ? ' ' + articleNumber : ''}的相关规定。该法条的详细内容暂未收录到系统数据库中，请查阅相关法律原文获取完整条款内容。`,
        interpretation: '系统正在持续完善法条数据库，后续将补充该法条的详细内容及实务解读。如需了解该法条的具体规定，建议查阅相关法律原文或咨询专业律师。',
      }];
    }
    
    setMatchedArticles(results);
    setModalVisible(true);
  };

  return (
    <>
      <Tag
        color="geekblue"
        style={{
          fontSize: 11,
          margin: 0,
          cursor: 'pointer',
          transition: 'all 0.3s',
        }}
        onClick={handleClick}
        onMouseEnter={(e) => {
          (e.currentTarget as HTMLElement).style.background = '#1890ff';
          (e.currentTarget as HTMLElement).style.color = '#fff';
        }}
        onMouseLeave={(e) => {
          (e.currentTarget as HTMLElement).style.background = '';
          (e.currentTarget as HTMLElement).style.color = '';
        }}
      >
        <BookOutlined style={{ marginRight: 4 }} />
        {basisText}
      </Tag>
      <LegalBasisModal
        visible={modalVisible}
        articles={matchedArticles}
        onClose={() => setModalVisible(false)}
      />
    </>
  );
};

// 诉求点表格
const ClaimTable: React.FC<{ claims: ClaimPoint[]; type: 'our' | 'opponent' }> = ({ claims, type }) => {
  const isOur = type === 'our';

  const columns = [
    {
      title: '编号',
      dataIndex: 'number',
      key: 'number',
      width: 80,
      align: 'center' as const,
      render: (text: string) => (
        <Badge
          count={text}
          style={{
            backgroundColor: isOur ? '#1890ff' : '#ff4d4f',
            fontSize: 13,
            fontWeight: 'bold',
            minWidth: 28,
            height: 28,
            lineHeight: '28px',
            borderRadius: '14px'
          }}
        />
      ),
    },
    {
      title: '诉求内容',
      dataIndex: 'content',
      key: 'content',
      render: (text: string, record: ClaimPoint) => (
        <Space direction="vertical" size={4} style={{ width: '100%' }}>
          <Text strong style={{ fontSize: 14, color: '#1f1f1f' }}>{text}</Text>
          {record.amount && (
            <Tag color={isOur ? 'blue' : 'red'} style={{ fontSize: 12, fontWeight: 'bold' }}>
              金额：{record.amount}
            </Tag>
          )}
        </Space>
      ),
    },
    {
      title: '法律依据',
      dataIndex: 'legalBasis',
      key: 'legalBasis',
      width: 250,
      render: (basis: string[]) => (
        <Space direction="vertical" size={2}>
          {basis.map((b, idx) => (
            <LegalBasisTag key={idx} basisText={b} />
          ))}
        </Space>
      ),
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={claims}
      pagination={false}
      size="small"
      bordered
      rowKey="id"
      style={{
        background: '#fff',
        borderRadius: 8,
        overflow: 'hidden'
      }}
    />
  );
};

// 证据表格
const EvidenceTable: React.FC<{ evidence: Evidence[]; type: 'our' | 'opponent' }> = ({ evidence, type }) => {
  const isOur = type === 'our';
  
  const columns = [
    {
      title: '序号',
      dataIndex: 'id',
      key: 'id',
      width: 60,
      align: 'center' as const,
      render: (_: any, __: any, index: number) => index + 1,
    },
    {
      title: '证据名称',
      dataIndex: 'name',
      key: 'name',
      width: 180,
      render: (text: string, record: Evidence) => (
        <Space direction="vertical" size={2}>
          <Text strong style={{ fontSize: 13 }}>{text}</Text>
          <Tag color={isOur ? 'green' : 'red'} style={{ fontSize: 10, margin: 0 }}>
            {record.category}
          </Tag>
        </Space>
      ),
    },
    {
      title: '证明内容',
      dataIndex: 'proveContent',
      key: 'proveContent',
      render: (text: string) => (
        <Text style={{ fontSize: 13, lineHeight: 1.6 }}>{text}</Text>
      ),
    },
    {
      title: '来源',
      dataIndex: 'source',
      key: 'source',
      width: 120,
      render: (text: string) => (
        <Text type="secondary" style={{ fontSize: 12 }}>{text}</Text>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      align: 'center' as const,
      render: (status: Evidence['status']) => {
        const config = getStatusConfig(status);
        return (
          <Tag
            style={{
              fontSize: 12,
              fontWeight: 'bold',
              color: config.color,
              background: config.bg,
              border: `1px solid ${config.border}`,
              padding: '2px 8px'
            }}
          >
            {config.icon} {config.text}
          </Tag>
        );
      },
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={evidence}
      pagination={false}
      size="small"
      bordered
      rowKey="id"
      style={{ 
        background: '#fff',
        borderRadius: 8,
        overflow: 'hidden'
      }}
    />
  );
};

// 证据对抗分析卡片
const ConflictAnalysis: React.FC<{ conflict: EvidenceConflict }> = ({ conflict }) => {
  const advantageConfig = {
    our: { color: '#52c41a', bg: '#f6ffed', border: '#b7eb8f', text: '我方优势' },
    opponent: { color: '#ff4d4f', bg: '#fff2f0', border: '#ffccc7', text: '对方优势' },
    neutral: { color: '#faad14', bg: '#fffbe6', border: '#ffe58f', text: '势均力敌' },
  };

  const adv = advantageConfig[conflict.advantage];

  return (
    <Card
      style={{
        marginBottom: 16,
        border: `2px solid ${adv.color}`,
        background: adv.bg,
        borderRadius: 8,
      }}
      styles={{ body: { padding: '16px 20px' } }}
    >
      <Space direction="vertical" style={{ width: '100%' }} size={12}>
        {/* 标题区 */}
        <Row justify="space-between" align="middle">
          <Col>
            <Space>
              <SwapOutlined style={{ color: adv.color, fontSize: 18 }} />
              <Title level={5} style={{ margin: 0, color: '#1f1f1f' }}>
                {conflict.focusPoint}
              </Title>
            </Space>
          </Col>
          <Col>
            <Tag
              style={{
                fontSize: 12,
                fontWeight: 'bold',
                color: adv.color,
                background: '#fff',
                border: `1px solid ${adv.color}`,
              }}
            >
              {adv.text}
            </Tag>
          </Col>
        </Row>

        <Divider style={{ margin: '8px 0', borderColor: adv.border }} />

        {/* 双方观点对比 */}
        <Row gutter={16}>
          <Col span={12}>
            <Card
              size="small"
              title={
                <Space>
                  <TeamOutlined style={{ color: '#1890ff' }} />
                  <Text strong style={{ color: '#1890ff' }}>我方观点</Text>
                </Space>
              }
              style={{ 
                background: '#fff', 
                border: '1px solid #d6e4ff',
                borderRadius: 6
              }}
              styles={{ body: { padding: '10px 12px' } }}
            >
              <Paragraph style={{ fontSize: 13, margin: 0, lineHeight: 1.6 }}>
                {conflict.ourArgument}
              </Paragraph>
              {conflict.ourEvidence.length > 0 && (
                <div style={{ marginTop: 8 }}>
                  <Text type="secondary" style={{ fontSize: 11 }}>支撑证据：</Text>
                  <Space wrap size={4}>
                    {conflict.ourEvidence.map(e => (
                      <Tag key={e.id} color="blue" style={{ fontSize: 11 }}>{e.name}</Tag>
                    ))}
                  </Space>
                </div>
              )}
            </Card>
          </Col>
          <Col span={12}>
            <Card
              size="small"
              title={
                <Space>
                  <UserOutlined style={{ color: '#ff4d4f' }} />
                  <Text strong style={{ color: '#ff4d4f' }}>对方观点</Text>
                </Space>
              }
              style={{ 
                background: '#fff', 
                border: '1px solid #ffccc7',
                borderRadius: 6
              }}
              styles={{ body: { padding: '10px 12px' } }}
            >
              <Paragraph style={{ fontSize: 13, margin: 0, lineHeight: 1.6 }}>
                {conflict.opponentArgument}
              </Paragraph>
              {conflict.opponentEvidence.length > 0 && (
                <div style={{ marginTop: 8 }}>
                  <Text type="secondary" style={{ fontSize: 11 }}>支撑证据：</Text>
                  <Space wrap size={4}>
                    {conflict.opponentEvidence.map(e => (
                      <Tag key={e.id} color="red" style={{ fontSize: 11 }}>{e.name}</Tag>
                    ))}
                  </Space>
                </div>
              )}
            </Card>
          </Col>
        </Row>

        {/* 对抗分析 */}
        <div
          style={{
            background: '#fff',
            borderRadius: 6,
            padding: '12px 16px',
            border: '1px dashed #d9d9d9',
          }}
        >
          <Space>
            <EyeOutlined style={{ color: '#722ed1' }} />
            <Text strong style={{ color: '#722ed1', fontSize: 13 }}>对抗分析</Text>
          </Space>
          <Paragraph style={{ fontSize: 13, marginTop: 8, marginBottom: 0, lineHeight: 1.6 }}>
            {conflict.analysis}
          </Paragraph>
        </div>
      </Space>
    </Card>
  );
};

// ==================== 主组件 ====================

interface ClaimEvidenceAnalysisProps {
  data?: ClaimEvidenceData;
}

const ClaimEvidenceAnalysis: React.FC<ClaimEvidenceAnalysisProps> = ({ data }) => {
  const [currentStep, setCurrentStep] = useState(0);

  // 如果没有数据，显示空状态
  if (!data) {
    return (
      <Empty
        image={Empty.PRESENTED_IMAGE_SIMPLE}
        description="暂无诉求与证据对抗数据"
      />
    );
  }

  const steps = [
    {
      title: '诉求点列表',
      icon: <FileTextOutlined />,
      content: (
        <Space direction="vertical" style={{ width: '100%' }} size={24}>
          {/* 我方诉求 */}
          <div>
            <Row justify="space-between" align="middle" style={{ marginBottom: 12 }}>
              <Col>
                <Space>
                  <TeamOutlined style={{ color: '#1890ff', fontSize: 18 }} />
                  <Title level={4} style={{ margin: 0, color: '#1890ff' }}>我方诉讼请求</Title>
                  <Badge count={data.ourClaims.length} style={{ backgroundColor: '#1890ff' }} />
                </Space>
              </Col>
            </Row>
            <ClaimTable claims={data.ourClaims} type="our" />
          </div>

          {/* 对方诉求 */}
          <div>
            <Row justify="space-between" align="middle" style={{ marginBottom: 12 }}>
              <Col>
                <Space>
                  <UserOutlined style={{ color: '#ff4d4f', fontSize: 18 }} />
                  <Title level={4} style={{ margin: 0, color: '#ff4d4f' }}>对方诉讼请求/反诉</Title>
                  <Badge count={data.opponentClaims.length} style={{ backgroundColor: '#ff4d4f' }} />
                </Space>
              </Col>
            </Row>
            <ClaimTable claims={data.opponentClaims} type="opponent" />
          </div>
        </Space>
      ),
    },
    {
      title: '证据展示',
      icon: <SafetyCertificateOutlined />,
      content: (
        <Space direction="vertical" style={{ width: '100%' }} size={24}>
          {/* 我方证据 */}
          <div>
            <Row justify="space-between" align="middle" style={{ marginBottom: 12 }}>
              <Col>
                <Space>
                  <SafetyCertificateOutlined style={{ color: '#52c41a', fontSize: 18 }} />
                  <Title level={4} style={{ margin: 0, color: '#52c41a' }}>我方证据</Title>
                  <Badge count={data.ourEvidence.length} style={{ backgroundColor: '#52c41a' }} />
                </Space>
              </Col>
            </Row>
            <EvidenceTable evidence={data.ourEvidence} type="our" />
          </div>

          {/* 对方证据 */}
          <div>
            <Row justify="space-between" align="middle" style={{ marginBottom: 12 }}>
              <Col>
                <Space>
                  <FileSearchOutlined style={{ color: '#ff4d4f', fontSize: 18 }} />
                  <Title level={4} style={{ margin: 0, color: '#ff4d4f' }}>对方证据</Title>
                  <Badge count={data.opponentEvidence.length} style={{ backgroundColor: '#ff4d4f' }} />
                </Space>
              </Col>
            </Row>
            <EvidenceTable evidence={data.opponentEvidence} type="opponent" />
          </div>
        </Space>
      ),
    },
    {
      title: '对抗分析',
      icon: <SwapOutlined />,
      content: (
        <Space direction="vertical" style={{ width: '100%' }} size={16}>
          <Row justify="space-between" align="middle">
            <Col>
              <Space>
                <SwapOutlined style={{ color: '#722ed1', fontSize: 18 }} />
                <Title level={4} style={{ margin: 0, color: '#722ed1' }}>证据对抗分析</Title>
                <Badge count={data.conflicts.length} style={{ backgroundColor: '#722ed1' }} />
              </Space>
            </Col>
          </Row>
          {data.conflicts.map(conflict => (
            <ConflictAnalysis key={conflict.id} conflict={conflict} />
          ))}
        </Space>
      ),
    },
  ];

  return (
    <div style={{ background: '#f5f5f5', minHeight: 600, padding: '24px' }}>
      {/* 顶部步骤导航 */}
      <Card style={{ marginBottom: 24, borderRadius: 8 }}>
        <Steps
          current={currentStep}
          onChange={setCurrentStep}
          type="navigation"
          style={{ marginBottom: 0 }}
        >
          {steps.map((step, index) => (
            <Step 
              key={index} 
              title={step.title} 
              icon={step.icon}
              status={currentStep === index ? 'process' : currentStep > index ? 'finish' : 'wait'}
            />
          ))}
        </Steps>
      </Card>

      {/* 内容区域 */}
      <Card style={{ borderRadius: 8, minHeight: 400 }}>
        {steps[currentStep].content}
      </Card>

      {/* 底部导航按钮 */}
      <Card style={{ marginTop: 24, borderRadius: 8 }}>
        <Row justify="space-between">
          <Col>
            {currentStep > 0 && (
              <Button 
                icon={<ArrowLeftOutlined />}
                onClick={() => setCurrentStep(currentStep - 1)}
                size="large"
              >
                上一步
              </Button>
            )}
          </Col>
          <Col>
            <Space>
              <Button 
                icon={<ReloadOutlined />}
                onClick={() => setCurrentStep(0)}
                size="large"
              >
                重新开始
              </Button>
              {currentStep < steps.length - 1 && (
                <Button 
                  type="primary"
                  onClick={() => setCurrentStep(currentStep + 1)}
                  size="large"
                >
                  下一步
                </Button>
              )}
            </Space>
          </Col>
        </Row>
      </Card>
    </div>
  );
};

export default ClaimEvidenceAnalysis;
