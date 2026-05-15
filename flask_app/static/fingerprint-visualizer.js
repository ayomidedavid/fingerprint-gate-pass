/**
 * Fingerprint Visualization and Capture Handler
 */

class FingerprintVisualizer {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        if (!this.canvas) {
            console.warn(`Canvas with ID '${canvasId}' not found`);
            return;
        }
        this.ctx = this.canvas.getContext('2d');
        this.animationId = null;
        this.capturing = false;
    }

    /**
     * Draw a simulated fingerprint pattern on canvas
     */
    drawFingerprint(quality = 95) {
        if (!this.canvas) return;
        
        const width = this.canvas.width;
        const height = this.canvas.height;
        
        this.ctx.fillStyle = '#f0f0f0';
        this.ctx.fillRect(0, 0, width, height);
        
        // Draw border
        this.ctx.strokeStyle = '#333';
        this.ctx.lineWidth = 2;
        this.ctx.strokeRect(5, 5, width - 10, height - 10);
        
        // Draw fingerprint pattern (concentric loops)
        this.ctx.strokeStyle = '#000';
        this.ctx.lineWidth = 1.5;
        
        const centerX = width / 2;
        const centerY = height / 2;
        const maxRadius = Math.min(width, height) / 2 - 20;
        
        // Draw concentric ellipses (fingerprint pattern)
        for (let i = 0; i < 15; i++) {
            const radius = (maxRadius / 15) * i;
            
            // Add some noise/variation based on quality
            const variance = (100 - quality) / 100 * 2;
            const radiusVar = radius * variance * Math.random();
            
            this.ctx.beginPath();
            this.ctx.ellipse(centerX, centerY, radius + radiusVar, radius * 0.7 + radiusVar, 0.3, 0, Math.PI * 2);
            this.ctx.stroke();
        }
        
        // Add some ridge detail
        this.ctx.strokeStyle = 'rgba(0, 0, 0, 0.3)';
        this.ctx.lineWidth = 0.5;
        for (let i = 0; i < 100; i++) {
            const angle = Math.random() * Math.PI * 2;
            const dist = Math.random() * maxRadius;
            const x1 = centerX + Math.cos(angle) * dist;
            const y1 = centerY + Math.sin(angle) * dist * 0.7;
            const x2 = x1 + Math.cos(angle + Math.PI / 2) * 5;
            const y2 = y1 + Math.sin(angle + Math.PI / 2) * 5 * 0.7;
            
            this.ctx.beginPath();
            this.ctx.moveTo(x1, y1);
            this.ctx.lineTo(x2, y2);
            this.ctx.stroke();
        }
        
        // Display quality indicator
        this.ctx.fillStyle = '#333';
        this.ctx.font = 'bold 14px Arial';
        this.ctx.fillText(`Quality: ${quality}%`, 15, height - 15);
    }

    /**
     * Animate scanning effect
     */
    animateScanning(quality, callback) {
        if (!this.canvas) return;
        
        this.capturing = true;
        let scanLine = 0;
        const width = this.canvas.width;
        const height = this.canvas.height;
        
        const animate = () => {
            // Draw base fingerprint
            this.drawFingerprint(quality);
            
            // Draw scanning line
            this.ctx.strokeStyle = '#00ff00';
            this.ctx.lineWidth = 2;
            this.ctx.globalAlpha = 0.7;
            this.ctx.beginPath();
            this.ctx.moveTo(10, scanLine);
            this.ctx.lineTo(width - 10, scanLine);
            this.ctx.stroke();
            this.ctx.globalAlpha = 1.0;
            
            // Draw scan progress indicator
            this.ctx.fillStyle = '#00ff00';
            this.ctx.font = '12px Arial';
            this.ctx.fillText(`Scanning... ${Math.round((scanLine / (height - 20)) * 100)}%`, 15, height - 35);
            
            scanLine += 2;
            
            if (scanLine < height - 20) {
                this.animationId = requestAnimationFrame(animate);
            } else {
                this.capturing = false;
                if (callback) callback();
            }
        };
        
        animate();
    }

    /**
     * Show captured fingerprint with quality indicator
     */
    showCaptured(quality) {
        if (!this.canvas) return;
        
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.drawFingerprint(quality);
        
        // Add "CAPTURED" label
        const width = this.canvas.width;
        const height = this.canvas.height;
        this.ctx.fillStyle = 'rgba(0, 255, 0, 0.1)';
        this.ctx.fillRect(0, 0, width, height);
        
        this.ctx.fillStyle = '#00aa00';
        this.ctx.font = 'bold 16px Arial';
        this.ctx.textAlign = 'center';
        this.ctx.fillText('✓ CAPTURED', width / 2, 30);
        this.ctx.textAlign = 'left';
    }

    /**
     * Clear canvas
     */
    clear() {
        if (!this.canvas) return;
        this.ctx.fillStyle = '#f0f0f0';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
        this.ctx.strokeStyle = '#ccc';
        this.ctx.lineWidth = 1;
        this.ctx.strokeRect(5, 5, this.canvas.width - 10, this.canvas.height - 10);
        
        this.ctx.fillStyle = '#999';
        this.ctx.font = '14px Arial';
        this.ctx.textAlign = 'center';
        this.ctx.fillText('Place your finger on the scanner', this.canvas.width / 2, this.canvas.height / 2);
        this.ctx.textAlign = 'left';
    }

    /**
     * Stop animation
     */
    stop() {
        if (this.animationId) {
            cancelAnimationFrame(this.animationId);
        }
        this.capturing = false;
    }
}

// Export for use in HTML
window.FingerprintVisualizer = FingerprintVisualizer;
