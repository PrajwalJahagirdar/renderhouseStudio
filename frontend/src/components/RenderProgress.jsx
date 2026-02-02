import React from 'react';

function RenderProgress({ job }) {
  const getStatusMessage = () => {
    switch (job?.progress) {
      case 0:
      case 10:
        return 'Initializing render pipeline...';
      case 20:
        return 'Configuring render settings...';
      case 30:
        return 'Removing background from image...';
      case 40:
      case 50:
        return 'Setting up Blender scene...';
      case 60:
      case 70:
        return 'Configuring professional lighting...';
      case 80:
      case 90:
        return 'Rendering with Blender...';
      case 100:
        return 'Finalizing output...';
      default:
        return 'Processing...';
    }
  };

  return (
    <div className="progress-section">
      <div className="progress-content">
        <div className="progress-animation">
          <div className="render-cube">
            <div className="cube-face front"></div>
            <div className="cube-face back"></div>
            <div className="cube-face right"></div>
            <div className="cube-face left"></div>
            <div className="cube-face top"></div>
            <div className="cube-face bottom"></div>
          </div>
        </div>

        <h2>Rendering Your Product</h2>
        <p className="progress-message">{getStatusMessage()}</p>

        <div className="progress-bar-container">
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{ width: `${job?.progress || 0}%` }}
            ></div>
          </div>
          <span className="progress-percent">{job?.progress || 0}%</span>
        </div>

        <div className="progress-details">
          <div className="detail-item">
            <span className="detail-label">Job ID:</span>
            <span className="detail-value">{job?.job_id?.slice(0, 8)}...</span>
          </div>
          <div className="detail-item">
            <span className="detail-label">Status:</span>
            <span className={`detail-value status-${job?.status}`}>
              {job?.status === 'processing' ? 'Processing' : 'Pending'}
            </span>
          </div>
        </div>

        <p className="progress-hint">
          This may take a few moments depending on your render settings.
          <br />
          Higher sample counts produce better quality but take longer.
        </p>
      </div>
    </div>
  );
}

export default RenderProgress;
