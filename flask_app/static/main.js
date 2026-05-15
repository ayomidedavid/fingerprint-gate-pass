document.addEventListener('DOMContentLoaded', () => {
  const captureButton = document.getElementById('capture-btn');
  const hiddenTemplate = document.getElementById('fingerprint_template');
  const captureText = document.getElementById('capture-text');
  const captureImage = document.getElementById('capture-image');
  const agentStatus = document.getElementById('agent-status');
  const enrollForm = document.getElementById('enroll-form');
  const verifyForm = document.getElementById('verify-form');
  
  // Initialize fingerprint visualizer if canvas exists
  let visualizer = null;
  const canvas = document.getElementById('fingerprint-canvas');
  if (canvas) {
    visualizer = new FingerprintVisualizer('fingerprint-canvas');
    visualizer.clear();
  }

  function setCaptureStatus(message, imageBase64) {
    if (captureText) captureText.textContent = message;
    if (captureImage) {
      if (imageBase64) {
        captureImage.src = 'data:image/png;base64,' + imageBase64;
        captureImage.style.display = 'block';
      } else {
        captureImage.style.display = 'none';
      }
    }
  }

  function setAgentStatus(message, online) {
    if (!agentStatus) return;
    agentStatus.textContent = message;
    agentStatus.style.color = online ? '#2e7d32' : '#b00020';
  }

  async function checkAgentStatus() {
    if (!agentStatus) return;
    try {
      const res = await fetch('/api/scanner/status', { method: 'GET' });
      const data = await res.json();
      if (res.ok && data.status === 'online') {
        setAgentStatus('Fingerprint scanner is online and ready.', true);
      } else {
        setAgentStatus('Fingerprint scanner is offline or not ready.', false);
      }
    } catch (e) {
      setAgentStatus('Could not reach fingerprint scanner.', false);
    }
  }

  async function captureFingerprint() {
    if (captureButton) captureButton.disabled = true;
    setCaptureStatus('Opening scanner and capturing fingerprint...', null);
    
    if (visualizer) {
      visualizer.clear();
    }
    
    try {
      // First, try to initialize if not already done
      await fetch('/api/scanner/initialize', { method: 'POST' });
      
      // Show scanning animation
      if (visualizer) {
        visualizer.animateScanning(90, null);
      }
      
      // Capture fingerprint
      const matricInput = document.querySelector('input[name="matric_number"]');
      let bodyData = { timeout_ms: 10000 };
      if (matricInput && matricInput.value) {
          bodyData.matric_number = matricInput.value;
      }
      
      const res = await fetch('/api/scanner/capture', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(bodyData) });
      const data = await res.json();

      if (data && data.success && data.fingerprint) {
        // Convert fingerprint data to base64 template
        const template = btoa(JSON.stringify(data.fingerprint));
        if (hiddenTemplate) hiddenTemplate.value = template;
        
        const quality = data.fingerprint.quality || 95;
        setCaptureStatus('Fingerprint captured successfully! Quality: ' + quality + '%', null);
        
        // Display captured fingerprint image if available
        if (data.fingerprint.image && captureImage) {
          captureImage.src = 'data:image/png;base64,' + data.fingerprint.image;
          captureImage.style.display = 'block';
        }
        
        // Show captured fingerprint visualization
        if (visualizer) {
          visualizer.showCaptured(quality);
        }
        
        alert('Fingerprint captured successfully!');
        return true;
      }

      if (data && data.error) {
        setCaptureStatus('Capture failed: ' + data.error, null);
        if (visualizer) visualizer.clear();
        alert('Failed to capture fingerprint: ' + data.error);
        return false;
      }

      setCaptureStatus('Capture failed.', null);
      if (visualizer) visualizer.clear();
      alert('Failed to capture fingerprint');
      return false;
    } catch (e) {
      setCaptureStatus('Error contacting scanner.', null);
      if (visualizer) visualizer.clear();
      alert('Error contacting scanner: ' + e.message + '. Make sure you are logged in as admin.');
      return false;
    } finally {
      if (captureButton) captureButton.disabled = false;
      if (visualizer) visualizer.stop();
    }
  }

  if (agentStatus) {
    checkAgentStatus();
  }

  function validateTemplateBeforeSubmit(event) {
    if (!hiddenTemplate || !hiddenTemplate.value.trim()) {
      event.preventDefault();
      alert('Please capture a fingerprint before submitting the form.');
      return false;
    }
    return true;
  }

  if (captureButton) {
    captureButton.addEventListener('click', captureFingerprint);
  }

  if (enrollForm) {
    enrollForm.addEventListener('submit', validateTemplateBeforeSubmit);
  }

  if (verifyForm) {
    verifyForm.addEventListener('submit', validateTemplateBeforeSubmit);
  }
});
