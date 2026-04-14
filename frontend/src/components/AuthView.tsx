import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';

export const AuthView: React.FC = () => {
    const [isLogin, setIsLogin] = useState(true);
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    
    const { login } = useAuth();

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setIsLoading(true);

        const endpoint = isLogin ? '/api/v1/auth/login' : '/api/v1/auth/register';
        
        try {
            let body;
            let headers: any = {};
            
            if (isLogin) {
                // OAuth2 form data for login
                const formData = new FormData();
                formData.append('username', email);
                formData.append('password', password);
                body = formData;
            } else {
                // JSON for register
                body = JSON.stringify({ email, password });
                headers['Content-Type'] = 'application/json';
            }

            const response = await fetch(`http://localhost:8000${endpoint}`, {
                method: 'POST',
                headers,
                body
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || 'Ошибка авторизации');
            }

            login(data.access_token, data.user_email);
        } catch (err: any) {
            setError(err.message);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="auth-container">
            <div className="auth-card">
                <h1>AI Поиск Поставщиков</h1>
                <h2>{isLogin ? 'Вход в аккаунт' : 'Регистрация'}</h2>
                
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>Email</label>
                        <input 
                            type="email" 
                            value={email} 
                            onChange={(e) => setEmail(e.target.value)} 
                            required 
                            placeholder="your@email.com"
                        />
                    </div>
                    <div className="form-group">
                        <label>Пароль</label>
                        <input 
                            type="password" 
                            value={password} 
                            onChange={(e) => setPassword(e.target.value)} 
                            required 
                            placeholder="••••••••"
                        />
                    </div>
                    
                    {error && <div className="auth-error">{error}</div>}
                    
                    <button type="submit" className="auth-button" disabled={isLoading}>
                        {isLoading ? 'Загрузка...' : (isLogin ? 'Войти' : 'Создать аккаунт')}
                    </button>
                </form>
                
                <div className="auth-switch">
                    {isLogin ? 'Нет аккаунта?' : 'Уже есть аккаунт?'}
                    <button onClick={() => setIsLogin(!isLogin)}>
                        {isLogin ? 'Зарегистрироваться' : 'Войти'}
                    </button>
                </div>
            </div>
        </div>
    );
};
