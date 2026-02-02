import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import ImageUpload from './components/ImageUpload';
import RenderConfig from './components/RenderConfig';
import RenderProgress from './components/RenderProgress';
import RenderResult from './components/RenderResult';
import JobHistory from './components/JobHistory';
import apiService from './services/api';

function App() {
  const [currentStep, setCurrentStep] = useState('upload'); // upload, configure, rendering, result
  const [uploadedFile, setUploadedFile] = useState(null);
  const [uploadedFilename, setUploadedFilename] = useState(null);
  const [presets, setPresets] = useState(null);
  const [currentJob, setCurrentJob] = useState(null);
  const [renderResult, setRenderResult] = useState(null);
  const [error, setError] = useState(null);
  const [healthStatus, setHealthStatus] = useState(null);

  // Check API health on mount
  useEffect(() => {
    const checkHealth = async () => {
      try {
        const health = await apiService.healthCheck();
        setHealthStatus(health);
      } catch (err) {
        setError('Cannot connect to API server. Make sure the backend is running.');
      }
    };
    checkHealth();
  }, []);

  // Load presets on mount
  useEffect(() => {
    const loadPresets = async () => {
      try {
        const data = await apiService.getPresets();
        setPresets(data);
      } catch (err) {
        console.error('Failed to load presets:', err);
      }
    };
    loadPresets();
  }, []);

  // Poll for render status when rendering
  useEffect(() => {
    if (currentStep !== 'rendering' || !currentJob) return;

    const pollStatus = async () => {
      try {
        const status = await apiService.getRenderStatus(currentJob.job_id);
        setCurrentJob(status);

        if (status.status === 'completed') {
          setRenderResult(status);
          setCurrentStep('result');
        } else if (status.status === 'failed') {
          setError(status.error || 'Render failed');
          setCurrentStep('configure');
        }
      } catch (err) {
        console.error('Failed to get status:', err);
      }
    };

    const interval = setInterval(pollStatus, 1000);
    return () => clearInterval(interval);
  }, [currentStep, currentJob]);

  const handleFileUpload = async (file) => {
    setError(null);
    try {
      const result = await apiService.uploadImage(file);
      setUploadedFile(file);
      setUploadedFilename(result.filename);
      setCurrentStep('configure');
    } catch (err) {
      setError('Failed to upload image: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleStartRender = async (config) => {
    setError(null);
    try {
      const job = await apiService.startRender({
        filename: uploadedFilename,
        ...config,
      });
      setCurrentJob(job);
      setCurrentStep('rendering');
    } catch (err) {
      setError('Failed to start render: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleReset = () => {
    setCurrentStep('upload');
    setUploadedFile(null);
    setUploadedFilename(null);
    setCurrentJob(null);
    setRenderResult(null);
    setError(null);
  };

  const handleRenderAnother = () => {
    setCurrentStep('configure');
    setCurrentJob(null);
    setRenderResult(null);
  };

  return (
    <div className="app">
      <Header healthStatus={healthStatus} />

      <main className="main-content">
        {error && (
          <div className="error-banner">
            <span className="error-icon">!</span>
            <span>{error}</span>
            <button onClick={() => setError(null)} className="error-close">&times;</button>
          </div>
        )}

        <div className="workflow-steps">
          <div className={`step ${currentStep === 'upload' ? 'active' : ''} ${['configure', 'rendering', 'result'].includes(currentStep) ? 'completed' : ''}`}>
            <span className="step-number">1</span>
            <span className="step-label">Upload</span>
          </div>
          <div className="step-connector"></div>
          <div className={`step ${currentStep === 'configure' ? 'active' : ''} ${['rendering', 'result'].includes(currentStep) ? 'completed' : ''}`}>
            <span className="step-number">2</span>
            <span className="step-label">Configure</span>
          </div>
          <div className="step-connector"></div>
          <div className={`step ${currentStep === 'rendering' ? 'active' : ''} ${currentStep === 'result' ? 'completed' : ''}`}>
            <span className="step-number">3</span>
            <span className="step-label">Render</span>
          </div>
          <div className="step-connector"></div>
          <div className={`step ${currentStep === 'result' ? 'active' : ''}`}>
            <span className="step-number">4</span>
            <span className="step-label">Download</span>
          </div>
        </div>

        <div className="content-area">
          {currentStep === 'upload' && (
            <ImageUpload onUpload={handleFileUpload} />
          )}

          {currentStep === 'configure' && (
            <RenderConfig
              uploadedFile={uploadedFile}
              uploadedFilename={uploadedFilename}
              presets={presets}
              onStartRender={handleStartRender}
              onBack={handleReset}
            />
          )}

          {currentStep === 'rendering' && (
            <RenderProgress job={currentJob} />
          )}

          {currentStep === 'result' && (
            <RenderResult
              result={renderResult}
              onRenderAnother={handleRenderAnother}
              onStartNew={handleReset}
            />
          )}
        </div>

        <JobHistory />
      </main>

      <footer className="footer">
        <p>RenderHouse Studio v0.1.0 - Professional Product Rendering</p>
      </footer>
    </div>
  );
}

export default App;
