import React from 'react';

function Header({ healthStatus }) {
  return (
    <header className="header">
      <div className="header-content">
        <div className="logo">
          <svg className="logo-icon" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect width="40" height="40" rx="8" fill="url(#gradient)" />
            <path d="M12 28V12h6c1.5 0 2.7.4 3.6 1.3.9.9 1.4 2 1.4 3.4 0 1-.3 1.9-.8 2.7-.5.7-1.2 1.3-2 1.6l3.8 7h-3.5l-3.3-6.2H15V28h-3zm3-9h2.8c.7 0 1.3-.2 1.7-.6.4-.4.6-1 .6-1.7s-.2-1.3-.6-1.7c-.4-.4-1-.6-1.7-.6H15v4.6z" fill="white"/>
            <circle cx="30" cy="14" r="4" fill="#10B981"/>
            <defs>
              <linearGradient id="gradient" x1="0" y1="0" x2="40" y2="40">
                <stop stopColor="#6366F1"/>
                <stop offset="1" stopColor="#8B5CF6"/>
              </linearGradient>
            </defs>
          </svg>
          <div className="logo-text">
            <h1>RenderHouse Studio</h1>
            <span className="tagline">Professional Product Rendering</span>
          </div>
        </div>

        <div className="header-status">
          {healthStatus && (
            <div className={`status-indicator ${healthStatus.blender_available ? 'online' : 'warning'}`}>
              <span className="status-dot"></span>
              <span className="status-text">
                {healthStatus.blender_available ? 'Blender Ready' : 'Blender Not Found'}
              </span>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

export default Header;
