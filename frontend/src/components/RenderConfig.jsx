import React, { useState } from 'react';
import apiService from '../services/api';

function RenderConfig({ uploadedFile, uploadedFilename, presets, onStartRender, onBack }) {
  const [config, setConfig] = useState({
    preset: 'instagram_story',
    width: 1080,
    height: 1920,
    format: 'PNG',
    remove_background: true,
    alpha_matting: true,
    engine: 'CYCLES',
    samples: 128,
    device: 'AUTO',
    light_intensity: 1.0,
  });

  const [isStarting, setIsStarting] = useState(false);

  const handlePresetChange = (presetId) => {
    const preset = presets?.presets?.find(p => p.id === presetId);
    if (preset && preset.width && preset.height) {
      setConfig(prev => ({
        ...prev,
        preset: presetId,
        width: preset.width,
        height: preset.height,
      }));
    } else {
      setConfig(prev => ({
        ...prev,
        preset: presetId,
      }));
    }
  };

  const handleChange = (field, value) => {
    setConfig(prev => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsStarting(true);
    try {
      await onStartRender(config);
    } finally {
      setIsStarting(false);
    }
  };

  const previewUrl = uploadedFilename ? apiService.getUploadUrl(uploadedFilename) : null;

  return (
    <div className="config-section">
      <div className="config-grid">
        <div className="preview-panel">
          <h3>Original Image</h3>
          <div className="image-preview">
            {previewUrl ? (
              <img src={previewUrl} alt="Uploaded product" />
            ) : uploadedFile ? (
              <img src={URL.createObjectURL(uploadedFile)} alt="Uploaded product" />
            ) : (
              <div className="no-preview">No image</div>
            )}
          </div>
          <button className="btn btn-secondary" onClick={onBack}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polyline points="15 18 9 12 15 6" />
            </svg>
            Upload Different Image
          </button>
        </div>

        <form className="config-panel" onSubmit={handleSubmit}>
          <h3>Render Settings</h3>

          <div className="config-group">
            <label>Output Preset</label>
            <div className="preset-buttons">
              {presets?.presets?.map(preset => (
                <button
                  key={preset.id}
                  type="button"
                  className={`preset-btn ${config.preset === preset.id ? 'active' : ''}`}
                  onClick={() => handlePresetChange(preset.id)}
                >
                  <span className="preset-name">{preset.name}</span>
                  {preset.width && (
                    <span className="preset-size">{preset.width}x{preset.height}</span>
                  )}
                </button>
              ))}
            </div>
          </div>

          {config.preset === 'custom' && (
            <div className="config-row">
              <div className="config-group">
                <label htmlFor="width">Width (px)</label>
                <input
                  type="number"
                  id="width"
                  value={config.width}
                  onChange={(e) => handleChange('width', parseInt(e.target.value))}
                  min="100"
                  max="4096"
                />
              </div>
              <div className="config-group">
                <label htmlFor="height">Height (px)</label>
                <input
                  type="number"
                  id="height"
                  value={config.height}
                  onChange={(e) => handleChange('height', parseInt(e.target.value))}
                  min="100"
                  max="4096"
                />
              </div>
            </div>
          )}

          <div className="config-group">
            <label htmlFor="format">Output Format</label>
            <select
              id="format"
              value={config.format}
              onChange={(e) => handleChange('format', e.target.value)}
            >
              {presets?.formats?.map(fmt => (
                <option key={fmt} value={fmt}>{fmt}</option>
              ))}
            </select>
          </div>

          <div className="config-group">
            <label htmlFor="engine">Render Engine</label>
            <select
              id="engine"
              value={config.engine}
              onChange={(e) => handleChange('engine', e.target.value)}
            >
              {presets?.engines?.map(eng => (
                <option key={eng.id} value={eng.id}>{eng.name} - {eng.description}</option>
              ))}
            </select>
          </div>

          <div className="config-row">
            <div className="config-group">
              <label htmlFor="samples">Render Samples</label>
              <input
                type="number"
                id="samples"
                value={config.samples}
                onChange={(e) => handleChange('samples', parseInt(e.target.value))}
                min="1"
                max="4096"
              />
              <span className="input-hint">Higher = better quality, slower</span>
            </div>
            <div className="config-group">
              <label htmlFor="device">Render Device</label>
              <select
                id="device"
                value={config.device}
                onChange={(e) => handleChange('device', e.target.value)}
              >
                {presets?.devices?.map(dev => (
                  <option key={dev.id} value={dev.id}>{dev.name}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="config-group">
            <label htmlFor="light_intensity">Light Intensity</label>
            <div className="slider-container">
              <input
                type="range"
                id="light_intensity"
                value={config.light_intensity}
                onChange={(e) => handleChange('light_intensity', parseFloat(e.target.value))}
                min="0.1"
                max="3.0"
                step="0.1"
              />
              <span className="slider-value">{config.light_intensity.toFixed(1)}x</span>
            </div>
          </div>

          <div className="config-checkboxes">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={config.remove_background}
                onChange={(e) => handleChange('remove_background', e.target.checked)}
              />
              <span className="checkbox-text">Remove Background</span>
            </label>
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={config.alpha_matting}
                onChange={(e) => handleChange('alpha_matting', e.target.checked)}
                disabled={!config.remove_background}
              />
              <span className="checkbox-text">Alpha Matting (smoother edges)</span>
            </label>
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-large"
            disabled={isStarting}
          >
            {isStarting ? (
              <>
                <div className="spinner-small"></div>
                Starting Render...
              </>
            ) : (
              <>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <polygon points="5 3 19 12 5 21 5 3" />
                </svg>
                Start Render
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}

export default RenderConfig;
