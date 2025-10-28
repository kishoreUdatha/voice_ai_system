/**
 * Saved Queries Manager
 * Handle saving, loading, and managing saved queries
 */

class SavedQueriesManager {
    /**
     * Show save query modal
     * @param {string} naturalQuery - Natural language query
     * @param {string} sqlQuery - Generated SQL query
     */
    static showSaveModal(naturalQuery, sqlQuery) {
        const modalHTML = `
            <div id="saveQueryModal" class="modal-overlay" style="display: flex;">
                <div class="modal-content" style="max-width: 600px;">
                    <div class="modal-header">
                        <h3>Save Query</h3>
                        <button class="modal-close" onclick="SavedQueriesManager.closeSaveModal()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <div class="form-group">
                            <label>Query Name *</label>
                            <input type="text" id="queryName" class="form-control"
                                   placeholder="e.g., Active users report" required>
                        </div>

                        <div class="form-group">
                            <label>Description</label>
                            <textarea id="queryDescription" class="form-control" rows="2"
                                      placeholder="Optional description of what this query does"></textarea>
                        </div>

                        <div class="form-group">
                            <label>Natural Language Query</label>
                            <textarea id="queryNatural" class="form-control" rows="2" readonly>${naturalQuery}</textarea>
                        </div>

                        <div class="form-group">
                            <label>SQL Query</label>
                            <textarea id="querySql" class="form-control" rows="3" readonly>${sqlQuery}</textarea>
                        </div>

                        <div class="form-row">
                            <div class="form-group" style="flex: 1;">
                                <label>Folder</label>
                                <input type="text" id="queryFolder" class="form-control"
                                       value="default" placeholder="default">
                            </div>

                            <div class="form-group" style="flex: 1;">
                                <label>Tags</label>
                                <input type="text" id="queryTags" class="form-control"
                                       placeholder="analytics, reports">
                            </div>
                        </div>

                        <div class="form-group">
                            <label class="checkbox-label">
                                <input type="checkbox" id="queryFavorite">
                                <span>Mark as favorite</span>
                            </label>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button class="btn btn-secondary" onclick="SavedQueriesManager.closeSaveModal()">Cancel</button>
                        <button class="btn btn-primary" onclick="SavedQueriesManager.executeSave()">
                            Save Query
                        </button>
                    </div>
                </div>
            </div>
        `;

        const modalContainer = document.getElementById('modalContainer') || document.body;
        const modalDiv = document.createElement('div');
        modalDiv.innerHTML = modalHTML;
        modalContainer.appendChild(modalDiv.firstElementChild);

        // Focus on name input
        setTimeout(() => document.getElementById('queryName')?.focus(), 100);
    }

    /**
     * Execute the save operation
     */
    static async executeSave() {
        const name = document.getElementById('queryName').value.trim();
        const description = document.getElementById('queryDescription').value.trim();
        const naturalQuery = document.getElementById('queryNatural').value;
        const sqlQuery = document.getElementById('querySql').value;
        const folder = document.getElementById('queryFolder').value.trim() || 'default';
        const tags = document.getElementById('queryTags').value.trim();
        const isFavorite = document.getElementById('queryFavorite').checked;

        if (!name) {
            alert('Please enter a query name');
            return;
        }

        // Get auth token
        const token = localStorage.getItem('token');
        if (!token) {
            alert('Please login to save queries');
            window.location.href = '/auth';
            return;
        }

        try {
            const response = await fetch('/api/saved', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    name,
                    description: description || null,
                    natural_query: naturalQuery,
                    sql_query: sqlQuery,
                    folder,
                    tags: tags || null,
                    is_favorite: isFavorite
                })
            });

            const data = await response.json();

            if (data.success) {
                this.closeSaveModal();
                this.showToast('Query saved successfully!', 'success');
            } else {
                alert('Failed to save query: ' + (data.error || 'Unknown error'));
            }
        } catch (error) {
            console.error('Save error:', error);
            alert('Network error. Please try again.');
        }
    }

    /**
     * Close the save modal
     */
    static closeSaveModal() {
        const modal = document.getElementById('saveQueryModal');
        if (modal) {
            modal.remove();
        }
    }

    /**
     * Load saved queries
     */
    static async loadSavedQueries() {
        const token = localStorage.getItem('token');
        if (!token) return [];

        try {
            const response = await fetch('/api/saved', {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            const data = await response.json();
            return data.success ? data.queries : [];
        } catch (error) {
            console.error('Load error:', error);
            return [];
        }
    }

    /**
     * Show saved queries browser
     */
    static async showSavedQueriesBrowser() {
        const queries = await this.loadSavedQueries();

        if (queries.length === 0) {
            alert('No saved queries yet. Save your first query to get started!');
            return;
        }

        const queriesHTML = queries.map(q => `
            <div class="saved-query-item" data-query-id="${q.id}">
                <div class="query-header">
                    <h4>${this.escapeHtml(q.name)}</h4>
                    <div class="query-actions">
                        <button onclick="SavedQueriesManager.loadQuery(${q.id})" title="Load Query">
                            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2">
                                <polyline points="9 11 12 14 22 4"></polyline>
                                <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"></path>
                            </svg>
                        </button>
                        <button onclick="SavedQueriesManager.deleteQuery(${q.id})" title="Delete">
                            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2">
                                <polyline points="3 6 5 6 21 6"></polyline>
                                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                            </svg>
                        </button>
                    </div>
                </div>
                <p class="query-description">${this.escapeHtml(q.description || 'No description')}</p>
                <div class="query-meta">
                    <span class="query-folder">${this.escapeHtml(q.folder)}</span>
                    ${q.is_favorite ? '<span class="query-favorite">★ Favorite</span>' : ''}
                </div>
                <code class="query-sql">${this.escapeHtml(q.sql_query)}</code>
            </div>
        `).join('');

        const modalHTML = `
            <div id="savedQueriesModal" class="modal-overlay" style="display: flex;">
                <div class="modal-content" style="max-width: 800px; max-height: 80vh;">
                    <div class="modal-header">
                        <h3>Saved Queries (${queries.length})</h3>
                        <button class="modal-close" onclick="SavedQueriesManager.closeBrowser()">&times;</button>
                    </div>
                    <div class="modal-body" style="max-height: 60vh; overflow-y: auto;">
                        <div class="saved-queries-list">
                            ${queriesHTML}
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button class="btn btn-secondary" onclick="SavedQueriesManager.closeBrowser()">Close</button>
                    </div>
                </div>
            </div>
        `;

        const modalContainer = document.getElementById('modalContainer') || document.body;
        const modalDiv = document.createElement('div');
        modalDiv.innerHTML = modalHTML;
        modalContainer.appendChild(modalDiv.firstElementChild);
    }

    /**
     * Load a saved query
     */
    static async loadQuery(queryId) {
        const queries = await this.loadSavedQueries();
        const query = queries.find(q => q.id === queryId);

        if (!query) {
            alert('Query not found');
            return;
        }

        // Fill query input
        const queryInput = document.getElementById('queryInput');
        if (queryInput) {
            queryInput.value = query.natural_query;
        }

        this.closeBrowser();
        this.showToast('Query loaded! Click Execute to run it.', 'info');
    }

    /**
     * Delete a saved query
     */
    static async deleteQuery(queryId) {
        if (!confirm('Are you sure you want to delete this query?')) {
            return;
        }

        const token = localStorage.getItem('token');
        try {
            const response = await fetch(`/api/saved/${queryId}`, {
                method: 'DELETE',
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });

            const data = await response.json();
            if (data.success) {
                this.showToast('Query deleted', 'success');
                this.closeBrowser();
                // Reopen browser to refresh list
                setTimeout(() => this.showSavedQueriesBrowser(), 100);
            } else {
                alert('Failed to delete query');
            }
        } catch (error) {
            alert('Network error');
        }
    }

    /**
     * Close browser modal
     */
    static closeBrowser() {
        const modal = document.getElementById('savedQueriesModal');
        if (modal) {
            modal.remove();
        }
    }

    /**
     * Escape HTML to prevent XSS
     */
    static escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /**
     * Show toast notification
     */
    static showToast(message, type = 'info') {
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
        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease-in';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }
}

// Make available globally
window.SavedQueriesManager = SavedQueriesManager;
