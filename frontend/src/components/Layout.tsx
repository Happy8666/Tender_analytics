import React from 'react';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <div className="layout">
      {/* Example navigation or header could go here */}
      <main>{children}</main>
    </div>
  );
};
