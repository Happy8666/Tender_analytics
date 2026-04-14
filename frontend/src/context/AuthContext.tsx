import React, { createContext, useContext, useState, useEffect } from 'react';

interface AuthContextType {
    token: string | null;
    userEmail: string | null;
    login: (token: string, email: string) => void;
    logout: () => void;
    isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const [token, setToken] = useState<string | null>(localStorage.getItem('auth_token'));
    const [userEmail, setUserEmail] = useState<string | null>(localStorage.getItem('user_email'));

    const login = (newToken: string, email: string) => {
        setToken(newToken);
        setUserEmail(email);
        localStorage.setItem('auth_token', newToken);
        localStorage.setItem('user_email', email);
    };

    const logout = () => {
        setToken(null);
        setUserEmail(null);
        localStorage.removeItem('auth_token');
        localStorage.removeItem('user_email');
        // Clear chat cache to prevent cross-user leak
        localStorage.removeItem('sourcing_active_chat_id');
        localStorage.removeItem('sourcing_chats_meta_v2');
    };

    const isAuthenticated = !!token;

    return (
        <AuthContext.Provider value={{ token, userEmail, login, logout, isAuthenticated }}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) throw new Error('useAuth must be used within AuthProvider');
    return context;
};
