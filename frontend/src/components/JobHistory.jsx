import React, { useState, useEffect } from 'react';
import apiService from '../services/api';

function JobHistory() {
  const [jobs, setJobs] = useState([]);
  const [isExpanded, setIsExpanded] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const loadJobs = async () => {
    setIsLoading(true);
    try {
      const data = await apiService.listJobs();
      setJobs(data.jobs || []);
    } catch (err) {
      console.error('Failed to load jobs:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (isExpanded) {
      loadJobs();
    }
  }, [isExpanded]);

  const handleDelete = async (jobId) => {
    try {
      await apiService.deleteJob(jobId);
      setJobs(jobs.filter(j => j.job_id !== jobId));
    } catch (err) {
      console.error('Failed to delete job:', err);
    }
  };

  const handleDownload = (job) => {
    if (job.status === 'completed' && job.output_filename) {
      const downloadUrl = apiService.getDownloadUrl(job.job_id);
      const link = document.createElement('a');
      link.href = downloadUrl;
      link.download = job.output_filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }
  };

  const getStatusBadge = (status) => {
    const badges = {
      pending: { class: 'badge-pending', text: 'Pending' },
      processing: { class: 'badge-processing', text: 'Processing' },
      completed: { class: 'badge-success', text: 'Completed' },
      failed: { class: 'badge-error', text: 'Failed' },
    };
    return badges[status] || badges.pending;
  };

  if (jobs.length === 0 && !isExpanded) {
    return null;
  }

  return (
    <div className="job-history">
      <button
        className="history-toggle"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          className={isExpanded ? 'rotated' : ''}
        >
          <polyline points="6 9 12 15 18 9" />
        </svg>
        <span>Render History</span>
        {jobs.length > 0 && <span className="job-count">{jobs.length}</span>}
      </button>

      {isExpanded && (
        <div className="history-content">
          {isLoading ? (
            <div className="history-loading">
              <div className="spinner"></div>
              <span>Loading history...</span>
            </div>
          ) : jobs.length === 0 ? (
            <div className="history-empty">
              <p>No render jobs yet</p>
            </div>
          ) : (
            <div className="job-list">
              {jobs.map(job => {
                const badge = getStatusBadge(job.status);
                return (
                  <div key={job.job_id} className="job-item">
                    <div className="job-main">
                      <span className="job-filename">{job.input_filename}</span>
                      <span className={`job-badge ${badge.class}`}>{badge.text}</span>
                    </div>
                    <div className="job-meta">
                      <span className="job-date">
                        {new Date(job.created_at).toLocaleString()}
                      </span>
                    </div>
                    <div className="job-actions">
                      {job.status === 'completed' && (
                        <button
                          className="job-action-btn"
                          onClick={() => handleDownload(job)}
                          title="Download"
                        >
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                            <polyline points="7 10 12 15 17 10" />
                            <line x1="12" y1="15" x2="12" y2="3" />
                          </svg>
                        </button>
                      )}
                      <button
                        className="job-action-btn delete"
                        onClick={() => handleDelete(job.job_id)}
                        title="Delete"
                      >
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <polyline points="3 6 5 6 21 6" />
                          <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                        </svg>
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default JobHistory;
