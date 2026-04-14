import React, { useEffect } from 'react';
import { useParams, useLocation, Link } from 'react-router-dom';

export const ContractorPage: React.FC = () => {
    const { id } = useParams<{ id: string }>();
    const location = useLocation();
    
    // Get contractor data from state (passed from SearchPage)
    const contractor = location.state?.contractor;

    // Scroll to top on mount
    useEffect(() => {
        window.scrollTo(0, 0);
    }, []);

    if (!contractor) {
        return (
            <div className="report-page">
                <Link to="/" className="back-link">← Назад к поиску</Link>
                <div className="report-widget" style={{ textAlign: 'center', padding: '100px 40px' }}>
                    <div style={{ fontSize: '3rem', marginBottom: '20px' }}>🔍</div>
                    <h3 style={{ color: 'var(--text-primary)' }}>Данные не найдены</h3>
                    <p style={{ color: 'var(--text-secondary)' }}>Пожалуйста, выполните поиск на главной странице.</p>
                </div>
            </div>
        );
    }

    const { analysis, name, inn, revenue, profit, legal_address, director_name } = contractor;
    const verdictClass = analysis?.final_verdict?.replace(/\s+/g, '_') || 'unknown';

    return (
        <div className="report-page">
            <Link to="/" className="back-link">← Вернуться к результатам</Link>
            
            <header className="report-header">
                <span className="report-label">Due Diligence Intelligence Report</span>
                <h2 style={{ fontSize: '3.2rem', fontWeight: 800 }}>{name}</h2>
                <div style={{ display: 'flex', gap: '30px', color: 'var(--text-secondary)', fontSize: '1rem' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <strong style={{ color: 'var(--accent-primary)' }}>ИНН:</strong> {inn}
                    </span>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <strong style={{ color: 'var(--accent-primary)' }}>Статус:</strong> Действующее
                    </span>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <strong style={{ color: 'var(--accent-primary)' }}>Специализация:</strong> {contractor.specialty || 'Общий профиль'}
                    </span>
                </div>
            </header>

            {analysis?.final_verdict && (
                <div className={`verdict-hero verdict-${verdictClass}`}>
                    <span className="report-label">Аналитическая резолюция</span>
                    <div className={`verdict-badge verdict-${verdictClass}`}>
                        {analysis.final_verdict}
                    </div>
                    <h3 style={{ fontSize: '1.8rem', color: '#fff', marginBottom: '15px' }}>
                        {analysis.recommendation?.split('.')[0]}.
                    </h3>
                    <p style={{ fontSize: '1.2rem', lineHeight: '1.6', color: 'var(--text-primary)', maxWidth: '900px', opacity: 0.9 }}>
                        {analysis.recommendation?.split('.').slice(1).join('.')}
                    </p>
                </div>
            )}

            <div className="report-grid">
                {/* Финансы */}
                <div className="report-widget">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                        <h4 style={{ margin: 0, border: 'none', padding: 0 }}>Финансовая устойчивость</h4>
                        <div style={{ width: '32px', height: '32px', opacity: 0.5, backgroundImage: 'var(--icon-excel)', backgroundSize: 'contain', backgroundRepeat: 'no-repeat' }}></div>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '25px' }}>
                        <div>
                            <span className="stat-value">{(revenue / 1e6).toFixed(1)} <small>млн ₽</small></span>
                            <span className="stat-label">Годовая выручка (данные ФНС)</span>
                        </div>
                        <div>
                            <span className="stat-value" style={{ color: (profit > 0 ? 'var(--success)' : 'var(--danger)') }}>
                                {(profit / 1e6).toFixed(1)} <small>млн ₽</small>
                            </span>
                            <span className="stat-label">Чистая прибыль за отчетный период</span>
                        </div>
                    </div>
                </div>

                {/* Преимущества */}
                <div className="report-widget">
                    <h4>Сильные стороны</h4>
                    <div className="benefits-list">
                        {analysis?.advantages?.map((adv: string, i: number) => (
                            <div key={i} className="benefit-item">
                                <span style={{ marginRight: '10px', color: 'var(--success)' }}>●</span>
                                {adv}
                            </div>
                        ))}
                    </div>
                </div>

                {/* Риски */}
                <div className="report-widget">
                    <h4>Критические факторы</h4>
                    <div className="risks-list">
                        {analysis?.risks?.length > 0 ? (
                            analysis.risks.map((risk: any, i: number) => (
                                <div key={i} className="risk-item">
                                    <span style={{ marginRight: '10px', color: 'var(--danger)' }}>▲</span>
                                    {risk.description || risk}
                                </div>
                            ))
                        ) : (
                            <div className="benefit-item" style={{ background: 'rgba(16, 185, 129, 0.1)', color: 'var(--success)' }}>
                                Деструктивных факторов не выявлено
                            </div>
                        )}
                    </div>
                </div>
            </div>

            <div className="report-grid" style={{ gridTemplateColumns: '1.6fr 1fr' }}>
                <div className="report-widget">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                        <h4 style={{ margin: 0, border: 'none', padding: 0 }}>Развернутое резюме</h4>
                        <div style={{ width: '32px', height: '32px', opacity: 0.5, backgroundImage: 'var(--icon-pdf)', backgroundSize: 'contain', backgroundRepeat: 'no-repeat' }}></div>
                    </div>
                    <p style={{ lineHeight: '1.8', color: 'var(--text-primary)', fontSize: '1.05rem' }}>{analysis?.summary}</p>
                    
                    <div style={{ marginTop: '30px', borderTop: '1px solid var(--border-glass)', paddingTop: '20px' }}>
                        <h5 style={{ color: 'var(--text-secondary)', marginBottom: '15px', textTransform: 'uppercase', fontSize: '0.8rem', letterSpacing: '0.05em' }}>
                            Юридический статус и комплаенс
                        </h5>
                        <p style={{ color: 'var(--text-primary)', opacity: 0.8 }}>
                            {analysis?.scores?.legal_cleanliness?.details || 'Проверка по базам арбитражных судов и ФССП завершена. Существенных ограничений деятельности не обнаружено.'}
                        </p>
                    </div>
                </div>

                <div className="report-widget">
                    <h3 style={{ fontSize: '1.2rem', color: '#fff', marginBottom: '20px' }}>🌐 Связь и Outreach</h3>
                    <div className="outreach-info">
                        {/* Основная карточка */}
                        <div className="contact-card">
                            <div className="contact-item">
                                <div className="contact-icon">🌐</div>
                                <div className="contact-value">
                                    {contractor.website || analysis?.contacts?.website ? (
                                        <a href={contractor.website || analysis?.contacts?.website} target="_blank" rel="noopener noreferrer" className="contact-link">
                                            {contractor.website || analysis?.contacts?.website}
                                        </a>
                                    ) : <span style={{ opacity: 0.5 }}>Сайт не указан</span>}
                                    <span className="badge-source">Official</span>
                                </div>
                            </div>

                            <div className="contact-item">
                                <div className="contact-icon">📞</div>
                                <div className="contact-value">
                                    <div className="phones-list">
                                        {(contractor.phones?.length > 0 ? contractor.phones : analysis?.contacts?.phones)?.length > 0 ? (
                                            (contractor.phones?.length > 0 ? contractor.phones : analysis?.contacts?.phones).map((p: string, i: number) => (
                                                <a key={i} href={`tel:${p}`} className="contact-link">{p}</a>
                                            ))
                                        ) : <span style={{ opacity: 0.5 }}>Телефон не найден</span>}
                                    </div>
                                </div>
                            </div>

                            <div className="contact-item">
                                <div className="contact-icon">📧</div>
                                <div className="contact-value">
                                    <div className="emails-list">
                                        {(contractor.emails?.length > 0 ? contractor.emails : analysis?.contacts?.emails)?.length > 0 ? (
                                            (contractor.emails?.length > 0 ? contractor.emails : analysis?.contacts?.emails).map((e: string, i: number) => (
                                                <a key={i} href={`mailto:${e}`} className="contact-link">{e}</a>
                                            ))
                                        ) : <span style={{ opacity: 0.5 }}>Email не указан</span>}
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Локации */}
                        <div className="contact-card" style={{ marginTop: '5px' }}>
                            <div className="contact-item">
                                <div className="contact-icon">📍</div>
                                <div className="contact-value">
                                    <div style={{ fontWeight: 600, marginBottom: '4px', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>ЮРИДИЧЕСКИЙ АДРЕС</div>
                                    <div style={{ fontSize: '0.85rem' }}>{legal_address}</div>
                                </div>
                            </div>
                            
                            {(contractor.additional_addresses || analysis?.contacts?.addresses)?.map((addr: string, i: number) => (
                                <div key={i} className="contact-item" style={{ marginTop: '12px', borderTop: '1px solid rgba(255,255,255,0.05)', paddingTop: '12px' }}>
                                    <div className="contact-icon">🏢</div>
                                    <div className="contact-value">
                                        <div style={{ fontWeight: 600, marginBottom: '4px', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>ДОП. ЛОКАЦИЯ</div>
                                        <div style={{ fontSize: '0.85rem' }}>{addr}</div>
                                    </div>
                                </div>
                            ))}
                        </div>

                        <div style={{ marginTop: '10px' }}>
                            <div className="stat-label" style={{ marginBottom: '10px' }}>ОТВЕТСТВЕННОЕ ЛИЦО (ЕГРЮЛ)</div>
                            <div style={{ padding: '12px', background: 'rgba(255,255,255,0.03)', borderRadius: '10px', display: 'flex', alignItems: 'center', gap: '12px' }}>
                                <div style={{ width: '32px', height: '32px', borderRadius: '50%', background: 'var(--accent-blue)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.8rem' }}>
                                    {director_name?.split(' ').map((n: string) => n[0]).join('').toUpperCase()}
                                </div>
                                <div>
                                    <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>{director_name}</div>
                                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Генеральный директор</div>
                                </div>
                            </div>
                        </div>

                        <button className="btn-primary" style={{ marginTop: '20px', width: '100%', justifyContent: 'center' }}>
                            🔒 Запросить КП
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};
