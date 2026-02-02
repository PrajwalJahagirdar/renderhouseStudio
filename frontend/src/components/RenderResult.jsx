import React, { useState } from 'react';
import apiService from '../services/api';

function RenderResult({ result, onRenderAnother, onStartNew }) {
  const [isDownloading, setIsDownloading] = useState(false);

  const handleDownload = async () => {
    setIsDownloading(true);
    try {
      const downloadUrl = apiService.getDownloadUrl(result.job_id);
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = result.output_filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } finally {
      setIsDownloading(false);
    }
  };

  const renderUrl = result?.output_filename
    ? apiService.getRenderUrl(result.output_filename)
    : null;

  return (
    <div className="result-section">
      <div className="result-header">
        <div className="success-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
            <polyline points="22 4 12 14.01 9 11.01" />
          </svg>
        </div>
        <h2>Render Complete!</h2>
        <p>Your professional product image is ready to download.</p>
      </div>

      <div className="result-preview">
        {renderUrl && (
          <img src={renderUrl} alt="Rendered product" />
        )}
      </div>

      <div className="result-info">
        <div className="info-grid">
          <div className="info-item">
            <span className="info-label">Filename</span>
            <span className="info-value">{result?.output_filename}</span>
          </div>
          <div className="info-item">
            <span className="info-label">Completed</span>
            <span className="info-value">
              {result?.completed_at
                ? new Date(result.completed_at).toLocaleString()
                : 'Just now'}
            </span>
          </div>
        </div>
      </div>

      <div className="result-actions">
        <button
          className="btn btn-primary btn-large"
          onClick={handleDownload}
          disabled={isDownloading}
        >
          {isDownloading ? (
            <>
              <div className="spinner-small"></div>
              Downloading...
            </>
          ) : (
            <>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              Download Image
            </>
          )}
        </button>

        <div className="secondary-actions">
          <button className="btn btn-secondary" onClick={onRenderAnother}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polyline points="23 4 23 10 17 10" />
              <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
            </svg>
            Render with Different Settings
          </button>
          <button className="btn btn-secondary" onClick={onStartNew}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="12" y1="5" x2="12" y2="19" />
              <line x1="5" y1="12" x2="19" y2="12" />
            </svg>
            Upload New Image
          </button>
        </div>
      </div>
    </div>
  );
}

export default RenderResult;
