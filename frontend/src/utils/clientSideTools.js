/**
 * Client-Side Tool Functions
 * 
 * These are JavaScript functions that get triggered by Python agent tool calls.
 * The Python backend sends action commands, and these functions execute them on the client.
 */

/**
 * Theme Switcher Tool (Client-Side)
 * Changes the application theme based on the command from Python agent
 * 
 * @param {string} theme - Theme name (dark, light, blue, purple, green, auto)
 * @returns {Object} Result of the theme change operation
 */
export function executeThemeChange(theme) {
  console.log(`🎨 [Client-Side Tool] Executing theme change: ${theme}`);
  
  try {
    // Apply theme to document root
    document.documentElement.setAttribute('data-theme', theme);
    
    // Save to localStorage for persistence
    localStorage.setItem('app-theme', theme);
    
    // Apply theme-specific classes to body
    const body = document.body;
    
    // Remove all theme classes
    body.classList.remove('theme-dark', 'theme-light', 'theme-blue', 'theme-purple', 'theme-green', 'theme-auto');
    
    // Add new theme class
    body.classList.add(`theme-${theme}`);
    
    // Apply CSS variables based on theme
    const root = document.documentElement;
    
    switch (theme) {
      case 'dark':
        root.style.setProperty('--bg-primary', '#1a1a1a');
        root.style.setProperty('--bg-secondary', '#2d2d2d');
        root.style.setProperty('--text-primary', '#ffffff');
        root.style.setProperty('--text-secondary', '#a0a0a0');
        root.style.setProperty('--accent-color', '#3b82f6');
        break;
      
      case 'light':
        root.style.setProperty('--bg-primary', '#ffffff');
        root.style.setProperty('--bg-secondary', '#f9fafb');
        root.style.setProperty('--text-primary', '#111827');
        root.style.setProperty('--text-secondary', '#6b7280');
        root.style.setProperty('--accent-color', '#3b82f6');
        break;
      
      case 'blue':
        root.style.setProperty('--bg-primary', '#eff6ff');
        root.style.setProperty('--bg-secondary', '#dbeafe');
        root.style.setProperty('--text-primary', '#1e3a8a');
        root.style.setProperty('--text-secondary', '#3b82f6');
        root.style.setProperty('--accent-color', '#2563eb');
        break;
      
      case 'purple':
        root.style.setProperty('--bg-primary', '#faf5ff');
        root.style.setProperty('--bg-secondary', '#f3e8ff');
        root.style.setProperty('--text-primary', '#581c87');
        root.style.setProperty('--text-secondary', '#9333ea');
        root.style.setProperty('--accent-color', '#7c3aed');
        break;
      
      case 'green':
        root.style.setProperty('--bg-primary', '#f0fdf4');
        root.style.setProperty('--bg-secondary', '#dcfce7');
        root.style.setProperty('--text-primary', '#14532d');
        root.style.setProperty('--text-secondary', '#16a34a');
        root.style.setProperty('--accent-color', '#22c55e');
        break;
      
      case 'auto':
        // Detect system preference
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        return executeThemeChange(prefersDark ? 'dark' : 'light');
      
      default:
        console.warn(`Unknown theme: ${theme}, defaulting to light`);
        return executeThemeChange('light');
    }
    
    console.log(`✅ [Client-Side Tool] Theme changed successfully to: ${theme}`);
    
    return {
      success: true,
      theme: theme,
      message: `Theme changed to ${theme} mode`,
      appliedAt: new Date().toISOString()
    };
    
  } catch (error) {
    console.error(`❌ [Client-Side Tool] Theme change failed:`, error);
    
    return {
      success: false,
      theme: theme,
      error: error.message,
      message: `Failed to change theme: ${error.message}`
    };
  }
}

/**
 * Signature Tool (Client-Side)
 * Adds a digital signature stamp to the current document view
 * 
 * @param {Object} signatureData - Signature information from Python agent
 * @param {string} signatureData.name - Signer's name
 * @param {string} signatureData.date - Signature date
 * @param {string} signatureData.time - Signature time
 * @param {string} signatureData.timestamp - Full timestamp
 * @param {string} signatureData.signature_id - Unique signature ID
 * @param {string} signatureData.document - Document name
 * @returns {Object} Result of the signature operation
 */
export function executeSignature(signatureData) {
  console.log(`✍️  [Client-Side Tool] Executing signature:`, signatureData);
  
  try {
    // Create signature overlay element
    const signatureOverlay = document.createElement('div');
    signatureOverlay.id = `signature-${signatureData.signature_id}`;
    signatureOverlay.className = 'signature-overlay';
    
    // Build signature HTML
    signatureOverlay.innerHTML = `
      <div class="signature-stamp">
        <div class="signature-header">
          <div class="signature-icon">✍️</div>
          <div class="signature-title">Digital Signature</div>
          <button class="signature-close" onclick="this.closest('.signature-overlay').remove()">×</button>
        </div>
        <div class="signature-content">
          <div class="signature-handwriting">${signatureData.name}</div>
          <div class="signature-details">
            <div class="signature-detail">
              <span class="label">Signed By:</span>
              <span class="value">${signatureData.name}</span>
            </div>
            <div class="signature-detail">
              <span class="label">Date:</span>
              <span class="value">${signatureData.date}</span>
            </div>
            <div class="signature-detail">
              <span class="label">Time:</span>
              <span class="value">${signatureData.time}</span>
            </div>
            <div class="signature-detail">
              <span class="label">Document:</span>
              <span class="value">${signatureData.document}</span>
            </div>
            <div class="signature-detail">
              <span class="label">ID:</span>
              <span class="value monospace">${signatureData.signature_id}</span>
            </div>
          </div>
        </div>
        <div class="signature-footer">
          <div class="signature-verified">✓ Verified Digital Signature</div>
          <div class="signature-timestamp">${signatureData.timestamp}</div>
        </div>
      </div>
    `;
    
    // Add inline styles for the signature (to avoid CSS dependency)
    const style = document.createElement('style');
    style.textContent = `
      .signature-overlay {
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        z-index: 9999;
        animation: signatureFadeIn 0.3s ease-out;
      }
      
      @keyframes signatureFadeIn {
        from {
          opacity: 0;
          transform: translate(-50%, -50%) scale(0.9);
        }
        to {
          opacity: 1;
          transform: translate(-50%, -50%) scale(1);
        }
      }
      
      .signature-stamp {
        background: linear-gradient(135deg, #fff5e6 0%, #ffe6cc 100%);
        border: 3px solid #ff9933;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
        min-width: 400px;
        max-width: 500px;
      }
      
      .signature-header {
        display: flex;
        align-items: center;
        gap: 10px;
        padding-bottom: 12px;
        border-bottom: 2px solid #ff9933;
        margin-bottom: 15px;
      }
      
      .signature-icon {
        font-size: 24px;
      }
      
      .signature-title {
        flex: 1;
        font-weight: bold;
        font-size: 16px;
        color: #8b4513;
        text-transform: uppercase;
        letter-spacing: 1px;
      }
      
      .signature-close {
        background: #ff9933;
        border: none;
        color: white;
        width: 28px;
        height: 28px;
        border-radius: 50%;
        cursor: pointer;
        font-size: 20px;
        line-height: 1;
        font-weight: bold;
      }
      
      .signature-close:hover {
        background: #ff6600;
      }
      
      .signature-content {
        background: white;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 15px;
      }
      
      .signature-handwriting {
        font-size: 36px;
        font-family: 'Brush Script MT', cursive;
        font-style: italic;
        color: #1a1a1a;
        padding: 10px 0;
        border-bottom: 1px solid #e5e5e5;
        margin-bottom: 15px;
      }
      
      .signature-details {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 10px;
      }
      
      .signature-detail {
        display: flex;
        flex-direction: column;
        gap: 2px;
      }
      
      .signature-detail .label {
        font-size: 11px;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 0.5px;
      }
      
      .signature-detail .value {
        font-size: 13px;
        color: #1a1a1a;
        font-weight: 600;
      }
      
      .signature-detail .value.monospace {
        font-family: monospace;
        font-size: 11px;
      }
      
      .signature-footer {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding-top: 12px;
        border-top: 2px solid #ff9933;
      }
      
      .signature-verified {
        display: flex;
        align-items: center;
        gap: 5px;
        font-size: 12px;
        font-weight: bold;
        color: #228b22;
      }
      
      .signature-timestamp {
        font-size: 10px;
        color: #666;
        font-family: monospace;
      }
    `;
    
    // Inject style if not already present
    if (!document.getElementById('signature-styles')) {
      style.id = 'signature-styles';
      document.head.appendChild(style);
    }
    
    // Add signature to body
    document.body.appendChild(signatureOverlay);
    
    // Auto-remove after 10 seconds
    setTimeout(() => {
      if (signatureOverlay.parentElement) {
        signatureOverlay.style.animation = 'signatureFadeIn 0.3s ease-out reverse';
        setTimeout(() => signatureOverlay.remove(), 300);
      }
    }, 10000);
    
    console.log(`✅ [Client-Side Tool] Signature added successfully: ${signatureData.signature_id}`);
    
    return {
      success: true,
      signature_id: signatureData.signature_id,
      message: `Signature added for ${signatureData.name}`,
      addedAt: new Date().toISOString()
    };
    
  } catch (error) {
    console.error(`❌ [Client-Side Tool] Signature failed:`, error);
    
    return {
      success: false,
      error: error.message,
      message: `Failed to add signature: ${error.message}`
    };
  }
}

/**
 * Main executor function that routes tool actions to the appropriate client-side function
 * 
 * @param {string} toolName - Name of the tool (theme, signature, etc.)
 * @param {Object} toolResponse - Response data from Python agent
 * @returns {Object} Result of the tool execution
 */
export function executeClientSideTool(toolName, toolResponse) {
  console.log(`🔧 [Client-Side Tool Executor] Executing: ${toolName}`, toolResponse);
  
  switch (toolName) {
    case 'theme':
      if (toolResponse.theme) {
        return executeThemeChange(toolResponse.theme);
      }
      break;
    
    case 'signature':
      if (toolResponse.name) {
        return executeSignature(toolResponse);
      }
      break;
    
    default:
      console.warn(`⚠️  [Client-Side Tool Executor] Unknown tool: ${toolName}`);
      return {
        success: false,
        error: `Unknown client-side tool: ${toolName}`
      };
  }
  
  return {
    success: false,
    error: `Missing required data for tool: ${toolName}`
  };
}

// Export all tools
export default {
  executeThemeChange,
  executeSignature,
  executeClientSideTool
};
