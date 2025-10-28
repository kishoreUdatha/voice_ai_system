/**
 * Export Utilities for Query Results
 * Supports CSV, JSON, and Excel formats
 */

class DataExporter {
    /**
     * Export data to CSV format
     * @param {Array} data - Array of objects to export
     * @param {string} filename - Name of the file to download
     */
    static exportToCSV(data, filename = 'query_results.csv') {
        if (!data || data.length === 0) {
            alert('No data to export');
            return;
        }

        // Get headers from first object
        const headers = Object.keys(data[0]);

        // Create CSV content
        let csv = headers.join(',') + '\n';

        // Add data rows
        data.forEach(row => {
            const values = headers.map(header => {
                let value = row[header];

                // Handle null/undefined
                if (value === null || value === undefined) {
                    return '';
                }

                // Convert to string
                value = String(value);

                // Escape quotes and wrap in quotes if contains comma, newline, or quote
                if (value.includes(',') || value.includes('\n') || value.includes('"')) {
                    value = '"' + value.replace(/"/g, '""') + '"';
                }

                return value;
            });

            csv += values.join(',') + '\n';
        });

        // Create blob and download
        this.downloadFile(csv, filename, 'text/csv');
    }

    /**
     * Export data to JSON format
     * @param {Array} data - Array of objects to export
     * @param {string} filename - Name of the file to download
     * @param {boolean} pretty - Whether to format JSON with indentation
     */
    static exportToJSON(data, filename = 'query_results.json', pretty = true) {
        if (!data || data.length === 0) {
            alert('No data to export');
            return;
        }

        // Create JSON content
        const json = pretty ? JSON.stringify(data, null, 2) : JSON.stringify(data);

        // Create blob and download
        this.downloadFile(json, filename, 'application/json');
    }

    /**
     * Export data to Excel-compatible CSV with BOM
     * @param {Array} data - Array of objects to export
     * @param {string} filename - Name of the file to download
     */
    static exportToExcel(data, filename = 'query_results.csv') {
        if (!data || data.length === 0) {
            alert('No data to export');
            return;
        }

        // Get headers
        const headers = Object.keys(data[0]);

        // Create CSV with BOM for Excel
        let csv = '\uFEFF'; // UTF-8 BOM
        csv += headers.join('\t') + '\n'; // Use tabs for Excel

        // Add data rows
        data.forEach(row => {
            const values = headers.map(header => {
                let value = row[header];

                if (value === null || value === undefined) {
                    return '';
                }

                // Convert to string
                value = String(value);

                // Escape quotes and wrap if needed
                if (value.includes('\t') || value.includes('\n') || value.includes('"')) {
                    value = '"' + value.replace(/"/g, '""') + '"';
                }

                return value;
            });

            csv += values.join('\t') + '\n';
        });

        // Create blob and download
        this.downloadFile(csv, filename, 'text/csv');
    }

    /**
     * Export data to SQL INSERT statements
     * @param {Array} data - Array of objects to export
     * @param {string} tableName - Name of the table for INSERT statements
     * @param {string} filename - Name of the file to download
     */
    static exportToSQL(data, tableName = 'table_name', filename = 'insert_statements.sql') {
        if (!data || data.length === 0) {
            alert('No data to export');
            return;
        }

        const headers = Object.keys(data[0]);
        let sql = `-- SQL INSERT statements for ${tableName}\n`;
        sql += `-- Generated on ${new Date().toISOString()}\n\n`;

        data.forEach(row => {
            const columns = headers.join(', ');
            const values = headers.map(header => {
                let value = row[header];

                if (value === null || value === undefined) {
                    return 'NULL';
                }

                // Handle different types
                if (typeof value === 'number') {
                    return value;
                }

                if (typeof value === 'boolean') {
                    return value ? 'TRUE' : 'FALSE';
                }

                // String - escape single quotes
                value = String(value).replace(/'/g, "''");
                return `'${value}'`;
            });

            sql += `INSERT INTO ${tableName} (${columns}) VALUES (${values.join(', ')});\n`;
        });

        this.downloadFile(sql, filename, 'text/plain');
    }

    /**
     * Create and download a file
     * @param {string} content - File content
     * @param {string} filename - File name
     * @param {string} mimeType - MIME type
     */
    static downloadFile(content, filename, mimeType) {
        // Create blob
        const blob = new Blob([content], { type: mimeType });

        // Create download link
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;

        // Trigger download
        document.body.appendChild(link);
        link.click();

        // Cleanup
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
    }

    /**
     * Show export options modal
     * @param {Array} data - Data to export
     * @param {string} defaultTableName - Default table name for SQL export
     */
    static showExportModal(data, defaultTableName = 'query_results') {
        if (!data || data.length === 0) {
            alert('No data to export');
            return;
        }

        // Create modal HTML
        const modalHTML = `
            <div id="exportModal" class="modal-overlay" style="display: flex;">
                <div class="modal-content" style="max-width: 500px;">
                    <div class="modal-header">
                        <h3>Export Data</h3>
                        <button class="modal-close" onclick="DataExporter.closeExportModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <p style="margin-bottom: 20px; color: var(--text-secondary);">
                            Exporting ${data.length} row${data.length !== 1 ? 's' : ''}
                        </p>

                        <div class="form-group">
                            <label>Export Format</label>
                            <select id="exportFormat" class="form-control">
                                <option value="csv">CSV (Comma-Separated Values)</option>
                                <option value="json">JSON (JavaScript Object Notation)</option>
                                <option value="excel">Excel (Tab-Separated)</option>
                                <option value="sql">SQL INSERT Statements</option>
                            </select>
                        </div>

                        <div class="form-group" id="tableNameGroup" style="display: none;">
                            <label>Table Name (for SQL)</label>
                            <input type="text" id="tableName" class="form-control"
                                   value="${defaultTableName}" placeholder="table_name">
                        </div>

                        <div class="form-group">
                            <label>File Name</label>
                            <input type="text" id="exportFilename" class="form-control"
                                   value="query_results" placeholder="filename">
                            <small style="color: var(--text-secondary);">Extension will be added automatically</small>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button class="btn btn-secondary" onclick="DataExporter.closeExportModal()">Cancel</button>
                        <button class="btn btn-primary" onclick="DataExporter.executeExport()">
                            <i class="icon-download"></i> Export
                        </button>
                    </div>
                </div>
            </div>
        `;

        // Add modal to DOM
        const modalContainer = document.getElementById('modalContainer') || document.body;
        const modalDiv = document.createElement('div');
        modalDiv.innerHTML = modalHTML;
        modalContainer.appendChild(modalDiv.firstElementChild);

        // Store data for export
        window._exportData = data;
        window._exportTableName = defaultTableName;

        // Setup event listeners
        const formatSelect = document.getElementById('exportFormat');
        formatSelect.addEventListener('change', function() {
            const tableNameGroup = document.getElementById('tableNameGroup');
            const filenameInput = document.getElementById('exportFilename');

            if (this.value === 'sql') {
                tableNameGroup.style.display = 'block';
            } else {
                tableNameGroup.style.display = 'none';
            }

            // Update default filename extension
            const baseName = filenameInput.value.replace(/\.[^/.]+$/, '');
            const extensions = { csv: 'csv', json: 'json', excel: 'csv', sql: 'sql' };
            filenameInput.value = baseName;
        });
    }

    /**
     * Execute the export based on modal selections
     */
    static executeExport() {
        const format = document.getElementById('exportFormat').value;
        const filename = document.getElementById('exportFilename').value;
        const tableName = document.getElementById('tableName')?.value || 'query_results';
        const data = window._exportData;

        if (!data) {
            alert('No data to export');
            return;
        }

        // Add appropriate extension
        const extensions = { csv: '.csv', json: '.json', excel: '.csv', sql: '.sql' };
        const fullFilename = filename + extensions[format];

        // Export based on format
        switch (format) {
            case 'csv':
                this.exportToCSV(data, fullFilename);
                break;
            case 'json':
                this.exportToJSON(data, fullFilename);
                break;
            case 'excel':
                this.exportToExcel(data, fullFilename);
                break;
            case 'sql':
                this.exportToSQL(data, tableName, fullFilename);
                break;
            default:
                alert('Unknown export format');
                return;
        }

        // Close modal
        this.closeExportModal();

        // Show success message
        this.showToast('Export successful!', 'success');
    }

    /**
     * Close the export modal
     */
    static closeExportModal() {
        const modal = document.getElementById('exportModal');
        if (modal) {
            modal.remove();
        }
        window._exportData = null;
    }

    /**
     * Show a toast notification
     * @param {string} message - Message to display
     * @param {string} type - Type of toast (success, error, info)
     */
    static showToast(message, type = 'info') {
        // Create toast element
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        toast.style.cssText = `
            position: fixed;
            bottom: 20px;
            right: 20px;
            padding: 15px 20px;
            background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#3b82f6'};
            color: white;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            z-index: 10000;
            animation: slideIn 0.3s ease-out;
        `;

        document.body.appendChild(toast);

        // Remove after 3 seconds
        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease-in';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }
}

// Add CSS animations for toast
if (!document.getElementById('exportStyles')) {
    const style = document.createElement('style');
    style.id = 'exportStyles';
    style.textContent = `
        @keyframes slideIn {
            from {
                transform: translateX(400px);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
        @keyframes slideOut {
            from {
                transform: translateX(0);
                opacity: 1;
            }
            to {
                transform: translateX(400px);
                opacity: 0;
            }
        }
    `;
    document.head.appendChild(style);
}

// Make available globally
window.DataExporter = DataExporter;
