import React, { useState, useRef, useEffect, useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import * as XLSX from 'xlsx';
import { useAuth } from '../context/AuthContext';
import { AuthView } from '../components/AuthView';

// ─── Types ─────────────────────────────────────────────────────────────────

interface ChatMessage {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    result?: SearchResult;
    timestamp: Date;
}

interface SearchResult {
    summary: string;
    contractors: any[];
}

interface ChatMetadata {
    id: string;
    title: string;
    timestamp: number;
}

interface SearchEvent {
    type: string;
    message?: string;
    data?: any;
    step?: number;
    total_steps?: number;
}

const COMPANY_TYPES = ['Производитель', 'OEM/ODM', 'Контрактное производство', 'Дистрибьютор'];
const REGIONS = ['Россия', 'СНГ', 'Китай', 'Турция', 'Европа', 'Ближний Восток', 'Весь мир'];

const QUICK_CHIPS = [
    'Поставщики РТИ Россия',
    'Металлопрокат из Китая',
    'OEM электроника Турция',
    'Запчасти для спецтехники',
    'Полимеры и пластик СНГ',
];

// ─── Markdown Renderer ────────────────────────────────────────────────────────

function renderMarkdown(md: string): string {
    let html = md
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/```[\w]*\n?([\s\S]*?)```/g, '<pre class="md-code"><code>$1</code></pre>')
        .replace(/^## (.+)$/gm, '<h2 class="md-h2">$1</h2>')
        .replace(/^### (.+)$/gm, '<h3 class="md-h3">$1</h3>')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/^---+$/gm, '<hr class="md-hr" />')
        .replace(/(\|.+\|\n)+/g, (table) => processTable(table))
        .replace(/^(\d+)\.\s(.+)$/gm, '<div class="md-li md-li-num"><span class="md-li-marker">$1.</span><span>$2</span></div>')
        .replace(/^[-*]\s(.+)$/gm, '<div class="md-li"><span class="md-li-dot">•</span><span>$1</span></div>')
        .replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer" class="md-link md-link-icon">$1 ↗</a>')
        .replace(/`([^`]+)`/g, '<code class="md-inline-code">$1</code>')
        .replace(/(?<!href=["'])(https?:\/\/[^\s<>"')\],\u0022]+)/g, (url) => {
            const display = url.length > 45 ? url.slice(0, 42) + '…' : url;
            return `<a href="${url}" target="_blank" rel="noopener noreferrer" class="md-link md-link-bare" title="${url}">${display} ↗</a>`;
        })
        .replace(/\n\n+/g, '<div class="md-spacer"></div>');
    return html;
}

function processTable(tableStr: string): string {
    const lines = tableStr.trim().split('\n').filter(l => l.includes('|'));
    if (lines.length < 2) return tableStr;
    const parseRow = (line: string) => line.split('|').slice(1, -1).map(c => c.trim());
    const headers = parseRow(lines[0]);
    const rows = lines.slice(2).map(parseRow).filter(r => r.some(c => c));
    const th = headers.map(h => `<th>${h}</th>`).join('');
    const tbody = rows.map(row => {
        const tds = row.map(cell => {
            let cls = '';
            if (/высокий|высокая/i.test(cell)) cls = 'td-green';
            if (/средний|средняя/i.test(cell)) cls = 'td-yellow';
            if (/низкий|низкая/i.test(cell)) cls = 'td-red';
            return `<td class="${cls}">${cell}</td>`;
        }).join('');
        return `<tr>${tds}</tr>`;
    }).join('');
    return `<div class="md-table-wrapper"><table><thead><tr>${th}</tr></thead><tbody>${tbody}</tbody></table></div>`;
}

// ─── Component ──────────────────────────────────────────────────────────────

export const SearchPage: React.FC = () => {
    const { token, userEmail, logout, isAuthenticated } = useAuth();
    const navigate = useNavigate();

    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [query, setQuery] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [isConnected, setIsConnected] = useState(false);
    const [statusMessage, setStatusMessage] = useState('');
    
    // UI state
    const [activeChatId, setActiveChatId] = useState<string | null>(null);
    const [chats, setChats] = useState<ChatMetadata[]>([]);
    const [targetType, setTargetType] = useState('Производитель');
    const [region, setRegion] = useState('Россия');

    const chatEndRef = useRef<HTMLDivElement>(null);
    const wsRef = useRef<WebSocket | null>(null);

    // 1. Load chat list on mount
    useEffect(() => {
        if (!isAuthenticated) return;
        const fetchChats = async () => {
            try {
                const res = await fetch('http://localhost:8000/api/v1/chats/', {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                if (res.status === 401) {
                    logout();
                    return;
                }
                if (res.ok) {
                    const data = await res.json();
                    setChats(data.map((c: any) => ({
                        id: c.id,
                        title: c.title,
                        timestamp: new Date(c.timestamp).getTime()
                    })));
                }
            } catch (err) { console.error('Error fetching chats:', err); }
        };
        fetchChats();
    }, [isAuthenticated, token, logout]);

    // 2. Load messages when switching chat
    useEffect(() => {
        if (!activeChatId || !isAuthenticated) {
            setMessages([]);
            return;
        }

        const fetchMessages = async () => {
            try {
                const res = await fetch(`http://localhost:8000/api/v1/chats/${activeChatId}`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                if (res.status === 401) {
                    logout();
                    return;
                }
                if (res.ok) {
                    const data = await res.json();
                    const msgs = data.messages || data || [];
                    setMessages(Array.isArray(msgs) ? msgs.map((m: any, i: number) => ({
                        id: (m.id ?? i).toString(),
                        role: m.role,
                        content: m.content,
                        timestamp: new Date(m.created_at || Date.now()),
                        result: m.result_json ? m.result_json : undefined
                    })) : []);
                }
            } catch (err) { console.error('Error loading messages:', err); }
        };
        fetchMessages();
    }, [activeChatId, isAuthenticated, token, logout]);


    const handleSend = useCallback((text: string) => {
        if (isLoading || !text.trim() || !isAuthenticated) return;

        let currentId = activeChatId;
        if (!currentId) {
            currentId = `chat_${Date.now()}`;
            setActiveChatId(currentId);
        }

        // Optimistic UI for sidebar
        setChats(prev => {
            const exists = prev.find(c => c.id === currentId);
            if (!exists) {
                const title = text.length > 40 ? text.substring(0, 37) + '...' : text;
                return [{ id: currentId!, title, timestamp: Date.now() }, ...prev];
            }
            return prev;
        });

        const newUserMsg: ChatMessage = {
            id: Date.now().toString(),
            role: 'user',
            content: text,
            timestamp: new Date(),
        };
        setMessages(prev => [...prev, newUserMsg]);
        setQuery('');
        setIsLoading(true);
        setStatusMessage('Подключение...');

        const ws = new WebSocket(`ws://localhost:8000/ws/search/${currentId}?token=${token}`);
        wsRef.current = ws;

        ws.onopen = () => {
            setIsConnected(true);
            ws.send(JSON.stringify({ 
                type: 'search', 
                query: text,
                config: { target_type: targetType, region: region }
            }));
        };

        ws.onmessage = (e) => {
            const data: SearchEvent = JSON.parse(e.data);
            if (data.type === 'status' || data.type === 'progress') {
                setStatusMessage(data.message || '');
            } else if (data.type === 'result') {
                const summary = data.data?.summary || 'Отчет сформирован, но текст пуст.';
                setMessages(prev => [...prev, {
                    id: Date.now().toString(),
                    role: 'assistant',
                    content: summary,
                    result: data.data,
                    timestamp: new Date(),
                }]);
                setIsLoading(false);
                setStatusMessage('');
            } else if (data.type === 'chat_reply') {
                setMessages(prev => [...prev, {
                    id: Date.now().toString(),
                    role: 'assistant',
                    content: data.message || 'Пустой ответ ассистента.',
                    timestamp: new Date(),
                }]);
                setIsLoading(false);
            } else if (data.type === 'error') {
                setStatusMessage(`Ошибка: ${data.message || 'Неизвестная ошибка'}`);
                setIsLoading(false);
            }
        };

        ws.onclose = () => {
            setIsConnected(false);
            setIsLoading(false);
        };

        ws.onerror = () => {
            setStatusMessage('Ошибка подключения');
            setIsLoading(false);
        };
    }, [activeChatId, isAuthenticated, token, targetType, region]);

    useEffect(() => {
        chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages, statusMessage]);

    const exportToExcel = (result: SearchResult) => {
        const data = result.contractors.map((c, idx) => ({
            '#': idx + 1,
            'Компания': c.name,
            'Страна': c.country,
            'Сайт': c.website,
            'Тип': c.type,
            'Производство': c.has_own_production ? 'Да' : 'Нет',
            'Доверие': c.trust_level
        }));
        const ws = XLSX.utils.json_to_sheet(data);
        const wb = XLSX.utils.book_new();
        XLSX.utils.book_append_sheet(wb, ws, "Поставщики");
        XLSX.writeFile(wb, `Contractors_${Date.now()}.xlsx`);
    };

    if (!isAuthenticated) return <AuthView />;

    return (
        <div className="search-container">
            {/* ─── Sidebar ─── */}
            <aside className="history-sidebar">
                <div className="hs-brand">
                    <div className="hs-logo">
                        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                            <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
                        </svg>
                    </div>
                    <span className="hs-brand-text">AI Поиск</span>
                </div>

                <button className="btn-new-chat" onClick={() => { setActiveChatId(null); setMessages([]); }}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                    Новый чат
                </button>

                <div className="history-list">
                    {chats.length === 0 && (
                        <div className="hs-empty">
                            <span className="hs-empty-icon">
                                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                            </span>
                            <span>Начните первый поиск</span>
                        </div>
                    )}
                    {chats.map(chat => (
                        <div key={chat.id} className={`hs-item ${activeChatId === chat.id ? 'active' : ''}`} onClick={() => setActiveChatId(chat.id)}>
                            <span className="hs-item-icon">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                            </span>
                            <span className="hs-item-title">{chat.title}</span>
                        </div>
                    ))}
                </div>

                <div className="hs-footer">
                    <div className="user-badge">
                        <div className="user-avatar-mini">{userEmail?.[0]?.toUpperCase() || '?'}</div>
                        <div className="user-info">
                            <span className="user-email">{userEmail}</span>
                            <span className="logout-btn" onClick={logout}>Выйти</span>
                        </div>
                    </div>
                </div>
            </aside>

            {/* ─── Main Content ─── */}
            <main className="search-content">
                <div className="chat-header">
                    <h1>AI Поиск Поставщиков</h1>
                    <div className="connection-status">
                        <span className={`status-dot ${isConnected ? 'online' : ''}`}></span>
                        {isConnected ? 'Подключено' : 'Ожидание'}
                    </div>
                </div>

                <div className="chat-area">
                    {messages.length === 0 && !isLoading && (
                        <div className="welcome-screen">
                            <div className="welcome-icon">
                                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="url(#grad1)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                                    <defs><linearGradient id="grad1" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" style={{stopColor:'#3b82f6'}}/><stop offset="100%" style={{stopColor:'#8b5cf6'}}/></linearGradient></defs>
                                    <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
                                </svg>
                            </div>
                            <h2>Какой товар ищем сегодня?</h2>
                            <p className="welcome-sub">Укажите параметры и я подберу проверенных поставщиков с контактами</p>
                            
                            <div className="sourcing-options">
                                <div className="option-group">
                                    <label>Тип компании</label>
                                    <select value={targetType} onChange={(e) => setTargetType(e.target.value)}>
                                        {COMPANY_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                                    </select>
                                </div>
                                <div className="option-group">
                                    <label>Регион поиска</label>
                                    <select value={region} onChange={(e) => setRegion(e.target.value)}>
                                        {REGIONS.map(r => <option key={r} value={r}>{r}</option>)}
                                    </select>
                                </div>
                            </div>

                            <div className="quick-chips">
                                <span className="quick-chips-label">Попробуйте:</span>
                                {QUICK_CHIPS.map(chip => (
                                    <button key={chip} className="quick-chip" onClick={() => handleSend(chip)}>
                                        {chip}
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {messages.map((msg) => (
                        <div key={msg.id} className={`message ${msg.role}`}>
                            <div className="message-avatar"></div>
                            <div className="message-content">
                                <div className="markdown-content" dangerouslySetInnerHTML={{ __html: renderMarkdown(msg.content) }} />
                                {msg.result && (
                                    <div className="results-actions">
                                        <button className="btn-export btn-excel" onClick={() => exportToExcel(msg.result!)}>Скачать Excel</button>
                                    </div>
                                )}
                            </div>
                        </div>
                    ))}

                    {isLoading && (
                        <div className="message assistant">
                            <div className="message-avatar"></div>
                            <div className="message-content loading-state">
                                <div className="spinner"></div>
                                <span>{statusMessage}</span>
                            </div>
                        </div>
                    )}
                    <div ref={chatEndRef} />
                </div>

                <div className="input-area">
                    <div className="input-box">
                        <input 
                            type="text" 
                            placeholder="Опишите, что ищете..." 
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            onKeyPress={(e) => e.key === 'Enter' && handleSend(query)}
                        />
                        <button className="btn-send" onClick={() => handleSend(query)} disabled={isLoading}>
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
                            </svg>
                        </button>
                    </div>
                </div>
            </main>
        </div>
    );
};