import React, { useState } from 'react';
import { Table, Card, Button, Space, Tag, Input, Select, Modal, message, Upload, Progress, Tooltip, Tabs, Typography } from 'antd';
import { PlusOutlined, SearchOutlined, UploadOutlined, FileTextOutlined, DeleteOutlined, DownloadOutlined, ReloadOutlined, EditOutlined, EyeOutlined, RobotOutlined, FileTextTwoTone, ProfileTwoTone, AlertTwoTone, SafetyCertificateTwoTone } from '@ant-design/icons';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { useNavigate } from 'react-router-dom';
import { caseApi, documentApi, authApi, aiApi, handlerApi } from '@/api';
import type { CaseSummaryResult } from '@/api';
import type { Case, CaseDocument, Handler } from '@/types';
import type { TableProps } from 'antd';
import dayjs from 'dayjs';
import ClaimEvidenceAnalysis from './ClaimEvidenceAnalysis';

const { Text } = Typography;

// 辅助函数：判断文本是否包含表格结构（以 | 分隔）
const isTableLike = (text: string): boolean => {
  if (!text) return false;
  const lines = text.trim().split('\n');
  // 至少有两行，且每行都包含 |
  return lines.length >= 2 && lines.every(line => line.includes('|'));
};

// 辅助函数：解析类 Markdown 表格文本为 Ant Design Table 可用的数据源
const parseTableText = (text: string): { columns: any[]; dataSource: any[] } => {
  const lines = text.trim().split('\n').filter(line => line.trim());
  if (lines.length === 0) return { columns: [], dataSource: [] };

  // 解析表头
  const headerLine = lines[0];
  const headers = headerLine.split('|').map(h => h.trim()).filter(h => h);

  // 检查第二行是否是分隔符 (---|---|---)
  let dataStartIndex = 1;
  if (lines[1] && lines[1].replace(/[|\-\s]/g, '').length === 0) {
    dataStartIndex = 2;
  }

  const columns = headers.map((header, index) => ({
    title: header,
    dataIndex: `col_${index}`,
    key: `col_${index}`,
    ellipsis: true,
    render: (value: string) => (
      <div style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{value}</div>
    ),
  }));

  const dataSource = lines.slice(dataStartIndex).map((line, rowIndex) => {
    const cells = line.split('|').map(c => c.trim()).filter((_, i, arr) => {
      // 过滤掉因为开头/结尾的 | 产生的空字符串
      if (i === 0 && arr[0] === '') return false;
      if (i === arr.length - 1 && arr[arr.length - 1] === '') return false;
      return true;
    });
    
    const row: Record<string, string> = { key: `row_${rowIndex}` };
    headers.forEach((_, index) => {
      row[`col_${index}`] = cells[index] || '-';
    });
    return row;
  });

  return { columns, dataSource };
};

// 辅助函数：将普通文本中的 **加粗**、编号列表和换行渲染得更美观
const renderRichText = (text: string) => {
  if (!text) return <Text type="secondary">暂无内容</Text>;

  const lines = text.split('\n');

  // 检测是否为编号列表行（支持 1)、2)、3) 或 1. 2. 3. 或 (1) (2) (3)）
  const isNumberedLine = (line: string): boolean => {
    return /^\s*(\d+[\.\)、]|\(\d+\))/.test(line.trim());
  };

  // 检测是否为子列表行（以 - 或 · 或 * 开头）
  const isBulletLine = (line: string): boolean => {
    return /^\s*[\-·*]\s+/.test(line.trim());
  };

  return (
    <div style={{ lineHeight: 2 }}>
      {lines.map((line, index) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={index} style={{ height: 8 }} />;

        // 处理加粗 **text**
        const parts = line.split(/(\*\*.*?\*\*)/g);
        const content = (
          <>
            {parts.map((part, pIndex) => {
              if (part.startsWith('**') && part.endsWith('**')) {
                return <Text strong key={pIndex} style={{ color: '#1f1f1f', fontSize: 15 }}>{part.slice(2, -2)}</Text>;
              }
              return <Text key={pIndex} style={{ fontSize: 14 }}>{part}</Text>;
            })}
          </>
        );

        // 编号列表样式
        if (isNumberedLine(line)) {
          return (
            <div key={index} style={{
              marginBottom: 8,
              paddingLeft: 12,
              borderLeft: '3px solid #1890ff',
              background: '#f0f7ff',
              padding: '8px 12px',
              borderRadius: 4,
              marginTop: 4,
            }}>
              {content}
            </div>
          );
        }

        // 子列表样式
        if (isBulletLine(line)) {
          return (
            <div key={index} style={{
              marginBottom: 4,
              paddingLeft: 32,
              color: '#555',
            }}>
              <span style={{ color: '#1890ff', marginRight: 8 }}>●</span>
              {content}
            </div>
          );
        }

        // 普通文本
        return (
          <div key={index} style={{ marginBottom: 4 }}>
            {content}
          </div>
        );
      })}
    </div>
  );
};

// AI 报告内容渲染组件
const AiReportContent: React.FC<{ content: string; type: 'table' | 'text' | 'auto' }> = ({ content, type = 'auto' }) => {
  const isTable = type === 'table' || (type === 'auto' && isTableLike(content));

  if (isTable) {
    const { columns, dataSource } = parseTableText(content);
    if (columns.length === 0) return renderRichText(content);

    return (
      <div style={{ overflowX: 'auto' }}>
        <Table
          columns={columns}
          dataSource={dataSource}
          pagination={false}
          size="small"
          bordered
          style={{ background: '#fff' }}
          scroll={{ x: 'max-content' }}
        />
      </div>
    );
  }

  return renderRichText(content);
};

// 解析诉求与证据对抗数据
// 支持三种模式：
// 1. 新格式：争议焦点 | 对方观点及举证 | 我方观点及举证
// 2. 旧格式：双方诉讼请求对照表 + 双方证据对抗详表
// 3. 兜底格式：对任意文本进行智能提取，确保永远不返回 undefined
const parseClaimEvidenceData = (text: string) => {
  if (!text || text.includes('AI未生成') || text.includes('AI分析失败')) {
    return undefined;
  }

  const ourClaims: any[] = [];
  const opponentClaims: any[] = [];
  const ourEvidence: any[] = [];
  const opponentEvidence: any[] = [];
  const conflicts: any[] = [];

  const lines = text.split('\n');
  let claimId = 1;
  let evidenceId = 1;
  let conflictId = 1;

  // 判断是哪种格式 —— 使用宽松匹配
  const isNewFormat = (text.includes('争议焦点') || text.includes('争议点'))
    && (text.includes('对方观点') || text.includes('对方举证') || text.includes('被告'))
    && (text.includes('我方观点') || text.includes('我方举证') || text.includes('原告'));
  const isOldFormat = text.includes('诉讼请求对照表') || text.includes('诉讼请求') && text.includes('证据对抗');

  // ==================== 新格式解析（宽松匹配） ====================
  if (isNewFormat) {
    let inHighlightSection = false;

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      if (!line) continue;

      // 跳过表头行
      if (line.includes('争议焦点') && (line.includes('对方观点') || line.includes('对方举证')) && (line.includes('我方观点') || line.includes('我方举证'))) continue;
      if (line.includes('按照以下格式')) continue;

      // 识别"对抗重点"区域
      if (line.includes('对抗重点') || line.includes('重点争议') || line.includes('核心争议')) {
        inHighlightSection = true;
        continue;
      }

      // 解析争议焦点行 - 格式: 一、xxx | 核心主张：xxx 关键证据：xxx | 核心反驳：xxx 关键证据：xxx
      if (line.includes('|') && !inHighlightSection) {
        const parts = line.split('|').map(p => p.trim());
        if (parts.length >= 3) {
          const focusPoint = parts[0];
          const opponentPart = parts[1];
          const ourPart = parts[2];

          // 宽松匹配：以"一、二、三..."或"1. 2."或"（一）"开头，或以【开头
          if (/^[一二三四五六七八九十\d]+[\.\、\)]|^[（(][一二三四五六七八九十\d]+[）)]/.test(focusPoint) || focusPoint.startsWith('【')) {
            // 提取对方观点和证据 —— 宽松匹配"核心主张"或"主张"
            const opponentArg = opponentPart.replace(/^(?:核心)?主张[：:]/, '').trim();
            const opponentEvidenceList = extractEvidenceFromText(opponentPart);

            // 提取我方观点和证据 —— 宽松匹配"核心反驳"或"反驳"或"抗辩"
            const ourArg = ourPart.replace(/^(?:核心)?(?:反驳|抗辩|答辩)[：:]/, '').trim();
            const ourEvidenceList = extractEvidenceFromText(ourPart);

            // 提取金额
            const opponentAmount = extractAmount(opponentPart);
            const ourAmount = extractAmount(ourPart);

            // 添加到证据列表
            opponentEvidenceList.forEach((name: string) => {
              opponentEvidence.push({
                id: evidenceId++,
                name,
                category: '书证',
                source: '对方提供',
                proveContent: opponentArg.substring(0, 100),
                status: 'valid' as const,
              });
            });

            ourEvidenceList.forEach((name: string) => {
              ourEvidence.push({
                id: evidenceId++,
                name,
                category: '书证',
                source: '我方提供',
                proveContent: ourArg.substring(0, 100),
                status: 'valid' as const,
              });
            });

            // 清理焦点前缀编号
            const cleanFocus = focusPoint.replace(/^[一二三四五六七八九十\d]+[\.\、\)]\s*|^[（(][一二三四五六七八九十\d]+[）)]\s*/, '').replace(/^[【\[]|[】\]]$/g, '');

            // 构建conflict
            conflicts.push({
              id: conflictId++,
              focusPoint: cleanFocus,
              ourEvidence: ourEvidenceList.map((name: string, idx: number) => ({
                id: idx + 1,
                name,
                category: '书证',
                source: '我方',
                proveContent: '',
                status: 'valid',
              })),
              opponentEvidence: opponentEvidenceList.map((name: string, idx: number) => ({
                id: idx + 1,
                name,
                category: '书证',
                source: '对方',
                proveContent: '',
                status: 'valid',
              })),
              ourArgument: ourArg + (ourAmount ? `（涉及金额：${ourAmount}）` : ''),
              opponentArgument: opponentArg + (opponentAmount ? `（涉及金额：${opponentAmount}）` : ''),
              analysis: `争议焦点：${cleanFocus}。双方就${cleanFocus}存在重大分歧。`,
              advantage: 'neutral' as const,
            });

            // 提取法律依据
            const ourLegalBasis = extractLegalBasis(ourPart);
            const opponentLegalBasis = extractLegalBasis(opponentPart);

            // 同时构建诉求点
            ourClaims.push({
              id: claimId++,
              number: String(claimId - 1),
              content: ourArg.replace(/（金额[^）]+）/g, '').trim(),
              legalBasis: ourLegalBasis,
              amount: ourAmount,
              type: 'our',
            });

            opponentClaims.push({
              id: claimId++,
              number: String(claimId - 1),
              content: opponentArg.replace(/（金额[^）]+）/g, '').trim(),
              legalBasis: opponentLegalBasis,
              amount: opponentAmount,
              type: 'opponent',
            });
          }
        }
        continue;
      }

      // 解析对抗重点行 - 格式: [xxx] | 对方主张：xxx | 我方反驳：xxx
      if (inHighlightSection && line.includes('|')) {
        const parts = line.split('|').map(p => p.trim());
        if (parts.length >= 3) {
          const focusPoint = parts[0].replace(/[\[\]【】]/g, '');
          const opponentArg = parts[1].replace(/^(?:对方)?(?:主张|观点)[：:]/, '').trim();
          const ourArg = parts[2].replace(/^(?:我方)?(?:反驳|抗辩|答辩|观点)[：:]/, '').trim();

          const opponentAmount = extractAmount(parts[1]);
          const ourAmount = extractAmount(parts[2]);

          const opponentEvidenceList = extractEvidenceFromText(parts[1]);
          const ourEvidenceList = extractEvidenceFromText(parts[2]);

          opponentEvidenceList.forEach((name: string) => {
            opponentEvidence.push({
              id: evidenceId++,
              name,
              category: '书证',
              source: '对方提供',
              proveContent: opponentArg.substring(0, 100),
              status: 'valid' as const,
            });
          });

          ourEvidenceList.forEach((name: string) => {
            ourEvidence.push({
              id: evidenceId++,
              name,
              category: '书证',
              source: '我方提供',
              proveContent: ourArg.substring(0, 100),
              status: 'valid' as const,
            });
          });

          conflicts.push({
            id: conflictId++,
            focusPoint: `【对抗重点】${focusPoint}`,
            ourEvidence: ourEvidenceList.map((name: string, idx: number) => ({
              id: idx + 1,
              name,
              category: '书证',
              source: '我方',
              proveContent: '',
              status: 'valid',
            })),
            opponentEvidence: opponentEvidenceList.map((name: string, idx: number) => ({
              id: idx + 1,
              name,
              category: '书证',
              source: '对方',
              proveContent: '',
              status: 'valid',
            })),
            ourArgument: ourArg + (ourAmount ? `（涉及金额：${ourAmount}）` : ''),
            opponentArgument: opponentArg + (opponentAmount ? `（涉及金额：${opponentAmount}）` : ''),
            analysis: `这是本案的核心对抗焦点，双方在此问题上分歧最大。`,
            advantage: 'neutral' as const,
          });
        }
      }
    }
  }

  // ==================== 旧格式解析（宽松匹配，保留兼容） ====================
  if (isOldFormat && conflicts.length === 0) {
    let currentSection = '';

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      if (!line) continue;

      // 宽松匹配章节标题 —— 有无【】均可
      if (/【?双方诉讼请求对照表】?/.test(line) || /诉讼请求对照/.test(line)) {
        currentSection = 'claims';
        continue;
      }
      if (/【?双方证据对抗详表】?/.test(line) || /证据对抗详表/.test(line) || /证据对抗/.test(line)) {
        currentSection = 'conflicts';
        continue;
      }

      if (line.includes('按照以下格式')) continue;
      // 宽松匹配表头行
      if ((line.includes('诉讼请求') || line.includes('诉求')) && line.includes('被告') && line.includes('原告')) continue;
      if (line.includes('争议焦点') && (line.includes('对方观点') || line.includes('对方举证')) && (line.includes('我方观点') || line.includes('我方举证'))) continue;

      if (currentSection === 'claims' && line.includes('|')) {
        const parts = line.split('|');
        if (parts.length >= 2) {
          const ourPart = parts[0].trim();
          const opponentPart = parts[1].trim();

          const ourMatch = ourPart.match(/^(\d+)[\.\)、]\s*(.+)/);
          if (ourMatch) {
            const content = ourMatch[2];
            const ourAmount = extractAmount(content);
            const ourLegalBasis = extractLegalBasis(content);
            ourClaims.push({
              id: claimId++,
              number: ourMatch[1],
              content,
              legalBasis: ourLegalBasis,
              amount: ourAmount,
              type: 'our',
            });
          }

          const opponentMatch = opponentPart.match(/^(\d+)[\.\)、]\s*(.+)/);
          if (opponentMatch) {
            const content = opponentMatch[2];
            const opponentAmount = extractAmount(content);
            const opponentLegalBasis = extractLegalBasis(content);
            opponentClaims.push({
              id: claimId++,
              number: opponentMatch[1],
              content,
              legalBasis: opponentLegalBasis,
              amount: opponentAmount,
              type: 'opponent',
            });
          }
        }
        continue;
      }

      if (currentSection === 'conflicts' && line.includes('|')) {
        const parts = line.split('|');
        if (parts.length >= 3) {
          const opponentEvidenceList = extractEvidenceFromText(parts[1]);
          const ourEvidenceList = extractEvidenceFromText(parts[2]);

          opponentEvidenceList.forEach((name: string) => {
            opponentEvidence.push({
              id: evidenceId++,
              name,
              category: '书证',
              source: '对方提供',
              proveContent: parts[1].trim().substring(0, 100),
              status: 'valid' as const,
            });
          });

          ourEvidenceList.forEach((name: string) => {
            ourEvidence.push({
              id: evidenceId++,
              name,
              category: '书证',
              source: '我方提供',
              proveContent: parts[2].trim().substring(0, 100),
              status: 'valid' as const,
            });
          });

          conflicts.push({
            id: conflictId++,
            focusPoint: parts[0].trim(),
            ourEvidence: ourEvidenceList.map((name: string, idx: number) => ({
              id: idx + 1,
              name,
              category: '书证',
              source: '我方',
              proveContent: '',
              status: 'valid',
            })),
            opponentEvidence: opponentEvidenceList.map((name: string, idx: number) => ({
              id: idx + 1,
              name,
              category: '书证',
              source: '对方',
              proveContent: '',
              status: 'valid',
            })),
            ourArgument: parts[2].trim(),
            opponentArgument: parts[1].trim(),
            analysis: '对抗分析待补充',
            advantage: 'neutral' as const,
          });
        }
        continue;
      }
    }
  }

  // ==================== 兜底解析器 ====================
  // 当特定格式解析器未能提取出任何冲突时，尝试从任意文本中提取结构化数据
  if (conflicts.length === 0 && ourClaims.length === 0 && opponentClaims.length === 0) {
    // 尝试按段落/章节拆分文本
    const sections = splitIntoSections(text);

    if (sections.length > 0) {
      for (const section of sections) {
        const focusPoint = section.title || '争议事项';
        const sectionText = section.content;

        // 识别对方观点
        const opponentArg = extractOpponentArgument(sectionText);
        // 识别我方观点
        const ourArg = extractOurArgument(sectionText);
        // 提取证据
        const opponentEvidenceNames = extractEvidenceFromText(sectionText, 'opponent');
        const ourEvidenceNames = extractEvidenceFromText(sectionText, 'our');
        // 提取法律依据
        const ourLegalBasis = extractLegalBasis(sectionText);
        const opponentLegalBasis = extractLegalBasis(sectionText);
        // 提取金额
        const ourAmount = extractAmount(sectionText);
        const opponentAmount = extractAmount(sectionText);

        // 添加证据到全局列表
        opponentEvidenceNames.forEach((name: string) => {
          opponentEvidence.push({
            id: evidenceId++,
            name,
            category: '书证',
            source: '对方提供',
            proveContent: opponentArg.substring(0, 100),
            status: 'valid' as const,
          });
        });

        ourEvidenceNames.forEach((name: string) => {
          ourEvidence.push({
            id: evidenceId++,
            name,
            category: '书证',
            source: '我方提供',
            proveContent: ourArg.substring(0, 100),
            status: 'valid' as const,
          });
        });

        // 构建冲突条目
        conflicts.push({
          id: conflictId++,
          focusPoint,
          ourEvidence: ourEvidenceNames.map((name: string, idx: number) => ({
            id: idx + 1,
            name,
            category: '书证',
            source: '我方',
            proveContent: '',
            status: 'valid',
          })),
          opponentEvidence: opponentEvidenceNames.map((name: string, idx: number) => ({
            id: idx + 1,
            name,
            category: '书证',
            source: '对方',
            proveContent: '',
            status: 'valid',
          })),
          ourArgument: ourArg + (ourAmount ? `（涉及金额：${ourAmount}）` : ''),
          opponentArgument: opponentArg + (opponentAmount ? `（涉及金额：${opponentAmount}）` : ''),
          analysis: sectionText.substring(0, 500),
          advantage: 'neutral' as const,
        });

        // 构建诉求
        if (ourArg) {
          ourClaims.push({
            id: claimId++,
            number: String(claimId - 1),
            content: ourArg.replace(/（金额[^）]+）/g, '').trim(),
            legalBasis: ourLegalBasis,
            amount: ourAmount,
            type: 'our',
          });
        }

        if (opponentArg) {
          opponentClaims.push({
            id: claimId++,
            number: String(claimId - 1),
            content: opponentArg.replace(/（金额[^）]+）/g, '').trim(),
            legalBasis: opponentLegalBasis,
            amount: opponentAmount,
            type: 'opponent',
          });
        }
      }
    }

    // 最终兜底：如果连段落拆分都没能提取出冲突，创建一个综合分析条目
    if (conflicts.length === 0) {
      const allEvidence = extractEvidenceFromText(text);
      const allLegalBasis = extractLegalBasis(text);
      const allAmount = extractAmount(text);
      const opponentArg = extractOpponentArgument(text);
      const ourArg = extractOurArgument(text);

      allEvidence.forEach((name: string) => {
        // 无法区分归属时，同时加入双方
        ourEvidence.push({
          id: evidenceId++,
          name,
          category: '书证',
          source: '我方提供',
          proveContent: '',
          status: 'valid' as const,
        });
        opponentEvidence.push({
          id: evidenceId++,
          name,
          category: '书证',
          source: '对方提供',
          proveContent: '',
          status: 'valid' as const,
        });
      });

      conflicts.push({
        id: conflictId++,
        focusPoint: '综合分析',
        ourEvidence: allEvidence.map((name: string, idx: number) => ({
          id: idx + 1,
          name,
          category: '书证',
          source: '我方',
          proveContent: '',
          status: 'valid',
        })),
        opponentEvidence: allEvidence.map((name: string, idx: number) => ({
          id: idx + 1,
          name,
          category: '书证',
          source: '对方',
          proveContent: '',
          status: 'valid',
        })),
        ourArgument: ourArg || '我方主张待整理',
        opponentArgument: opponentArg || '对方主张待整理',
        analysis: text.substring(0, 500),
        advantage: 'neutral' as const,
      });

      if (ourArg) {
        ourClaims.push({
          id: claimId++,
          number: String(claimId - 1),
          content: ourArg.replace(/（金额[^）]+）/g, '').trim(),
          legalBasis: allLegalBasis,
          amount: allAmount,
          type: 'our',
        });
      }

      if (opponentArg) {
        opponentClaims.push({
          id: claimId++,
          number: String(claimId - 1),
          content: opponentArg.replace(/（金额[^）]+）/g, '').trim(),
          legalBasis: allLegalBasis,
          amount: allAmount,
          type: 'opponent',
        });
      }
    }
  }

  // 关键：永远不返回 undefined（只要文本非空且非错误）
  return {
    ourClaims,
    opponentClaims,
    ourEvidence,
    opponentEvidence,
    conflicts,
  };
};

// 将文本按段落/章节拆分
const splitIntoSections = (text: string): { title: string; content: string }[] => {
  const sections: { title: string; content: string }[] = [];
  const lines = text.split('\n');

  let currentTitle = '';
  let currentContent: string[] = [];

  // 章节标题模式：一、  1.  （一）  第一  【xxx】 等
  const sectionHeaderRegex = /^([一二三四五六七八九十]+[、\.]|[\d]+[\.\)、]+|[（(][一二三四五六七八九十\d]+[）)]|第[一二三四五六七八九十\d]+[章节部分]|【[^】]+】)/;

  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) continue;

    if (sectionHeaderRegex.test(trimmed)) {
      // 保存上一个section
      if (currentContent.length > 0) {
        sections.push({
          title: currentTitle || '争议事项',
          content: currentContent.join('\n'),
        });
      }
      // 提取标题（去掉编号前缀）
      currentTitle = trimmed.replace(/^[一二三四五六七八九十]+[、\.]\s*|^\d+[\.\)、]\s*|^[（(][一二三四五六七八九十\d]+[）)]\s*|^第[一二三四五六七八九十\d]+[章节部分]\s*|^[【\[]|[】\]]$/g, '').trim();
      if (!currentTitle) currentTitle = trimmed;
      currentContent = [trimmed];
    } else {
      currentContent.push(trimmed);
    }
  }

  // 保存最后一个section
  if (currentContent.length > 0) {
    sections.push({
      title: currentTitle || '争议事项',
      content: currentContent.join('\n'),
    });
  }

  return sections;
};

// 从文本中提取对方观点
const extractOpponentArgument = (text: string): string => {
  // 尝试匹配带有明确前缀的对方观点
  const patterns = [
    /(?:对方|被告|原告反诉|反诉方|被申请人)(?:的)?(?:观点|主张|诉求|意见|辩称|抗辩|陈述|认为)[：:]\s*(.+?)(?=\n|$)/,
    /(?:对方|被告|反诉方|被申请人)(?:主张|认为|辩称|提出)[：:，,]?\s*(.+?)(?=\n|$)/,
    /(?:对方|被告|反诉方|被申请人)[：:]\s*(.+?)(?=\n|$)/,
  ];

  for (const pattern of patterns) {
    const match = text.match(pattern);
    if (match && match[1]) {
      return match[1].trim();
    }
  }

  // 尝试从包含对方关键词的句子中提取
  const sentences = text.split(/[。\n；;]/);
  const opponentSentences: string[] = [];
  for (const sentence of sentences) {
    const trimmed = sentence.trim();
    if (trimmed && (trimmed.includes('对方') || trimmed.includes('被告') || trimmed.includes('反诉'))) {
      opponentSentences.push(trimmed);
    }
  }

  if (opponentSentences.length > 0) {
    return opponentSentences.join('；');
  }

  return '';
};

// 从文本中提取我方观点
const extractOurArgument = (text: string): string => {
  // 尝试匹配带有明确前缀的我方观点
  const patterns = [
    /(?:我方|原告|申请人|本方)(?:的)?(?:观点|主张|诉求|意见|反驳|抗辩|答辩|陈述|认为)[：:]\s*(.+?)(?=\n|$)/,
    /(?:我方|原告|申请人|本方)(?:主张|认为|抗辩|答辩|提出)[：:，,]?\s*(.+?)(?=\n|$)/,
    /(?:我方|原告|申请人|本方)[：:]\s*(.+?)(?=\n|$)/,
  ];

  for (const pattern of patterns) {
    const match = text.match(pattern);
    if (match && match[1]) {
      return match[1].trim();
    }
  }

  // 尝试从包含我方关键词的句子中提取
  const sentences = text.split(/[。\n；;]/);
  const ourSentences: string[] = [];
  for (const sentence of sentences) {
    const trimmed = sentence.trim();
    if (trimmed && (trimmed.includes('我方') || trimmed.includes('原告') || trimmed.includes('申请人') || trimmed.includes('本方'))) {
      ourSentences.push(trimmed);
    }
  }

  if (ourSentences.length > 0) {
    return ourSentences.join('；');
  }

  return '';
};

// 从文本中提取金额（增强版）
const extractAmount = (text: string): string | undefined => {
  // 匹配"金额：XXX"或"（金额：XXX）"
  const amountPrefixMatch = text.match(/(?:金额[：:]\s*|[（(]金额[：:]?\s*)([^，；。）\n]+)/);
  if (amountPrefixMatch) return amountPrefixMatch[1].trim();

  // 匹配"赔偿XXX元"、"违约金XXX元"、"损失XXX元"、"共计XXX元"
  const labeledMatch = text.match(/(?:赔偿|违约金|损失|共计|合计|总计|欠款|本金|利息|罚息|滞纳金)[：:]?\s*(\d[\d,，]*\.?\d*\s*[万亿]?元?)/);
  if (labeledMatch) {
    const val = labeledMatch[1].replace(/[,，]/g, '');
    return val.endsWith('元') ? val : val + '元';
  }

  // 匹配数字+万/亿+元格式
  const wanYiMatch = text.match(/(\d[\d,，]*\.?\d*)\s*([万亿])\s*元/);
  if (wanYiMatch) {
    return wanYiMatch[1].replace(/[,，]/g, '') + wanYiMatch[2] + '元';
  }

  // 匹配数字+元格式
  const numMatch = text.match(/(\d{1,3}(,\d{3})*\.?\d*)\s*元/);
  if (numMatch) return numMatch[1] + '元';

  return undefined;
};

// 从文本中提取证据列表（增强版）
// side 参数用于兜底解析时区分证据归属：'our' 偏向我方关键词附近，'opponent' 偏向对方关键词附近
const extractEvidenceFromText = (text: string, side?: 'our' | 'opponent'): string[] => {
  const evidenceList: string[] = [];
  const seen = new Set<string>();

  const addEvidence = (name: string) => {
    const trimmed = name.trim();
    if (trimmed && !seen.has(trimmed)) {
      seen.add(trimmed);
      evidenceList.push(trimmed);
    }
  };

  // 1. 匹配"关键证据：xxx"或"证据：xxx"或"证据包括：xxx"
  const evidencePrefixMatch = text.match(/(?:关键)?证据(?:包括)?[：:]\s*(.+?)(?=\s*(?:法律依据|核心|$))/);
  if (evidencePrefixMatch) {
    const evidenceStr = evidencePrefixMatch[1];
    const items = evidenceStr.split(/[,，、;；]/).map(s => s.trim()).filter(s => s.length > 0);
    items.forEach(addEvidence);
  }

  // 2. 匹配特定证据名称模式
  const evidenceNamePatterns = [
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+合同/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+协议/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+鉴定(?:报告|意见|书)?/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+报告/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+通知书/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+判决书/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+裁定书/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+笔录/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+发票/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+收据/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+转账记录/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+聊天记录/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+照片/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+视频/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+录音/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+证人(?:证言|陈述)?/g,
    /[\u4e00-\u9fa5a-zA-Z0-9（）()]+公证书/g,
    /证据\d+[：:]/g,
  ];

  for (const pattern of evidenceNamePatterns) {
    const matches = text.matchAll(pattern);
    for (const match of matches) {
      let name = match[0].trim();
      // 清理前缀编号
      name = name.replace(/^\d+[\.\)、]\s*/, '');
      if (name.length >= 2 && name.length <= 50) {
        addEvidence(name);
      }
    }
  }

  // 3. 匹配《》中的证据名称（排除法律条文，法律条文通常含"法"、"条例"等）
  const bookMatches = text.matchAll(/《([^》]+)》/g);
  for (const match of bookMatches) {
    const name = match[1].trim();
    // 排除明显的法律条文
    if (name && !/(?:法|条例|规定|办法|规则|细则|解释|意见|通知|决定|决议|章程|通则|总则|分则|编|章)$/.test(name)) {
      addEvidence(`《${name}》`);
    }
  }

  // 4. 如果指定了 side，尝试在对应关键词附近寻找额外证据
  if (side) {
    const sideKeyword = side === 'our' ? /(?:我方|原告|申请人|本方)/ : /(?:对方|被告|被申请人|反诉)/;
    const sideSentences = text.split(/[。；;]/).filter(s => sideKeyword.test(s));
    for (const sentence of sideSentences) {
      // 在该方的句子中再次查找证据名称
      for (const pattern of evidenceNamePatterns) {
        const matches = sentence.matchAll(pattern);
        for (const match of matches) {
          let name = match[0].trim();
          name = name.replace(/^\d+[\.\)、]\s*/, '');
          if (name.length >= 2 && name.length <= 50) {
            addEvidence(name);
          }
        }
      }
    }
  }

  return evidenceList;
};

// 从文本中提取法律依据（增强版）
const extractLegalBasis = (text: string): string[] => {
  const basisList: string[] = [];
  const seen = new Set<string>();

  const addBasis = (basis: string) => {
    const trimmed = basis.trim();
    if (trimmed && !seen.has(trimmed)) {
      seen.add(trimmed);
      basisList.push(trimmed);
    }
  };

  // 1. 匹配"法律依据：xxx"前缀
  const basisPrefixMatch = text.match(/法律依据[：:]\s*(.+?)(?=\s*(?:核心|关键|金额|证据|$))/);
  if (basisPrefixMatch) {
    const basisStr = basisPrefixMatch[1];
    const items = basisStr.split(/[,，、;；]/).map(s => s.trim()).filter(s => s.length > 0);
    items.forEach(addBasis);
  }

  // 2. 匹配"根据/依据/依照/参照《xxx法》第xxx条"模式
  const accordingPatterns = [
    /(?:根据|依据|依照|参照)《([^》]+)》(?:第([一二三四五六七八九十百千\d]+条[，、；]?\s*(?:第[一二三四五六七八九十百千\d]+[款项]?[，、；]?\s*)*))/g,
    /(?:根据|依据|依照|参照)《([^》]+)》/g,
  ];

  for (const pattern of accordingPatterns) {
    const matches = text.matchAll(pattern);
    for (const match of matches) {
      const lawName = match[1];
      const articlePart = match[2] || '';
      if (articlePart) {
        addBasis(`《${lawName}》${articlePart.trim()}`);
      }
    }
  }

  // 3. 直接匹配《xxx法》第xxx条模式（无前缀）
  const directLawMatches = text.matchAll(/《([^》]*(?:法|条例|规定|办法|规则|细则|解释|意见|通知|决定|决议|章程|通则|总则|分则)[^》]*)》(?:第([一二三四五六七八九十百千\d]+条[，、；]?\s*(?:第[一二三四五六七八九十百千\d]+[款项]?[，、；]?\s*)*))/g);
  for (const match of directLawMatches) {
    const lawName = match[1];
    const articlePart = match[2] || '';
    if (articlePart) {
      addBasis(`《${lawName}》${articlePart.trim()}`);
    }
  }

  // 5. 匹配"第X条"独立出现（前面没有书名号但可能属于某个法律）
  // 首先收集所有已识别的法律名称，用于后续组合
  let lastKnownLawName = '';
  
  // 从已有结果中提取最近的法律名称
  for (const basis of basisList) {
    const lawMatch = basis.match(/《([^》]+)》/);
    if (lawMatch) {
      lastKnownLawName = lawMatch[1];
    }
  }
  
  // 也从原文中查找最后一个出现的法律名称作为备选
  const allLawMatches = text.matchAll(/《([^》]*(?:法|条例|规定|办法|规则|细则|解释|意见|通知|决定|决议|章程|通则|总则|分则)[^》]*)》/g);
  let textLastLawName = '';
  for (const match of allLawMatches) {
    textLastLawName = match[1];
  }
  
  // 使用文本中最后出现的法律名称（更准确）
  if (textLastLawName && !lastKnownLawName) {
    lastKnownLawName = textLastLawName;
  }

  // 匹配独立的"第X条"模式
  const articleOnlyMatches = text.matchAll(/第([一二三四五六七八九十百千\d]+条)/g);
  for (const match of articleOnlyMatches) {
    const articleText = match[1];
    
    // 检查这个匹配是否已经被前面的步骤捕获（避免重复）
    const fullMatchStart = match.index;
    const precedingChar = fullMatchStart > 0 ? text[fullMatchStart - 1] : '';
    
    // 如果前一个字符是》，说明已经在步骤2-4中被捕获了，跳过
    if (precedingChar === '》') {
      continue;
    }
    
    // 如果有已知法律名称，组合成完整引用
    if (lastKnownLawName) {
      addBasis(`《${lastKnownLawName}》${articleText}`);
    } else {
      // 没有法律名称时，仍然添加（保持原有行为），但尝试从上下文推断
      // 查找该位置之前最近的《xxx法》
      const textBeforeMatch = text.substring(0, fullMatchStart);
      const nearestLawMatch = textBeforeMatch.match(/《([^》]*(?:法|条例|规定|办法|规则|细则|解释|意见|通知|决定|决议|章程|通则|总则|分则)[^》]*)》[^《]*$/);
      if (nearestLawMatch) {
        addBasis(`《${nearestLawMatch[1]}》${articleText}`);
        // 更新lastKnownLawName以便后续使用
        lastKnownLawName = nearestLawMatch[1];
      } else {
        // 真的找不到法律名称，只添加条款号（兜底）
        addBasis(articleText);
      }
    }
  }

  return basisList.length > 0 ? basisList : ['待补充'];
};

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
  _skipped?: boolean;
  _parse_warning?: string;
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
    handler: undefined,
  });
  const [pagination, setPagination] = useState({ current: 1, pageSize: 10 });
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [uploadDocs, setUploadDocs] = useState<UploadDocument[]>([]);
  const [uploading, setUploading] = useState(false);
  const [parsing, setParsing] = useState(false);
  const [parseProgress, setParseProgress] = useState(0);
  const [selectedRowKeys, setSelectedRowKeys] = useState<React.Key[]>([]);
  const [aiModalVisible, setAiModalVisible] = useState(false);
  const [aiModalLoading, setAiModalLoading] = useState(false);
  const [aiSummaryData, setAiSummaryData] = useState<CaseSummaryResult | null>(null);
  const [aiModalCaseName, setAiModalCaseName] = useState('');
  const [modelSelectVisible, setModelSelectVisible] = useState(false);
  const [selectedModel, setSelectedModel] = useState<string>('local');
  const [pendingCaseId, setPendingCaseId] = useState<number | null>(null);

  const { data: currentUser } = useQuery('currentUser', authApi.getCurrentUser);

  const { data: handlersList } = useQuery('handlers', handlerApi.getHandlers);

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

  const handleAiSummary = (record: Case) => {
    setAiModalCaseName(record.case_name);
    setPendingCaseId(record.id);
    setModelSelectVisible(true);
  };

  const handleModelConfirm = async () => {
    if (!pendingCaseId) return;
    setModelSelectVisible(false);
    setAiModalVisible(true);
    setAiModalLoading(true);
    setAiSummaryData(null);
    try {
      const result = await aiApi.getCaseSummary(pendingCaseId, selectedModel);
      console.log('AI Summary Result:', result);
      console.log('claim_comparison:', result.claim_comparison);
      console.log('claim_comparison length:', result.claim_comparison?.length);
      setAiSummaryData(result);
    } catch (e: any) {
      message.error(e?.response?.data?.detail || 'AI分析失败');
    } finally {
      setAiModalLoading(false);
      setPendingCaseId(null);
    }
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
    const skippedCases: ParsedCase[] = [];
    uploadDocs.forEach(doc => {
      if (doc.parsedCases) {
        doc.parsedCases.forEach(c => {
          if (c._skipped) {
            skippedCases.push(c);
          } else if (!c.error) {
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
    const failedCases: { caseData: ParsedCase; error: string }[] = [];

    for (const caseData of allCases) {
      try {
        const newCase: Partial<Case> = {
          case_number: caseData.case_number || '',
          case_name: caseData.case_name || caseData.summary?.substring(0, 50) || '未命名案件',
          case_type: (caseData.case_type || '诉讼') as any,
          risk_level: (caseData.risk_level || '普通') as any,
          stage: (caseData.stage || '立案') as any,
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
      } catch (e: any) {
        failedCases.push({
          caseData,
          error: e?.response?.data?.detail || e?.message || '未知错误',
        });
      }
    }

    const totalProcessed = newCount + existingCount;
    if (totalProcessed > 0 || failedCases.length > 0) {
      let msg = `成功处理 ${totalProcessed} 个案件`;
      if (existingCount > 0) {
        msg += `（其中 ${existingCount} 个为更新已有案件）`;
      }
      if (skippedCases.length > 0) {
        msg += `，过滤 ${skippedCases.length} 条无效数据`;
      }
      if (failedCases.length > 0) {
        msg += `，失败 ${failedCases.length} 个`;
      }
      message.success(msg);

      if (failedCases.length > 0 || skippedCases.length > 0) {
        Modal.info({
          title: '案件处理详情',
          width: 700,
          content: (
            <div>
              {failedCases.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4 style={{ color: '#ff4d4f' }}>创建失败 ({failedCases.length}条)</h4>
                  <ul style={{ maxHeight: 200, overflow: 'auto', paddingLeft: 20 }}>
                    {failedCases.map((item, idx) => (
                      <li key={idx} style={{ marginBottom: 8 }}>
                        <strong>{item.caseData.case_name || '未命名'}</strong>
                        <br />
                        <span style={{ color: '#888' }}>案号: {item.caseData.case_number || '-'}</span>
                        <br />
                        <span style={{ color: '#ff4d4f' }}>错误: {item.error}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {skippedCases.length > 0 && (
                <div>
                  <h4 style={{ color: '#faad14' }}>已过滤无效数据 ({skippedCases.length}条)</h4>
                  <ul style={{ maxHeight: 200, overflow: 'auto', paddingLeft: 20 }}>
                    {skippedCases.map((c, idx) => (
                      <li key={idx} style={{ marginBottom: 8 }}>
                        <strong>{c.case_name || '未命名'}</strong>
                        <br />
                        <span style={{ color: '#888' }}>案号: {c.case_number || '-'}</span>
                        <br />
                        <span style={{ color: '#faad14' }}>{c._parse_warning || '数据不完整'}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ),
          okText: '关闭',
        });
      }

      setUploadDocs([]);
      setFilters({
        case_type: undefined,
        risk_level: undefined,
        stage: undefined,
        keyword: '',
        handler: undefined,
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
      title: '案号',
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
      title: '承办人',
      dataIndex: 'handlers',
      key: 'handlers',
      width: 150,
      align: 'center',
      render: (val: string) => val ? JSON.parse(val).join('、') : '-',
    },
    {
      title: 'AI总结',
      key: 'ai_summary',
      width: 80,
      align: 'center',
      render: (_: any, record: Case) => (
        <Tooltip title="AI案件分析">
          <Button
            type="link"
            icon={<RobotOutlined style={{ fontSize: 18, color: '#722ed1' }} />}
            onClick={() => handleAiSummary(record)}
          />
        </Tooltip>
      ),
    },
    {
      title: '操作',
      key: 'action',
      width: 120,
      align: 'center',
      render: (_: any, record: Case) => (
        <Space>
          <Tooltip title="查看">
            <Button type="link" icon={<EyeOutlined />} onClick={() => navigate(`/cases/${record.id}`)} />
          </Tooltip>
          <Tooltip title="编辑">
            <Button type="link" icon={<EditOutlined />} onClick={() => navigate(`/cases/${record.id}/edit`)} />
          </Tooltip>
          {currentUser?.role === '部门负责人' && (
            <Tooltip title="删除">
              <Button type="link" danger icon={<DeleteOutlined />} onClick={() => handleDelete(record.id)} />
            </Tooltip>
          )}
        </Space>
      ),
    },
  ];

  const uploadColumns: TableProps<UploadDocument>['columns'] = [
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

  const parsedCaseColumns: TableProps<ParsedCase>['columns'] = [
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
              onChange={(e) => { setFilters({ ...filters, keyword: e.target.value }); setPagination({ current: 1, pageSize: pagination.pageSize }); }}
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
              onChange={(value) => { setFilters({ ...filters, case_type: value }); setPagination({ current: 1, pageSize: pagination.pageSize }); }}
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
              onChange={(value) => { setFilters({ ...filters, risk_level: value }); setPagination({ current: 1, pageSize: pagination.pageSize }); }}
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
              onChange={(value) => { setFilters({ ...filters, stage: value }); setPagination({ current: 1, pageSize: pagination.pageSize }); }}
              options={[
                { label: '立案', value: '立案' },
                { label: '一审', value: '一审' },
                { label: '二审', value: '二审' },
                { label: '再审', value: '再审' },
                { label: '已结案', value: '已结案' },
              ]}
            />
            <Select
              placeholder="承办人"
              allowClear
              style={{ width: 180 }}
              value={filters.handler}
              onChange={(value) => { setFilters({ ...filters, handler: value }); setPagination({ current: 1, pageSize: pagination.pageSize }); }}
              options={handlersList?.filter((h: Handler) => h.is_active).map((h: Handler) => ({ label: h.name, value: h.name })) || []}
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
        title="选择AI分析模型"
        open={modelSelectVisible}
        onCancel={() => setModelSelectVisible(false)}
        onOk={handleModelConfirm}
        okText="开始分析"
        cancelText="取消"
        width={450}
      >
        <div style={{ padding: '16px 0' }}>
          <p style={{ marginBottom: 16, color: '#666' }}>请为案件 <strong>{aiModalCaseName}</strong> 选择分析模型：</p>
          <Select
            style={{ width: '100%' }}
            value={selectedModel}
            onChange={(value) => setSelectedModel(value)}
            options={[
              { label: '本地模型 (Ollama)', value: 'local' },
              { label: 'GPT (OpenAI)', value: 'gpt' },
              { label: 'Groq', value: 'groq' },
              { label: 'Kimi (Moonshot)', value: 'kimi' },
            ]}
          />
          <p style={{ marginTop: 12, fontSize: 12, color: '#999' }}>
            提示：GPT、Groq、Kimi 目前暂使用本地模型代理，后续将接入真实API。
          </p>
        </div>
      </Modal>

      <Modal
        title={
          <Space>
            <RobotOutlined style={{ color: '#722ed1', fontSize: 20 }} />
            <span>AI案件分析报告</span>
            <Tag color="purple">{aiModalCaseName}</Tag>
          </Space>
        }
        open={aiModalVisible}
        onCancel={() => setAiModalVisible(false)}
        width={1000}
        footer={[
          <Button key="close" onClick={() => setAiModalVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        {aiModalLoading ? (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <Progress percent={100} status="active" showInfo={false} style={{ width: '80%' }} />
            <p style={{ marginTop: 16, color: '#888' }}>AI正在分析案件，请稍候...</p>
          </div>
        ) : aiSummaryData ? (
          <Tabs
            defaultActiveKey="summary"
            style={{ background: '#fafafa', padding: '0 12px', borderRadius: 8 }}
            items={[
              {
                key: 'summary',
                label: (
                  <span>
                    <ProfileTwoTone twoToneColor="#1890ff" style={{ marginRight: 6 }} />
                    案件摘要
                  </span>
                ),
                children: (
                  <Card
                    style={{ marginTop: 12, borderLeft: '4px solid #1890ff' }}
                    styles={{ body: { padding: '20px 24px', minHeight: 400 } }}
                  >
                    <AiReportContent content={aiSummaryData.case_summary} type="text" />
                  </Card>
                ),
              },
              {
                key: 'claim',
                label: (
                  <span>
                    <AlertTwoTone twoToneColor="#fa8c16" style={{ marginRight: 6 }} />
                    诉求与证据对抗
                  </span>
                ),
                children: (
                  <div style={{ marginTop: 12, minHeight: 400 }}>
                    <ClaimEvidenceAnalysis
                      data={parseClaimEvidenceData(aiSummaryData.claim_comparison)}
                    />
                  </div>
                ),
              },
              {
                key: 'documents',
                label: (
                  <span>
                    <FileTextTwoTone twoToneColor="#52c41a" style={{ marginRight: 6 }} />
                    材料清单
                  </span>
                ),
                children: (
                  <Card
                    style={{ marginTop: 12, borderLeft: '4px solid #52c41a' }}
                    styles={{ body: { padding: '20px 24px', minHeight: 400 } }}
                  >
                    <AiReportContent content={aiSummaryData.document_list} type="auto" />
                  </Card>
                ),
              },
              {
                key: 'risk',
                label: (
                  <span>
                    <SafetyCertificateTwoTone twoToneColor="#f5222d" style={{ marginRight: 6 }} />
                    法律风险分析
                  </span>
                ),
                children: (
                  <Card
                    style={{ marginTop: 12, borderLeft: '4px solid #f5222d' }}
                    styles={{ body: { padding: '20px 24px', minHeight: 400 } }}
                  >
                    <AiReportContent content={aiSummaryData.legal_risk_analysis} type="text" />
                  </Card>
                ),
              },
            ]}
          />
        ) : null}
      </Modal>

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
            rowExpandable: (record) => !!(record.parsedCases && record.parsedCases.length > 0),
          }}
        />
      </Modal>
    </div>
  );
};

export default CaseList;
