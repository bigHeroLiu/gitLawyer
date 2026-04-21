import React, { useState, useRef, useEffect } from 'react';
import { Button, Drawer, Input, Avatar, Spin, Badge } from 'antd';
import { MessageOutlined, CloseOutlined, SendOutlined, UserOutlined, LoadingOutlined } from '@ant-design/icons';
import api from '@/api';

const LawyerHatIcon: React.FC<{ style?: React.CSSProperties }> = (props) => (
  <svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor" style={props.style}>
    <path d="M12 2L3 7v2h2v9h2v-5h2v5h2v-9h2V7l-9-5zm0 2.5L17.5 7.5 12 10.5 6.5 7.5 12 4.5z" />
  </svg>
);

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

const ChatAI: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 0,
      role: 'assistant',
      content: '您好！我是法务小助手，可以帮您查询和分析台账数据。请问有什么可以帮您？',
      timestamp: new Date()
    }
  ]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date()
    };

    const assistantMessageId = Date.now() + 1;
    const assistantMessage: Message = {
      id: assistantMessageId,
      role: 'assistant',
      content: '',
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage, assistantMessage]);
    setInput('');
    setLoading(true);

    abortControllerRef.current = new AbortController();

    try {
      const token = localStorage.getItem('token');
      const apiBaseUrl = window.location.hostname === 'localhost'
        ? 'http://localhost:8000'
        : `${window.location.protocol}//${window.location.hostname}:8000`;
      const response = await fetch(`${apiBaseUrl}/api/v1/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {})
        },
        body: JSON.stringify({ message: input.trim() }),
        signal: abortControllerRef.current.signal
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let fullContent = '';

      if (reader) {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split('\n');

          for (const line of lines) {
            if (line.trim()) {
              fullContent += line;
              setMessages(prev => prev.map(msg =>
                msg.id === assistantMessageId
                  ? { ...msg, content: fullContent }
                  : msg
              ));
            }
          }
        }
      }

      if (!fullContent) {
        setMessages(prev => prev.map(msg =>
          msg.id === assistantMessageId
            ? { ...msg, content: '抱歉，我无法理解您的问题。' }
            : msg
        ));
      }
    } catch (error: any) {
      if (error.name === 'AbortError') {
        return;
      }
      console.error('Chat error:', error);

      let errorMessage = '抱歉，服务暂时不可用。请稍后重试。';

      if (error.response?.status === 401) {
        errorMessage = '请先登录后再使用AI助手。';
      } else if (error.message) {
        errorMessage = error.message;
      }

      setMessages(prev => prev.map(msg =>
        msg.id === assistantMessageId
          ? { ...msg, content: errorMessage }
          : msg
      ));
    } finally {
      setLoading(false);
      abortControllerRef.current = null;
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <>
      <div style={{
        position: 'fixed',
        bottom: 24,
        right: 24,
        zIndex: 1000,
      }}>
        <Badge dot={!open} offset={[-4, 4]}>
          <Button
            type="primary"
            shape="circle"
            size="large"
            icon={<MessageOutlined />}
            onClick={() => setOpen(true)}
            style={{
              width: 56,
              height: 56,
              boxShadow: '0 4px 16px rgba(24, 144, 255, 0.4)',
              background: 'linear-gradient(135deg, #1890ff 0%, #722ed1 100%)',
              border: 'none',
            }}
          />
        </Badge>
      </div>

      <Drawer
        title={
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <LawyerHatIcon style={{ fontSize: 20, color: '#1890ff' }} />
            <span>法务AI助手</span>
          </div>
        }
        placement="right"
        onClose={() => setOpen(false)}
        open={open}
        width={420}
        styles={{ 
          body: { padding: 0, display: 'flex', flexDirection: 'column' },
          header: { borderBottom: '1px solid #f0f0f0' }
        }}
        closeIcon={<CloseOutlined />}
      >
        <div style={{
          flex: 1,
          overflow: 'auto',
          padding: 16,
          background: '#f5f5f5',
        }}>
          {messages.map((msg) => (
            <div
              key={msg.id}
              style={{
                display: 'flex',
                justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
                marginBottom: 16,
              }}
            >
              {msg.role === 'assistant' && (
                <Avatar
                  icon={<LawyerHatIcon style={{ color: '#fff' }} />}
                  style={{ backgroundColor: '#1890ff', marginRight: 8, flexShrink: 0 }}
                  size={32}
                />
              )}
              <div
                style={{
                  maxWidth: '75%',
                  padding: '12px 16px',
                  borderRadius: msg.role === 'user' ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
                  background: msg.role === 'user' ? '#1890ff' : '#fff',
                  color: msg.role === 'user' ? '#fff' : '#333',
                  boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
                  whiteSpace: 'pre-wrap',
                  wordBreak: 'break-word',
                  lineHeight: 1.6,
                }}
              >
                {msg.content}
                {msg.role === 'assistant' && msg.id === messages[messages.length - 1]?.id && loading && (
                  <span style={{ display: 'inline-block', marginLeft: 4 }}><Spin indicator={<LoadingOutlined style={{ fontSize: 12 }} spin />} /></span>
                )}
              </div>
              {msg.role === 'user' && (
                <Avatar
                  icon={<UserOutlined />}
                  style={{ backgroundColor: '#722ed1', marginLeft: 8, flexShrink: 0 }}
                  size={32}
                />
              )}
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <div style={{
          padding: 16,
          borderTop: '1px solid #f0f0f0',
          background: '#fff',
        }}>
          <Input.TextArea
            placeholder="请输入您的问题，例如：'查询所有在办案件'、'统计本月新增案件数量'..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            autoSize={{ minRows: 1, maxRows: 4 }}
            disabled={loading}
            style={{
              borderRadius: 8,
              resize: 'none',
            }}
          />
          <div style={{ marginTop: 12, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: 11, color: '#999' }}>
              按 Enter 发送，Shift + Enter 换行
            </span>
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={sendMessage}
              loading={loading}
              style={{
                background: 'linear-gradient(135deg, #1890ff 0%, #722ed1 100%)',
                border: 'none',
              }}
            >
              发送
            </Button>
          </div>
        </div>
      </Drawer>
    </>
  );
};

export default ChatAI;