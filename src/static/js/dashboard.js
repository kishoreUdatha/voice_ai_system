// Dashboard Application

const API_BASE = window.location.origin;
let currentUser = null;
let currentConnection = null;
let currentQuery = null;
let editingConnectionId = null; // Track which connection is being edited
let queryMode = 'natural'; // 'natural' or 'sql'
let isRecording = false;
let recognition = null;

// ============================================================================
// INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    // Check authentication
    checkAuth();

    // Initialize UI
    initializeUI();

    // Load initial data
    loadConnections();
});

// ============================================================================
// AUTHENTICATION
// ============================================================================

function checkAuth() {
    const token = localStorage.getItem('token');
    const userStr = localStorage.getItem('user');

    if (!token || !userStr) {
        window.location.href = '/auth';
        return;
    }

    currentUser = JSON.parse(userStr);
    updateUserUI();

    // Verify token is still valid
    fetch(`${API_BASE}/api/auth/me`, {
        headers: {
            'Authorization': `Bearer ${token}`
        }
    })
    .then(response => response.json())
    .then(data => {
        if (!data.success) {
            // Token invalid, redirect to login
            logout();
        }
    })
    .catch(() => {
        logout();
    });
}

function updateUserUI() {
    if (!currentUser) return;

    const initials = getInitials(currentUser.full_name || currentUser.username);
    document.getElementById('userInitials').textContent = initials;
    document.getElementById('userName').textContent = currentUser.full_name || currentUser.username;
    document.getElementById('userEmail').textContent = currentUser.email;
}

function getInitials(name) {
    const parts = name.split(' ');
    if (parts.length >= 2) {
        return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return name.substring(0, 2).toUpperCase();
}

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    window.location.href = '/auth';
}

function getAuthHeaders() {
    const token = localStorage.getItem('token');
    return {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
    };
}

// ============================================================================
// UI INITIALIZATION
// ============================================================================

function initializeUI() {
    // Sidebar navigation
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const section = item.dataset.section;
            switchSection(section);

            // Update active state
            document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');
        });
    });

    // Menu toggle
    document.getElementById('menuToggle')?.addEventListener('click', toggleSidebar);

    // Logout
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            logout();
        });
    }

    // Connection management
    document.getElementById('addConnectionBtn')?.addEventListener('click', openConnectionModal);
    document.getElementById('connectionSelect')?.addEventListener('change', handleConnectionChange);

    // Query mode toggle
    document.getElementById('naturalModeBtn')?.addEventListener('click', () => switchQueryMode('natural'));
    document.getElementById('sqlModeBtn')?.addEventListener('click', () => switchQueryMode('sql'));
    document.getElementById('visualModeBtn')?.addEventListener('click', () => switchQueryMode('visual'));

    // Query execution
    const executeBtn = document.getElementById('executeBtn');
    if (executeBtn) {
        executeBtn.addEventListener('click', executeQuery);
    }

    const clearBtn = document.getElementById('clearBtn');
    if (clearBtn) {
        clearBtn.addEventListener('click', clearQuery);
    }

    const voiceBtn = document.getElementById('voiceBtn');
    if (voiceBtn) {
        voiceBtn.addEventListener('click', toggleVoiceInput);
    }

    document.getElementById('generateSqlBtn')?.addEventListener('click', generateSqlFromNatural);

    // Query input - Enter to execute
    const queryInput = document.getElementById('queryInput');
    if (queryInput) {
        queryInput.addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'Enter') {
                executeQuery();
            }
        });

        // Clear generated SQL when user modifies the query
        queryInput.addEventListener('input', () => {
            if (window.generatedSQL) {
                window.generatedSQL = null;
                // Hide SQL preview when query changes
                const sqlPreview = document.getElementById('sqlPreview');
                if (sqlPreview) {
                    sqlPreview.style.display = 'none';
                }
            }
        });
    }

    // Quick query buttons
    document.querySelectorAll('.quick-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const query = btn.dataset.query;
            document.getElementById('queryInput').value = query;
            executeQuery();
        });
    });

    // History search
    const historySearch = document.getElementById('historySearch');
    if (historySearch) {
        historySearch.addEventListener('input', debounce(searchHistory, 300));
    }

    const refreshHistoryBtn = document.getElementById('refreshHistoryBtn');
    if (refreshHistoryBtn) {
        refreshHistoryBtn.addEventListener('click', loadHistory);
    }

    // Saved queries
    const refreshSavedBtn = document.getElementById('refreshSavedBtn');
    if (refreshSavedBtn) {
        refreshSavedBtn.addEventListener('click', loadSavedQueries);
    }

    document.querySelectorAll('.saved-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.saved-tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            filterSavedQueries(tab.dataset.filter);
        });
    });

    // Library tabs (unified History + Saved Queries)
    document.querySelectorAll('.library-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            // Switch active tab
            document.querySelectorAll('.library-tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');

            // Switch content
            const tabName = tab.dataset.tab;
            document.querySelectorAll('.library-tab-content').forEach(content => {
                content.classList.remove('active');
            });
            const targetContent = document.querySelector(`.library-tab-content[data-content="${tabName}"]`);
            if (targetContent) {
                targetContent.classList.add('active');
            }

            // Load appropriate data
            if (tabName === 'history') {
                loadHistory();
            } else if (tabName === 'saved') {
                loadSavedQueries();
            } else if (tabName === 'favorites') {
                loadSavedQueries();
                setTimeout(() => filterSavedQueries('favorites'), 100);
            }
        });
    });

    // Library search
    const librarySearch = document.getElementById('librarySearch');
    if (librarySearch) {
        librarySearch.addEventListener('input', debounce(() => {
            const activeTab = document.querySelector('.library-tab.active')?.dataset.tab;
            if (activeTab === 'history') {
                searchHistory();
            } else {
                // For saved/favorites, search through saved queries
                const searchTerm = librarySearch.value.toLowerCase();
                const filtered = allSavedQueries.filter(q =>
                    q.natural_query.toLowerCase().includes(searchTerm) ||
                    q.name.toLowerCase().includes(searchTerm)
                );
                displaySavedQueries(filtered);
            }
        }, 300));
    }

    const refreshLibraryBtn = document.getElementById('refreshLibraryBtn');
    if (refreshLibraryBtn) {
        refreshLibraryBtn.addEventListener('click', () => {
            const activeTab = document.querySelector('.library-tab.active')?.dataset.tab;
            if (activeTab === 'history') {
                loadHistory();
            } else {
                loadSavedQueries();
            }
        });
    }

    // Results actions
    document.getElementById('saveQueryBtn')?.addEventListener('click', showSaveQueryModal);
    document.getElementById('copySqlBtn')?.addEventListener('click', copySql);
    document.getElementById('closeVizBtn')?.addEventListener('click', closeVisualization);

    // Visualization modal backdrop click handler
    document.getElementById('vizModalBackdrop')?.addEventListener('click', closeVisualization);

    // ESC key handler to close visualization modal
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            const vizModal = document.getElementById('vizModal');
            if (vizModal && vizModal.style.display === 'flex') {
                closeVisualization();
            }
        }
    });

    // Dropdown functionality
    initializeDropdowns();

    // Sidebar collapse functionality
    const sidebarCollapseBtn = document.getElementById('sidebarCollapseBtn');
    if (sidebarCollapseBtn) {
        sidebarCollapseBtn.addEventListener('click', toggleSidebarCollapse);
    }

    // Close modals on background click
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeModal(modal);
            }
        });
    });

    // Close modal buttons - using event delegation for dynamic content
    document.addEventListener('click', (e) => {
        // Check if clicked element or any parent is a close button
        const closeBtn = e.target.closest('.modal-close');
        if (closeBtn) {
            e.preventDefault();
            e.stopPropagation();
            const modal = closeBtn.closest('.modal');
            if (modal) {
                closeModal(modal);
            }
        }
    });

    // Schema explorer
    const schemaSearchInput = document.getElementById('schemaSearchInput');
    if (schemaSearchInput) {
        schemaSearchInput.addEventListener('input', debounce(searchSchema, 300));
    }

    const refreshSchemaDetailsBtn = document.getElementById('refreshSchemaDetailsBtn');
    if (refreshSchemaDetailsBtn) {
        refreshSchemaDetailsBtn.addEventListener('click', () => {
            loadDatabaseSchema(currentConnection);
        });
    }

    const refreshSchemaBtn = document.getElementById('refreshSchemaBtn');
    if (refreshSchemaBtn) {
        refreshSchemaBtn.addEventListener('click', () => {
            loadDatabaseSchema(currentConnection);
        });
    }

    // Initialize visualization controls
    initializeVizControls();

    // Initialize query mode to 'natural' to show Generate SQL button
    switchQueryMode('natural');
}

// ============================================================================
// DROPDOWN FUNCTIONALITY
// ============================================================================

function initializeDropdowns() {
    console.log('[Dropdown] Initializing dropdowns...');

    // Handle dropdown button clicks
    document.querySelectorAll('.dropdown-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const dropdown = btn.closest('.dropdown');
            console.log('[Dropdown] Button clicked');

            // Close other dropdowns
            document.querySelectorAll('.dropdown').forEach(d => {
                if (d !== dropdown) {
                    d.classList.remove('active');
                }
            });

            // Toggle current dropdown
            dropdown.classList.toggle('active');
        });
    });

    // Handle dropdown item clicks
    const dropdownItems = document.querySelectorAll('.dropdown-item');
    console.log('[Dropdown] Found', dropdownItems.length, 'dropdown items');

    dropdownItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.stopPropagation();
            const action = item.dataset.action;
            console.log('[Dropdown] Item clicked, action:', action);
            const dropdown = item.closest('.dropdown');

            // Close dropdown
            dropdown.classList.remove('active');

            // Handle action
            handleDropdownAction(action);
        });
    });

    // Close dropdowns when clicking outside
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.dropdown')) {
            document.querySelectorAll('.dropdown').forEach(dropdown => {
                dropdown.classList.remove('active');
            });
        }
    });
}

function handleDropdownAction(action) {
    console.log('[Dropdown] Handling action:', action);

    switch(action) {
        // Visualization actions
        case 'bar-chart':
            console.log('[Dropdown] Calling showVisualization(bar)');
            showVisualization('bar');
            break;
        case 'pie-chart':
            console.log('[Dropdown] Calling showVisualization(pie)');
            showVisualization('pie');
            break;
        case 'line-chart':
            console.log('[Dropdown] Calling showVisualization(line)');
            showVisualization('line');
            break;

        // Export actions
        case 'export-csv':
            exportResults('csv');
            break;
        case 'export-json':
            exportResults('json');
            break;
        case 'export-excel':
            exportResults('excel');
            break;
        case 'export-sql':
            exportResults('sql');
            break;

        default:
            console.log('[Dropdown] Unknown action:', action);
    }
}

function switchSection(sectionName) {
    console.log('Switching to section:', sectionName);

    // Hide all sections
    document.querySelectorAll('.content-section').forEach(section => {
        section.classList.remove('active');
    });

    // Show selected section
    const sectionId = `${sectionName}Section`;
    const section = document.getElementById(sectionId);

    if (section) {
        section.classList.add('active');

        // Load data for specific sections
        if (sectionName === 'databases') {
            loadConnectionsTree();
            // Load schema for current connection
            if (currentConnection !== undefined) {
                loadDatabaseSchema(currentConnection);
            }
        } else if (sectionName === 'library') {
            loadLibrary();
        }
    } else {
        // Show coming soon for unimplemented sections
        console.log(`${sectionName} section not yet implemented`);
    }
}

function toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('show');
}

function toggleSidebarCollapse() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('collapsed');

    // Save preference to localStorage
    const isCollapsed = sidebar.classList.contains('collapsed');
    localStorage.setItem('sidebarCollapsed', isCollapsed);
}

function closeModal(modal) {
    if (modal) {
        modal.classList.remove('show');
        console.log('Modal closed');
    }
}

// Close modal on ESC key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        const openModal = document.querySelector('.modal.show');
        if (openModal) {
            closeModal(openModal);
        }
    }
});

// ============================================================================
// DATABASE CONNECTIONS
// ============================================================================

async function loadConnections() {
    console.log('[DEBUG] Loading connections for dropdown...');
    try {
        const response = await fetch(`${API_BASE}/api/connections`, {
            headers: getAuthHeaders()
        });

        console.log('[DEBUG] Connections API response status:', response.status);

        const data = await response.json();
        console.log('[DEBUG] Connections API data:', data);

        if (data.success) {
            console.log('[DEBUG] Found', data.connections.length, 'connections');
            displayConnections(data.connections);
        } else {
            console.error('[DEBUG] Connections API returned success=false:', data.error);
        }
    } catch (error) {
        console.error('[DEBUG] Error loading connections:', error);
    }
}

function displayConnections(connections) {
    console.log('[DEBUG] displayConnections called with:', connections);

    const select = document.getElementById('connectionSelect');
    if (!select) {
        console.error('[DEBUG] connectionSelect element not found!');
        return;
    }

    // Clear and add default option
    select.innerHTML = '<option value="">Default Database (SQLite)</option>';
    console.log('[DEBUG] Dropdown cleared and default option added');

    // Add user connections
    let hasDefaultConnection = false;
    if (connections && connections.length > 0) {
        console.log('[DEBUG] Adding', connections.length, 'connections to dropdown');
        connections.forEach((conn, index) => {
            console.log(`[DEBUG] Adding connection ${index + 1}:`, conn.connection_name, 'ID:', conn.id);

            const option = document.createElement('option');
            option.value = conn.id;

            // Create a nice display name with database type icon
            const dbIcons = {
                'mysql': '🐬',
                'postgresql': '🐘',
                'sqlite': '📄'
            };
            const icon = dbIcons[conn.db_type] || '💾';
            option.textContent = `${icon} ${conn.connection_name}`;

            if (conn.is_default) {
                option.selected = true;
                currentConnection = conn.id;
                hasDefaultConnection = true;
                console.log('[DEBUG] Set default connection:', conn.connection_name);
            }
            select.appendChild(option);
        });
        console.log('[DEBUG] All connections added. Total options:', select.options.length);
    } else {
        console.log('[DEBUG] No connections to add (empty or null)');
    }

    // If no default connection is set, sync currentConnection with what's selected
    if (!hasDefaultConnection) {
        const selectedValue = select.value;
        currentConnection = selectedValue === "" ? null : selectedValue;
    }

    console.log('[DEBUG] Connections loaded. Current connection:', currentConnection);

    // Update AI hint if in natural mode
    if (queryMode === 'natural') {
        updateAiHintDatabase();
    }
}

function handleConnectionChange() {
    const selectValue = document.getElementById('connectionSelect').value;
    const select = document.getElementById('connectionSelect');

    // Store as null for default, or as string for user connections
    currentConnection = selectValue === "" ? null : selectValue;

    // Get the selected option text for display
    const selectedText = select.options[select.selectedIndex].text;

    console.log('[DEBUG] Connection changed to:', currentConnection, '(Type:', typeof currentConnection, ')');

    // Show notification
    const dbName = currentConnection ? selectedText : 'Default Database (SQLite)';
    showNotification(`Database switched to: ${dbName}`, 'info');

    // Update AI hint if in natural mode
    if (queryMode === 'natural') {
        updateAiHintDatabase();
    }

    // Load schema for the selected connection
    loadDatabaseSchema(currentConnection);

    // Reload query templates with new database schema
    loadQueryTemplates();
}

function openConnectionModal() {
    const modal = document.getElementById('connectionModal');
    loadConnectionManagementUI();
    modal.classList.add('show');
}

async function loadConnectionManagementUI() {
    const body = document.getElementById('connectionModalBody');

    body.innerHTML = `
        <div class="connection-management">
            <div class="connection-form-section">
                <h3>Add New Connection</h3>
                <form id="addConnectionForm">
                    <div class="form-row">
                        <div class="form-group">
                            <label>Connection Name *</label>
                            <input type="text" name="connection_name" required placeholder="My Production DB">
                        </div>
                        <div class="form-group">
                            <label>Database Type *</label>
                            <select name="db_type" required>
                                <option value="sqlite">SQLite</option>
                                <option value="mysql">MySQL</option>
                                <option value="postgresql">PostgreSQL</option>
                            </select>
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Host</label>
                            <input type="text" name="host" placeholder="localhost">
                        </div>
                        <div class="form-group">
                            <label>Port</label>
                            <input type="number" name="port" placeholder="3306">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Database Name *</label>
                            <input type="text" name="database_name" required placeholder="myapp_db">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Username</label>
                            <input type="text" name="username" placeholder="root">
                        </div>
                        <div class="form-group">
                            <label>Password</label>
                            <input type="password" name="password" placeholder="********">
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="checkbox-label">
                            <input type="checkbox" name="is_default">
                            <span>Set as default connection</span>
                        </label>
                    </div>
                    <div class="form-actions">
                        <button type="button" class="btn-secondary-sm" id="testConnectionBtn">Test Connection</button>
                        <button type="submit" class="btn-primary">Add Connection</button>
                    </div>
                    <div id="connectionAlert" class="auth-alert" style="display: none; margin-top: 16px;"></div>
                </form>
            </div>

            <div class="connection-list-section">
                <h3>Your Connections</h3>
                <div id="connectionsList"></div>
            </div>
        </div>
    `;

    // Load existing connections
    await loadConnectionsList();

    // Attach event handlers
    document.getElementById('addConnectionForm').addEventListener('submit', addConnection);
    document.getElementById('testConnectionBtn').addEventListener('click', testNewConnection);

    // Handle database type change to show/hide relevant fields
    const dbTypeSelect = document.querySelector('select[name="db_type"]');
    if (dbTypeSelect) {
        dbTypeSelect.addEventListener('change', updateFormFieldsForDbType);
        updateFormFieldsForDbType.call(dbTypeSelect); // Initial call
    }
}

function updateFormFieldsForDbType() {
    const dbType = this.value;
    const hostField = document.querySelector('input[name="host"]');
    const portField = document.querySelector('input[name="port"]');
    const usernameField = document.querySelector('input[name="username"]');
    const passwordField = document.querySelector('input[name="password"]');

    if (dbType === 'sqlite') {
        // SQLite only needs database name (file path)
        if (hostField) hostField.parentElement.style.display = 'none';
        if (portField) portField.parentElement.style.display = 'none';
        if (usernameField) usernameField.parentElement.style.display = 'none';
        if (passwordField) passwordField.parentElement.style.display = 'none';

        // Update placeholder for database name
        const dbNameField = document.querySelector('input[name="database_name"]');
        if (dbNameField) {
            dbNameField.placeholder = './data/myapp.db';
        }
    } else {
        // MySQL/PostgreSQL need all fields
        if (hostField) hostField.parentElement.style.display = 'block';
        if (portField) portField.parentElement.style.display = 'block';
        if (usernameField) usernameField.parentElement.style.display = 'block';
        if (passwordField) passwordField.parentElement.style.display = 'block';

        // Update placeholder for database name
        const dbNameField = document.querySelector('input[name="database_name"]');
        if (dbNameField) {
            dbNameField.placeholder = dbType === 'mysql' ? 'myapp_db' : 'postgres';
        }

        // Set default ports
        if (portField && !portField.value) {
            portField.placeholder = dbType === 'mysql' ? '3306' : '5432';
        }
    }
}

async function loadConnectionsList() {
    try {
        const response = await fetch(`${API_BASE}/api/connections`, {
            headers: getAuthHeaders()
        });

        const data = await response.json();

        if (data.success) {
            displayConnectionsList(data.connections);
        }
    } catch (error) {
        console.error('Error loading connections list:', error);
    }
}

function displayConnectionsList(connections) {
    const container = document.getElementById('connectionsList');

    if (connections.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>No connections yet</p></div>';
        return;
    }

    container.innerHTML = connections.map(conn => `
        <div class="connection-card ${conn.is_default ? 'default' : ''}">
            <div class="connection-info">
                <strong>${conn.connection_name}</strong>
                <span class="connection-type">${conn.db_type}</span>
                ${conn.is_default ? '<span class="badge-default">Default</span>' : ''}
            </div>
            <div class="connection-details">
                <small>${conn.host || 'localhost'}:${conn.port || 'N/A'} / ${conn.database_name}</small>
            </div>
            <div class="connection-actions">
                <button class="btn-icon-sm" onclick="testConnection(${conn.id})" title="Test">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                </button>
                <button class="btn-icon-sm" onclick='editConnection(${JSON.stringify(conn)})' title="Edit">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M12 20h9"></path>
                        <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path>
                    </svg>
                </button>
                ${!conn.is_default ? `
                <button class="btn-icon-sm" onclick="setDefaultConnection(${conn.id})" title="Set Default">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
                    </svg>
                </button>
                ` : ''}
                <button class="btn-icon-sm" onclick="deleteConnection(${conn.id})" title="Delete">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="3 6 5 6 21 6"></polyline>
                        <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                    </svg>
                </button>
            </div>
        </div>
    `).join('');
}

async function testNewConnection(e) {
    e.preventDefault();

    const form = document.getElementById('addConnectionForm');
    const formData = new FormData(form);
    const data = Object.fromEntries(formData);

    // Validate required fields
    if (!data.connection_name || !data.connection_name.trim()) {
        showConnectionAlert('Please enter a connection name', 'error');
        return;
    }

    if (!data.db_type) {
        showConnectionAlert('Please select a database type', 'error');
        return;
    }

    if (!data.database_name || !data.database_name.trim()) {
        showConnectionAlert('Please enter a database name', 'error');
        return;
    }

    // Validate database-specific requirements
    if (data.db_type === 'mysql' || data.db_type === 'postgresql') {
        if (!data.host || !data.host.trim()) {
            showConnectionAlert(`Please enter the host for ${data.db_type.toUpperCase()}`, 'error');
            return;
        }
        if (!data.username || !data.username.trim()) {
            showConnectionAlert(`Please enter the username for ${data.db_type.toUpperCase()}`, 'error');
            return;
        }
    }

    const btn = e.target;
    btn.disabled = true;
    btn.textContent = 'Testing...';

    try {
        const response = await fetch(`${API_BASE}/api/connections/test`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (result.success) {
            showConnectionAlert('✓ Connection successful!', 'success');
        } else {
            showConnectionAlert(`✗ Connection failed: ${result.error || 'Unknown error'}`, 'error');
        }
    } catch (error) {
        showConnectionAlert('✗ Error testing connection: ' + error.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Test Connection';
    }
}

async function addConnection(e) {
    e.preventDefault();

    // Check if we're in edit mode
    if (editingConnectionId) {
        await updateConnection(e);
        return;
    }

    const form = e.target;
    const formData = new FormData(form);
    const data = Object.fromEntries(formData);
    data.is_default = formData.has('is_default');

    // Validate required fields
    if (!data.connection_name || !data.connection_name.trim()) {
        showConnectionAlert('Please enter a connection name', 'error');
        return;
    }

    if (!data.db_type) {
        showConnectionAlert('Please select a database type', 'error');
        return;
    }

    if (!data.database_name || !data.database_name.trim()) {
        showConnectionAlert('Please enter a database name', 'error');
        return;
    }

    // Validate database-specific requirements
    if (data.db_type === 'mysql' || data.db_type === 'postgresql') {
        if (!data.host || !data.host.trim()) {
            showConnectionAlert(`Please enter the host for ${data.db_type.toUpperCase()}`, 'error');
            return;
        }
        if (!data.username || !data.username.trim()) {
            showConnectionAlert(`Please enter the username for ${data.db_type.toUpperCase()}`, 'error');
            return;
        }
    }

    try {
        const response = await fetch(`${API_BASE}/api/connections`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (result.success) {
            showConnectionAlert('✓ Connection added successfully!', 'success');

            // Wait a moment to show the success message
            setTimeout(() => {
                // Close the modal
                const modal = document.getElementById('connectionModal');
                closeModal(modal);

                // Reset form
                form.reset();
            }, 1500);

            // Refresh connections
            await loadConnectionsList();
            await loadConnections();

            // Refresh connections tree if in Database Setup section
            const dbSetupSection = document.getElementById('databasesSection');
            if (dbSetupSection && dbSetupSection.classList.contains('active')) {
                await loadConnectionsTree();
            }
        } else {
            showConnectionAlert(`✗ ${result.error || 'Failed to add connection'}`, 'error');
        }
    } catch (error) {
        showConnectionAlert('✗ Error adding connection: ' + error.message, 'error');
    }
}

async function updateConnection(e) {
    e.preventDefault();

    const form = e.target;
    const formData = new FormData(form);
    const data = Object.fromEntries(formData);
    data.is_default = formData.has('is_default');

    // Validate required fields
    if (!data.connection_name || !data.connection_name.trim()) {
        showConnectionAlert('Please enter a connection name', 'error');
        return;
    }

    if (!data.db_type) {
        showConnectionAlert('Please select a database type', 'error');
        return;
    }

    if (!data.database_name || !data.database_name.trim()) {
        showConnectionAlert('Please enter a database name', 'error');
        return;
    }

    // Validate database-specific requirements
    if (data.db_type === 'mysql' || data.db_type === 'postgresql') {
        if (!data.host || !data.host.trim()) {
            showConnectionAlert(`Please enter the host for ${data.db_type.toUpperCase()}`, 'error');
            return;
        }
        if (!data.username || !data.username.trim()) {
            showConnectionAlert(`Please enter the username for ${data.db_type.toUpperCase()}`, 'error');
            return;
        }
    }

    try {
        const response = await fetch(`${API_BASE}/api/connections/${editingConnectionId}`, {
            method: 'PUT',
            headers: getAuthHeaders(),
            body: JSON.stringify(data)
        });

        const result = await response.json();

        if (result.success) {
            showConnectionAlert('✓ Connection updated successfully!', 'success');

            // Reset edit mode
            cancelEdit();

            // Refresh connections
            await loadConnectionsList();
            await loadConnections();

            // Refresh connections tree if in Database Setup section
            const dbSetupSection = document.getElementById('databasesSection');
            if (dbSetupSection && dbSetupSection.classList.contains('active')) {
                await loadConnectionsTree();
            }
        } else {
            showConnectionAlert(`✗ ${result.error || 'Failed to update connection'}`, 'error');
        }
    } catch (error) {
        showConnectionAlert('✗ Error updating connection: ' + error.message, 'error');
    }
}

async function testConnection(connectionId) {
    try {
        const response = await fetch(`${API_BASE}/api/connections/${connectionId}/test`, {
            method: 'POST',
            headers: getAuthHeaders()
        });

        const result = await response.json();

        if (result.success) {
            alert('Connection successful!');
        } else {
            alert(`Connection failed: ${result.error}`);
        }
    } catch (error) {
        alert('Error testing connection');
    }
}

async function setDefaultConnection(connectionId) {
    try {
        const response = await fetch(`${API_BASE}/api/connections/${connectionId}/default`, {
            method: 'PUT',
            headers: getAuthHeaders()
        });

        const result = await response.json();

        if (result.success) {
            await loadConnectionsList();
            await loadConnections();
        }
    } catch (error) {
        console.error('Error setting default connection:', error);
    }
}

async function deleteConnection(connectionId) {
    if (!confirm('Are you sure you want to delete this connection?')) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/connections/${connectionId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        });

        const result = await response.json();

        if (result.success) {
            showConnectionAlert('✓ Connection deleted successfully!', 'success');
            await loadConnectionsList();
            await loadConnections();

            // Refresh connections tree if in Database Setup section
            const dbSetupSection = document.getElementById('databasesSection');
            if (dbSetupSection && dbSetupSection.classList.contains('active')) {
                await loadConnectionsTree();
            }
        } else {
            showConnectionAlert(`✗ ${result.error || 'Failed to delete connection'}`, 'error');
        }
    } catch (error) {
        console.error('Error deleting connection:', error);
        showConnectionAlert('✗ Error deleting connection: ' + error.message, 'error');
    }
}

function editConnection(connection) {
    // Set edit mode
    editingConnectionId = connection.id;

    // Update form heading
    const formSection = document.querySelector('.connection-form-section h3');
    if (formSection) {
        formSection.textContent = 'Edit Connection';
    }

    // Populate form fields
    const form = document.getElementById('addConnectionForm');
    if (form) {
        form.querySelector('input[name="connection_name"]').value = connection.connection_name || '';
        form.querySelector('select[name="db_type"]').value = connection.db_type || 'sqlite';
        form.querySelector('input[name="host"]').value = connection.host || '';
        form.querySelector('input[name="port"]').value = connection.port || '';
        form.querySelector('input[name="database_name"]').value = connection.database_name || '';
        form.querySelector('input[name="username"]').value = connection.username || '';
        form.querySelector('input[name="password"]').value = ''; // Don't populate password for security
        form.querySelector('input[name="is_default"]').checked = connection.is_default || false;

        // Trigger database type change to show/hide appropriate fields
        const dbTypeSelect = form.querySelector('select[name="db_type"]');
        if (dbTypeSelect) {
            updateFormFieldsForDbType.call(dbTypeSelect);
        }

        // Update submit button text
        const submitBtn = form.querySelector('button[type="submit"]');
        if (submitBtn) {
            submitBtn.textContent = 'Update Connection';
        }

        // Update test button (optional - could disable it in edit mode)
        const testBtn = document.getElementById('testConnectionBtn');
        if (testBtn) {
            testBtn.textContent = 'Test Connection';
        }

        // Add cancel button if it doesn't exist
        addCancelButton();

        // Scroll to form
        form.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
}

function addCancelButton() {
    const formActions = document.querySelector('.form-actions');
    if (!formActions) return;

    // Check if cancel button already exists
    if (document.getElementById('cancelEditBtn')) return;

    // Create cancel button
    const cancelBtn = document.createElement('button');
    cancelBtn.type = 'button';
    cancelBtn.id = 'cancelEditBtn';
    cancelBtn.className = 'btn-secondary-sm';
    cancelBtn.textContent = 'Cancel';
    cancelBtn.onclick = cancelEdit;

    // Insert before submit button
    const submitBtn = formActions.querySelector('button[type="submit"]');
    formActions.insertBefore(cancelBtn, submitBtn);
}

function cancelEdit() {
    // Reset edit mode
    editingConnectionId = null;

    // Reset form
    const form = document.getElementById('addConnectionForm');
    if (form) {
        form.reset();
    }

    // Update heading
    const formSection = document.querySelector('.connection-form-section h3');
    if (formSection) {
        formSection.textContent = 'Add New Connection';
    }

    // Update submit button text
    const submitBtn = form.querySelector('button[type="submit"]');
    if (submitBtn) {
        submitBtn.textContent = 'Add Connection';
    }

    // Remove cancel button
    const cancelBtn = document.getElementById('cancelEditBtn');
    if (cancelBtn) {
        cancelBtn.remove();
    }

    // Trigger database type change to reset form fields
    const dbTypeSelect = form.querySelector('select[name="db_type"]');
    if (dbTypeSelect) {
        updateFormFieldsForDbType.call(dbTypeSelect);
    }
}

function showConnectionAlert(message, type) {
    const alert = document.getElementById('connectionAlert');
    alert.textContent = message;
    alert.className = `auth-alert ${type}`;
    alert.style.display = 'block';

    setTimeout(() => {
        alert.style.display = 'none';
    }, 5000);
}

// ============================================================================
// QUERY EXECUTION
// ============================================================================

async function executeQuery() {
    // Use generated SQL if available, otherwise use query input
    let query = window.generatedSQL || document.getElementById('queryInput').value.trim();

    // Clear the generated SQL after using it
    if (window.generatedSQL) {
        window.generatedSQL = null;
    }

    if (!query) {
        showNotification('Please enter a query', 'warning');
        return;
    }

    const btn = document.getElementById('executeBtn');

    // Use new button loading state if available
    if (typeof setButtonLoading === 'function') {
        setButtonLoading(btn, 'Executing...');
    } else {
        btn.disabled = true;
        btn.innerHTML = `
            <svg class="spin" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="12" y1="2" x2="12" y2="6"></line>
                <line x1="12" y1="18" x2="12" y2="22"></line>
                <line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line>
                <line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line>
                <line x1="2" y1="12" x2="6" y2="12"></line>
                <line x1="18" y1="12" x2="22" y2="12"></line>
                <line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line>
                <line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line>
            </svg>
            Executing...
        `;
    }

    try {
        const requestBody = { query };
        if (currentConnection) {
            requestBody.connection_id = parseInt(currentConnection);
        }

        console.log('[DEBUG] Executing query with:', {
            query: query,
            currentConnection: currentConnection,
            connection_id: requestBody.connection_id,
            requestBody: requestBody
        });

        const response = await fetch(`${API_BASE}/api/query`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify(requestBody)
        });

        const data = await response.json();
        console.log('[DEBUG] Query response:', data);

        if (data.success) {
            currentQuery = data;
            displayResults(data);
            showNotification(`Query executed successfully! ${data.count} rows returned`, 'success');
            loadHistory(); // Refresh history
        } else {
            console.error('[DEBUG] Query failed:', data.error);
            // Use new error handler if available
            if (typeof handleError === 'function') {
                handleError(data.error || 'Query failed', 'executing query');
            } else {
                showNotification(data.error || 'Query failed', 'error');
            }
        }
    } catch (error) {
        console.error('[DEBUG] Exception in executeQuery:', error);
        console.error('[DEBUG] Error stack:', error.stack);
        // Use new error handler if available
        if (typeof handleError === 'function') {
            handleError(error, 'executing query');
        } else {
            showNotification('Error executing query: ' + error.message, 'error');
        }
    } finally {
        // Remove button loading state
        if (typeof removeButtonLoading === 'function') {
            removeButtonLoading(btn);
        } else {
            btn.disabled = false;
            btn.innerHTML = `
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polygon points="5 3 19 12 5 21 5 3"></polygon>
                </svg>
                Execute Query
            `;
        }
    }
}

function displayResults(data) {
    try {
        // Store results for visualization
        currentResults = data.results;

        // Show SQL preview
        const sqlPreview = document.getElementById('sqlPreview');
        const sqlCode = document.getElementById('sqlCode');
        if (sqlCode && data.sql) {
            sqlCode.textContent = data.sql;
        }
        if (sqlPreview) {
            sqlPreview.style.display = 'block';
        }

        // Show results section
        const resultsSection = document.getElementById('resultsSection');
        if (resultsSection) {
            resultsSection.style.display = 'block';
        }

        // Update results info
        const resultsCount = document.getElementById('resultsCount');
        const resultsTime = document.getElementById('resultsTime');
        if (resultsCount) {
            resultsCount.textContent = `${data.count || 0} rows`;
        }
        if (resultsTime) {
            resultsTime.textContent = `${data.execution_time || 0}s`;
        }

        // Display table
        const thead = document.getElementById('resultsTableHead');
        const tbody = document.getElementById('resultsTableBody');

        if (!thead || !tbody) {
            console.error('[DEBUG] Results table elements not found');
            showNotification('Results table not found in page', 'error');
            return;
        }

        if (data.results && data.results.length > 0) {
            // Create headers
            const headers = Object.keys(data.results[0]);
            thead.innerHTML = `<tr>${headers.map(h => `<th>${h}</th>`).join('')}</tr>`;

            // Create rows
            tbody.innerHTML = data.results.map(row => {
                return `<tr>${headers.map(h => `<td>${row[h] !== null ? row[h] : 'NULL'}</td>`).join('')}</tr>`;
            }).join('');
        } else {
            thead.innerHTML = '';
            tbody.innerHTML = '<tr><td colspan="100" style="text-align: center; padding: 40px; color: var(--text-muted);">No results</td></tr>';
        }

        // Scroll to results
        if (resultsSection) {
            resultsSection.scrollIntoView({ behavior: 'smooth' });
        }
    } catch (error) {
        console.error('[DEBUG] Error in displayResults:', error);
        console.error('[DEBUG] Error stack:', error.stack);
        console.error('[DEBUG] Data received:', data);
        showNotification('Error displaying results: ' + error.message, 'error');
    }
}

function clearQuery() {
    document.getElementById('queryInput').value = '';
    document.getElementById('queryInput').focus();
}

function copySql() {
    const sql = document.getElementById('sqlCode').textContent;
    navigator.clipboard.writeText(sql).then(() => {
        const btn = document.getElementById('copySqlBtn');
        btn.innerHTML = `
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
        `;
        setTimeout(() => {
            btn.innerHTML = `
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                </svg>
            `;
        }, 2000);
    });
}

// =============================================================================
// QUERY MODE & AI FEATURES
// =============================================================================

function switchQueryMode(mode) {
    queryMode = mode;

    const naturalBtn = document.getElementById('naturalModeBtn');
    const sqlBtn = document.getElementById('sqlModeBtn');
    const visualBtn = document.getElementById('visualModeBtn');
    const aiHint = document.getElementById('aiModeHint');
    const queryInputContainer = document.querySelector('.query-input-container');
    const visualQueryBuilder = document.getElementById('visualQueryBuilder');
    const sqlPreview = document.getElementById('sqlPreview');

    // Reset all buttons
    naturalBtn?.classList.remove('active');
    sqlBtn?.classList.remove('active');
    visualBtn?.classList.remove('active');

    if (mode === 'natural') {
        naturalBtn?.classList.add('active');
        aiHint?.classList.remove('hidden');
        queryInputContainer.style.display = 'block';
        visualQueryBuilder.style.display = 'none';
        sqlPreview.style.display = 'none';

        const queryInput = document.getElementById('queryInput');
        const generateBtn = document.getElementById('generateSqlBtn');
        const executeBtnText = document.getElementById('executeBtnText');

        if (queryInput) queryInput.placeholder = "Type your question in natural language, e.g., 'Show me all users from last month'";
        if (generateBtn) generateBtn.style.display = 'flex';
        if (executeBtnText) executeBtnText.textContent = 'Execute Query';

        updateAiHintDatabase();
    } else if (mode === 'sql') {
        sqlBtn?.classList.add('active');
        aiHint?.classList.add('hidden');
        queryInputContainer.style.display = 'block';
        visualQueryBuilder.style.display = 'none';

        const queryInput = document.getElementById('queryInput');
        const generateBtn = document.getElementById('generateSqlBtn');
        const executeBtnText = document.getElementById('executeBtnText');

        if (queryInput) queryInput.placeholder = "Type your SQL query, e.g., 'SELECT * FROM users WHERE created_at > DATE_SUB(NOW(), INTERVAL 1 MONTH)'";
        if (generateBtn) generateBtn.style.display = 'none';
        if (executeBtnText) executeBtnText.textContent = 'Execute SQL';
    } else if (mode === 'visual') {
        visualBtn?.classList.add('active');
        aiHint?.classList.add('hidden');
        queryInputContainer.style.display = 'none';
        visualQueryBuilder.style.display = 'block';
        sqlPreview.style.display = 'none';

        // Load tables into Visual Query Builder
        loadVQBTables();
    }
}

function updateAiHintDatabase() {
    const select = document.getElementById('connectionSelect');
    const aiHint = document.getElementById('aiModeHint');

    if (!select || !aiHint) {
        console.warn('[DEBUG] Could not find connectionSelect or aiModeHint elements');
        return;
    }

    const selectedIndex = select.selectedIndex;
    const selectedOption = select.options[selectedIndex];
    const selectedText = selectedOption ? selectedOption.text : 'Default Database (SQLite)';

    console.log('[DEBUG] Updating AI hint with database:', selectedText);

    const hintSpan = aiHint.querySelector('span');

    if (hintSpan) {
        hintSpan.textContent = `AI-powered query generation enabled for: ${selectedText}`;
    } else {
        console.warn('[DEBUG] Could not find span element in AI hint');
    }
}

async function generateSqlFromNatural() {
    const query = document.getElementById('queryInput').value.trim();

    if (!query) {
        alert('Please enter a question first');
        return;
    }

    const btn = document.getElementById('generateSqlBtn');
    const originalText = btn.innerHTML;

    btn.disabled = true;
    btn.innerHTML = `
        <svg class="spin" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="12" y1="2" x2="12" y2="6"></line>
            <line x1="12" y1="18" x2="12" y2="22"></line>
            <line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line>
            <line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line>
            <line x1="2" y1="12" x2="6" y2="12"></line>
            <line x1="18" y1="12" x2="22" y2="12"></line>
            <line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line>
            <line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line>
        </svg>
        Generating...
    `;

    try {
        const requestBody = { query };
        if (currentConnection) {
            requestBody.connection_id = parseInt(currentConnection);
        }

        console.log('[DEBUG] Generating SQL with:', {
            query: query,
            currentConnection: currentConnection,
            connection_id: requestBody.connection_id,
            requestBody: requestBody
        });

        const response = await fetch(`${API_BASE}/api/query/generate`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify(requestBody)
        });

        const data = await response.json();

        if (data.success) {
            // Show the generated SQL in preview area
            const sqlPreview = document.getElementById('sqlPreview');
            const sqlCode = document.getElementById('sqlCode');
            sqlCode.textContent = data.sql;
            sqlPreview.style.display = 'block';

            // Store the generated SQL for execution
            // Keep the natural language query visible in the input box
            window.generatedSQL = data.sql;

            // Show success message
            showNotification('SQL generated successfully! Review and click "Execute Query" to run it.', 'success');
        } else {
            alert(data.error || 'Failed to generate SQL');
        }
    } catch (error) {
        alert('Error generating SQL: ' + error.message);
        console.error(error);
    } finally {
        btn.disabled = false;
        btn.innerHTML = originalText;
    }
}

// Initialize Web Speech API
function initVoiceRecognition() {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        console.warn('Speech recognition not supported');
        return false;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        document.getElementById('queryInput').value = transcript;
        stopVoiceRecording();

        // Show notification
        showNotification(`Voice input captured: "${transcript}"`, 'success');
    };

    recognition.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        stopVoiceRecording();

        if (event.error !== 'no-speech') {
            showNotification('Voice recognition error: ' + event.error, 'error');
        }
    };

    recognition.onend = () => {
        stopVoiceRecording();
    };

    return true;
}

function toggleVoiceInput() {
    if (!recognition) {
        if (!initVoiceRecognition()) {
            alert('Voice recognition is not supported in your browser. Please use Chrome, Edge, or Safari.');
            return;
        }
    }

    if (isRecording) {
        stopVoiceRecording();
    } else {
        startVoiceRecording();
    }
}

function startVoiceRecording() {
    try {
        recognition.start();
        isRecording = true;

        const voiceBtn = document.getElementById('voiceBtn');
        voiceBtn.classList.add('recording');
        voiceBtn.title = 'Stop Recording';

        showNotification('Listening... Speak your question', 'info');
    } catch (error) {
        console.error('Error starting voice recognition:', error);
        showNotification('Could not start voice recognition', 'error');
    }
}

function stopVoiceRecording() {
    if (recognition && isRecording) {
        recognition.stop();
    }

    isRecording = false;
    const voiceBtn = document.getElementById('voiceBtn');
    voiceBtn.classList.remove('recording');
    voiceBtn.title = 'Voice Input';
}

// Show notification helper (now uses new toast system from ui-utils.js)
function showNotification(message, type = 'info') {
    // Use new toast system if available, fallback to old system
    if (typeof showToast === 'function') {
        showToast(message, type);
    } else {
        // Fallback to old notification system
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    ${type === 'success' ? '<polyline points="20 6 9 17 4 12"></polyline>' :
                      type === 'error' ? '<circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line>' :
                      '<circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line>'}
                </svg>
                <span>${message}</span>
            </div>
        `;

        document.body.appendChild(notification);

        // Trigger animation
        setTimeout(() => notification.classList.add('show'), 10);

        // Remove after 4 seconds
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => notification.remove(), 300);
        }, 4000);
    }
}

function exportResults(format = 'csv') {
    if (!currentQuery || !currentQuery.results) {
        showNotification('No results to export', 'warning');
        return;
    }

    const results = currentQuery.results;
    const headers = Object.keys(results[0]);
    let content, mimeType, extension;

    switch(format) {
        case 'csv':
            content = [
                headers.join(','),
                ...results.map(row => headers.map(h => JSON.stringify(row[h] || '')).join(','))
            ].join('\n');
            mimeType = 'text/csv';
            extension = 'csv';
            break;

        case 'json':
            content = JSON.stringify(results, null, 2);
            mimeType = 'application/json';
            extension = 'json';
            break;

        case 'excel':
            // For Excel, we'll create a CSV with UTF-8 BOM for better Excel compatibility
            const bom = '\uFEFF';
            content = bom + [
                headers.join(','),
                ...results.map(row => headers.map(h => JSON.stringify(row[h] || '')).join(','))
            ].join('\n');
            mimeType = 'text/csv;charset=utf-8';
            extension = 'csv';
            break;

        case 'sql':
            // Generate INSERT statements
            const tableName = 'exported_data';
            const insertStatements = results.map(row => {
                const values = headers.map(h => {
                    const val = row[h];
                    if (val === null || val === undefined) return 'NULL';
                    if (typeof val === 'string') return `'${val.replace(/'/g, "''")}'`;
                    return val;
                }).join(', ');
                return `INSERT INTO ${tableName} (${headers.join(', ')}) VALUES (${values});`;
            }).join('\n');
            content = `-- Exported data (${results.length} rows)\n\n${insertStatements}`;
            mimeType = 'text/plain';
            extension = 'sql';
            break;

        default:
            showNotification('Unknown export format', 'error');
            return;
    }

    // Download file
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `query_results_${Date.now()}.${extension}`;
    a.click();
    URL.revokeObjectURL(url);

    showNotification(`Exported ${results.length} rows as ${format.toUpperCase()}`, 'success');
}

// ============================================================================
// LIBRARY (Unified History + Saved Queries)
// ============================================================================

function loadLibrary() {
    // Check which tab is active and load appropriate data
    const activeTab = document.querySelector('.library-tab.active');
    const tabName = activeTab ? activeTab.dataset.tab : 'history';

    if (tabName === 'history') {
        loadHistory();
    } else if (tabName === 'saved') {
        loadSavedQueries();
    } else if (tabName === 'favorites') {
        loadSavedQueries();
        setTimeout(() => filterSavedQueries('favorites'), 100);
    }
}

// ============================================================================
// QUERY HISTORY
// ============================================================================

async function loadHistory() {
    try {
        const response = await fetch(`${API_BASE}/api/history?limit=50`, {
            headers: getAuthHeaders()
        });

        const data = await response.json();

        if (data.success) {
            displayHistory(data.history);
        }
    } catch (error) {
        console.error('Error loading history:', error);
    }
}

function displayHistory(history) {
    const container = document.getElementById('historyList');

    if (history.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <circle cx="12" cy="12" r="10"></circle>
                    <polyline points="12 6 12 12 16 14"></polyline>
                </svg>
                <p>No query history yet</p>
                <small>Your executed queries will appear here</small>
            </div>
        `;
        return;
    }

    container.innerHTML = history.map(item => `
        <div class="history-item" onclick='replayQuery(${JSON.stringify(item.natural_query)})'>
            <div class="history-item-query">${item.natural_query}</div>
            <div class="history-item-meta">
                <span>${item.status === 'success' ? '✓' : '✗'}</span>
                <span>${item.result_count || 0} rows</span>
                <span>${formatTime(item.created_at)}</span>
            </div>
        </div>
    `).join('');
}

async function searchHistory(e) {
    const searchTerm = e.target.value.trim();

    if (!searchTerm) {
        loadHistory();
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/history/search?q=${encodeURIComponent(searchTerm)}`, {
            headers: getAuthHeaders()
        });

        const data = await response.json();

        if (data.success) {
            displayHistory(data.results);
        }
    } catch (error) {
        console.error('Error searching history:', error);
    }
}

function replayQuery(query) {
    document.getElementById('queryInput').value = query;
    // Switch to home section (query builder)
    switchSection('home');
    // Update active nav item
    document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
    document.querySelector('.nav-item[data-section="home"]').classList.add('active');
    // Execute the query
    setTimeout(() => executeQuery(), 100);
}

// ============================================================================
// SAVED QUERIES
// ============================================================================

let allSavedQueries = [];

async function loadSavedQueries() {
    try {
        const response = await fetch(`${API_BASE}/api/saved`, {
            headers: getAuthHeaders()
        });

        const data = await response.json();

        if (data.success) {
            allSavedQueries = data.queries;
            displaySavedQueries(data.queries);
        }
    } catch (error) {
        console.error('Error loading saved queries:', error);
        // Use new error handler if available
        if (typeof handleError === 'function') {
            handleError(error, 'loading saved queries');
        } else {
            showNotification('Failed to load saved queries', 'error');
        }
    }
}

function displaySavedQueries(queries) {
    const container = document.getElementById('savedList');

    if (queries.length === 0) {
        // Use new empty state component if available
        if (typeof showEmptyState === 'function') {
            showEmptyState('#savedList', {
                icon: 'database',
                title: 'No saved queries',
                message: 'Save your favorite queries for quick access and reuse',
                className: 'empty-state-saved-queries',
                actions: [{
                    text: 'Go to Query Builder',
                    primary: true,
                    onClick: () => {
                        switchSection('home');
                        document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
                        document.querySelector('.nav-item[data-section="home"]')?.classList.add('active');
                    }
                }]
            });
        } else {
            // Fallback to basic empty state
            container.innerHTML = `
                <div class="empty-state">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                        <path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path>
                    </svg>
                    <p>No saved queries</p>
                    <small>Save your favorite queries for quick access</small>
                </div>
            `;
        }
        return;
    }

    container.innerHTML = queries.map(item => `
        <div class="saved-item">
            <div class="saved-item-header">
                <div class="saved-item-name">${item.name}</div>
                <div class="saved-item-actions">
                    <button class="btn-icon-sm" onclick="toggleFavorite(${item.id}, ${item.is_favorite})" title="${item.is_favorite ? 'Remove from favorites' : 'Add to favorites'}">
                        ${item.is_favorite ? '⭐' : '☆'}
                    </button>
                    <button class="btn-icon-sm" onclick='loadSavedQuery(${JSON.stringify(item)})' title="Load query">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polygon points="5 3 19 12 5 21 5 3"></polygon>
                        </svg>
                    </button>
                    <button class="btn-icon-sm" onclick="deleteSavedQuery(${item.id})" title="Delete">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="3 6 5 6 21 6"></polyline>
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                        </svg>
                    </button>
                </div>
            </div>
            ${item.description ? `<div class="saved-item-desc">${item.description}</div>` : ''}
            <div class="saved-item-meta">
                <span>📁 ${item.folder}</span>
                ${item.tags ? `<span>🏷️ ${item.tags}</span>` : ''}
                <span>${formatTime(item.created_at)}</span>
            </div>
        </div>
    `).join('');
}

function filterSavedQueries(filter) {
    if (filter === 'all') {
        displaySavedQueries(allSavedQueries);
    } else if (filter === 'favorites') {
        displaySavedQueries(allSavedQueries.filter(q => q.is_favorite));
    }
}

function loadSavedQuery(query) {
    document.getElementById('queryInput').value = query.natural_query;
    // Switch to home section (query builder)
    switchSection('home');
    // Update active nav item
    document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
    document.querySelector('.nav-item[data-section="home"]').classList.add('active');
}

async function toggleFavorite(queryId, isFavorite) {
    try {
        const response = await fetch(`${API_BASE}/api/saved/${queryId}/favorite`, {
            method: 'PUT',
            headers: getAuthHeaders()
        });

        const result = await response.json();

        if (result.success) {
            await loadSavedQueries();
        }
    } catch (error) {
        console.error('Error toggling favorite:', error);
    }
}

async function deleteSavedQuery(queryId) {
    if (!confirm('Are you sure you want to delete this saved query?')) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/saved/${queryId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        });

        const result = await response.json();

        if (result.success) {
            await loadSavedQueries();
        }
    } catch (error) {
        console.error('Error deleting saved query:', error);
    }
}

function showSaveQueryModal() {
    if (!currentQuery) {
        alert('No query to save');
        return;
    }

    const name = prompt('Enter a name for this query:');
    if (!name) return;

    const description = prompt('Enter a description (optional):');

    saveQuery(name, description);
}

async function saveQuery(name, description) {
    try {
        const response = await fetch(`${API_BASE}/api/saved`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({
                name,
                description,
                natural_query: currentQuery.query,
                sql_query: currentQuery.sql,
                folder: 'default'
            })
        });

        const result = await response.json();

        if (result.success) {
            alert('Query saved successfully!');
            await loadSavedQueries();
        } else {
            alert(result.error || 'Failed to save query');
        }
    } catch (error) {
        alert('Error saving query');
        console.error(error);
    }
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function formatTime(timestamp) {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;

    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;

    return date.toLocaleDateString();
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// ============================================================================
// CSS HELPER (for spinning animation)
// ============================================================================

const style = document.createElement('style');
style.textContent = `
    @keyframes spin {
        from { transform: rotate(0deg); }
        to { transform: rotate(360deg); }
    }
    .spin {
        animation: spin 1s linear infinite;
    }

    .connection-card {
        padding: 16px;
        background: var(--dark-bg);
        border: 1px solid var(--border-color);
        border-radius: 8px;
        margin-bottom: 12px;
    }

    .connection-card.default {
        border-color: var(--primary-color);
        background: rgba(99, 102, 241, 0.05);
    }

    .connection-info {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 8px;
    }

    .connection-type {
        padding: 4px 8px;
        background: var(--card-bg);
        border-radius: 4px;
        font-size: 12px;
        color: var(--text-secondary);
    }

    .badge-default {
        padding: 4px 8px;
        background: var(--primary-color);
        color: white;
        border-radius: 4px;
        font-size: 12px;
        font-weight: 600;
    }

    .connection-details {
        margin-bottom: 12px;
    }

    .connection-details small {
        color: var(--text-muted);
        font-size: 13px;
    }

    .connection-actions {
        display: flex;
        gap: 8px;
    }

    .connection-management {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 24px;
    }

    .form-row {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 16px;
        margin-bottom: 16px;
    }

    .form-group {
        margin-bottom: 16px;
    }

    .form-group label {
        display: block;
        font-size: 14px;
        font-weight: 500;
        color: var(--text-primary);
        margin-bottom: 8px;
    }

    .form-group input,
    .form-group select {
        width: 100%;
        padding: 10px 12px;
        background: var(--dark-bg);
        border: 1px solid var(--border-color);
        border-radius: 8px;
        color: var(--text-primary);
        font-size: 14px;
    }

    .form-group input:focus,
    .form-group select:focus {
        outline: none;
        border-color: var(--primary-color);
    }

    .form-actions {
        display: flex;
        gap: 12px;
        margin-top: 20px;
    }

    .form-actions button {
        flex: 1;
    }

    .saved-item-header {
        display: flex;
        justify-content: space-between;
        align-items: start;
        margin-bottom: 8px;
    }

    .saved-item-actions {
        display: flex;
        gap: 4px;
    }

    .saved-item-desc {
        font-size: 13px;
        color: var(--text-secondary);
        margin-bottom: 8px;
    }

    @media (max-width: 768px) {
        .connection-management {
            grid-template-columns: 1fr;
        }

        .form-row {
            grid-template-columns: 1fr;
        }
    }
`;
document.head.appendChild(style);

// =============================================================================
// CONNECTION TREE MANAGEMENT
// =============================================================================

// Load and display connections tree
async function loadConnectionsTree() {
    const connectionsTree = document.getElementById('connectionsTree');

    try {
        // Show loading state
        connectionsTree.innerHTML = `
            <div class="tree-loading">
                <svg class="spin" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <line x1="12" y1="2" x2="12" y2="6"></line>
                    <line x1="12" y1="18" x2="12" y2="22"></line>
                    <line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line>
                    <line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line>
                    <line x1="2" y1="12" x2="6" y2="12"></line>
                    <line x1="18" y1="12" x2="22" y2="12"></line>
                    <line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line>
                    <line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line>
                </svg>
                <div>Loading connections...</div>
            </div>
        `;

        // Load user connections
        const response = await fetch(`${API_BASE}/api/connections`, {
            headers: getAuthHeaders()
        });

        const data = await response.json();

        if (!data.success) {
            throw new Error(data.error || 'Failed to load connections');
        }

        // Build tree
        let html = '';

        // Add default database connection
        html += buildConnectionNode({
            id: null,
            connection_name: 'Default Database',
            db_type: 'sqlite',
            is_default: true,
            is_user_connection: false
        });

        // Add user connections
        if (data.connections && data.connections.length > 0) {
            data.connections.forEach(conn => {
                html += buildConnectionNode({
                    ...conn,
                    is_user_connection: true
                });
            });
        }

        connectionsTree.innerHTML = html;

        // Attach event handlers
        attachTreeEventHandlers();

    } catch (error) {
        console.error('Error loading connections tree:', error);
        connectionsTree.innerHTML = `
            <div class="empty-state">
                <p>Failed to load connections</p>
                <small>${error.message}</small>
            </div>
        `;
    }
}

// Build a connection node
function buildConnectionNode(connection) {
    // Database-specific icons with distinctive symbols
    const dbTypeIcons = {
        'mysql': `
            <circle cx="12" cy="12" r="10"></circle>
            <path d="M9 9h6v6H9z"></path>
            <path d="M9 9l6 6M15 9l-6 6"></path>
        `,
        'postgresql': `
            <ellipse cx="12" cy="5" rx="9" ry="3"></ellipse>
            <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path>
            <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path>
        `,
        'sqlite': `
            <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path>
            <polyline points="13 2 13 9 20 9"></polyline>
            <path d="M9 13h6M9 17h6"></path>
        `
    };

    const icon = dbTypeIcons[connection.db_type] || dbTypeIcons['sqlite'];
    const iconClass = connection.is_default && !connection.is_user_connection ? 'default' : connection.db_type;
    const connectionId = connection.id || 'default';

    // Database type labels with emoji indicators
    const dbTypeLabels = {
        'mysql': '🐬 MySQL',
        'postgresql': '🐘 PostgreSQL',
        'sqlite': '📄 SQLite'
    };

    const dbLabel = dbTypeLabels[connection.db_type] || connection.db_type;

    return `
        <div class="tree-node" data-connection-id="${connectionId}" data-type="connection">
            <div class="tree-node-header ${connection.is_default ? 'default-db' : ''}">
                <svg class="tree-expand-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="9 18 15 12 9 6"></polyline>
                </svg>
                <svg class="tree-node-icon ${iconClass}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    ${icon}
                </svg>
                <span class="tree-node-label">${connection.connection_name}</span>
                <span class="tree-node-badge">${dbLabel}</span>
            </div>
            <div class="tree-children"></div>
        </div>
    `;
}

// Build a table node
function buildTableNode(tableName, columns) {
    // Skip system tables
    if (tableName === 'sqlite_sequence') return '';

    return `
        <div class="tree-node" data-table="${tableName}" data-type="table">
            <div class="tree-node-header">
                <svg class="tree-expand-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="9 18 15 12 9 6"></polyline>
                </svg>
                <svg class="tree-node-icon table" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M3 3h7v7H3z"></path>
                    <path d="M14 3h7v7h-7z"></path>
                    <path d="M14 14h7v7h-7z"></path>
                    <path d="M3 14h7v7H3z"></path>
                </svg>
                <span class="tree-node-label">${tableName}</span>
                <span class="tree-node-badge">${columns.length} cols</span>
            </div>
            <div class="tree-children">
                ${columns.map(col => buildColumnNode(col)).join('')}
            </div>
        </div>
    `;
}

// Build a column node
function buildColumnNode(column) {
    return `
        <div class="tree-node" data-column="${column.name}" data-type="column">
            <div class="tree-node-header">
                <svg class="tree-expand-icon hidden" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="9 18 15 12 9 6"></polyline>
                </svg>
                <svg class="tree-node-icon column" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path>
                    <polyline points="13 2 13 9 20 9"></polyline>
                </svg>
                <span class="tree-node-label">${column.name}</span>
                <span class="tree-column-type">${column.type}</span>
            </div>
        </div>
    `;
}

// Attach event handlers to tree nodes
function attachTreeEventHandlers() {
    document.querySelectorAll('.tree-node[data-type="connection"]').forEach(node => {
        const header = node.querySelector('.tree-node-header');
        const expandIcon = header.querySelector('.tree-expand-icon');

        // Click on expand icon - toggle expansion
        expandIcon.addEventListener('click', async (e) => {
            e.stopPropagation();
            await toggleConnectionNode(node);
        });

        // Click on rest of header - show details
        header.addEventListener('click', async (e) => {
            if (e.target === expandIcon || expandIcon.contains(e.target)) {
                return; // Already handled by expand icon
            }
            e.stopPropagation();

            // Highlight selected node
            document.querySelectorAll('.tree-node-header').forEach(h => h.classList.remove('selected'));
            header.classList.add('selected');

            // Show connection details
            await showConnectionDetails(node);
        });
    });

    document.querySelectorAll('.tree-node[data-type="table"]').forEach(node => {
        const header = node.querySelector('.tree-node-header');
        const expandIcon = header.querySelector('.tree-expand-icon');

        // Click on expand icon - toggle expansion
        expandIcon.addEventListener('click', (e) => {
            e.stopPropagation();
            toggleTableNode(node);
        });

        // Click on rest of header - show details
        header.addEventListener('click', async (e) => {
            if (e.target === expandIcon || expandIcon.contains(e.target)) {
                return; // Already handled by expand icon
            }
            e.stopPropagation();

            // Highlight selected node
            document.querySelectorAll('.tree-node-header').forEach(h => h.classList.remove('selected'));
            header.classList.add('selected');

            // Show table details
            await showTableDetails(node);
        });
    });

    document.querySelectorAll('.tree-node[data-type="column"]').forEach(node => {
        const header = node.querySelector('.tree-node-header');

        // Click on column - show details
        header.addEventListener('click', (e) => {
            e.stopPropagation();

            // Highlight selected node
            document.querySelectorAll('.tree-node-header').forEach(h => h.classList.remove('selected'));
            header.classList.add('selected');

            // Show column details
            showColumnDetails(node);
        });
    });
}

// Toggle connection node (lazy load schema)
async function toggleConnectionNode(node) {
    const isExpanded = node.classList.contains('expanded');

    if (isExpanded) {
        // Collapse
        node.classList.remove('expanded');
    } else {
        // Expand - check if we need to load schema
        const childrenContainer = node.querySelector('.tree-children');

        if (childrenContainer.children.length === 0) {
            // Load schema for this connection
            const connectionId = node.dataset.connectionId;
            await loadConnectionSchema(connectionId, childrenContainer);
        }

        node.classList.add('expanded');
    }
}

// Load schema for a specific connection
async function loadConnectionSchema(connectionId, container) {
    try {
        // Show loading
        container.innerHTML = `<div class="tree-loading">Loading schema...</div>`;

        let response;
        if (connectionId === 'default') {
            // Load default database schema
            response = await fetch(`${API_BASE}/api/schema`, {
                headers: getAuthHeaders()
            });
        } else {
            // Load user connection schema
            response = await fetch(`${API_BASE}/api/connections/${connectionId}/schema`, {
                headers: getAuthHeaders()
            });
        }

        const data = await response.json();

        if (!data.success) {
            throw new Error(data.error || 'Failed to load schema');
        }

        // Build table nodes
        let html = '';
        const schema = data.schema || {};

        for (const [tableName, columns] of Object.entries(schema)) {
            html += buildTableNode(tableName, columns);
        }

        if (html === '') {
            container.innerHTML = `
                <div class="tree-node" data-type="empty">
                    <div class="tree-node-header" style="cursor: default; opacity: 0.6;">
                        <svg class="tree-expand-icon hidden" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="9 18 15 12 9 6"></polyline>
                        </svg>
                        <svg class="tree-node-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color: var(--text-muted);">
                            <circle cx="12" cy="12" r="10"></circle>
                            <line x1="12" y1="8" x2="12" y2="12"></line>
                            <line x1="12" y1="16" x2="12.01" y2="16"></line>
                        </svg>
                        <span class="tree-node-label" style="color: var(--text-muted); font-style: italic;">No tables found (empty database)</span>
                    </div>
                </div>
            `;
        } else {
            container.innerHTML = html;

            // Attach event handlers to new table nodes
            container.querySelectorAll('.tree-node[data-type="table"]').forEach(tableNode => {
                const header = tableNode.querySelector('.tree-node-header');
                header.addEventListener('click', (e) => {
                    e.stopPropagation();
                    toggleTableNode(tableNode);
                });
            });
        }

    } catch (error) {
        console.error('Error loading connection schema:', error);
        container.innerHTML = `
            <div class="tree-node" data-type="error">
                <div class="tree-node-header" style="cursor: default; opacity: 0.8;">
                    <svg class="tree-expand-icon hidden" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="9 18 15 12 9 6"></polyline>
                    </svg>
                    <svg class="tree-node-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color: var(--danger-color);">
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="15" y1="9" x2="9" y2="15"></line>
                        <line x1="9" y1="9" x2="15" y2="15"></line>
                    </svg>
                    <span class="tree-node-label" style="color: var(--danger-color); font-weight: 500;">Connection failed - check credentials</span>
                </div>
            </div>
        `;
    }
}

// Toggle table node
function toggleTableNode(node) {
    node.classList.toggle('expanded');
}

// Refresh connections tree button
document.getElementById('refreshSchemaBtn')?.addEventListener('click', () => {
    loadConnectionsTree();
});

// =============================================================================
// CONNECTION DETAILS PANEL
// =============================================================================

async function showConnectionDetails(node) {
    const connectionId = node.dataset.connectionId;
    const connectionName = node.querySelector('.tree-node-label').textContent;
    const dbType = node.querySelector('.tree-node-badge').textContent;

    const detailsPanel = document.querySelector('.connection-details-panel');

    // Show loading state
    detailsPanel.innerHTML = `
        <div class="details-loading">
            <svg class="spin" width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="12" y1="2" x2="12" y2="6"></line>
                <line x1="12" y1="18" x2="12" y2="22"></line>
                <line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line>
                <line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line>
                <line x1="2" y1="12" x2="6" y2="12"></line>
                <line x1="18" y1="12" x2="22" y2="12"></line>
                <line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line>
                <line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line>
            </svg>
            <p>Loading connection details...</p>
        </div>
    `;

    try {
        let connectionData = null;
        let schema = {};

        // Fetch connection details if it's a user connection
        if (connectionId !== 'default') {
            const response = await fetch(`${API_BASE}/api/connections/${connectionId}`, {
                headers: getAuthHeaders()
            });
            const data = await response.json();
            if (data.success) {
                connectionData = data.connection;
            }
        }

        // Fetch schema to count tables
        let schemaResponse;
        if (connectionId === 'default') {
            schemaResponse = await fetch(`${API_BASE}/api/schema`, {
                headers: getAuthHeaders()
            });
        } else {
            schemaResponse = await fetch(`${API_BASE}/api/connections/${connectionId}/schema`, {
                headers: getAuthHeaders()
            });
        }

        const schemaData = await schemaResponse.json();
        if (schemaData.success) {
            schema = schemaData.schema || {};
        }

        const tableCount = Object.keys(schema).length;
        const columnCount = Object.values(schema).reduce((sum, cols) => sum + cols.length, 0);

        // Display connection details
        detailsPanel.innerHTML = `
            <div class="details-header">
                <div class="details-icon">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <ellipse cx="12" cy="5" rx="9" ry="3"></ellipse>
                        <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path>
                        <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path>
                    </svg>
                </div>
                <h3>${connectionName}</h3>
                <span class="details-type">${dbType}</span>
            </div>

            <div class="details-stats">
                <div class="stat-card">
                    <div class="stat-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M3 3h7v7H3z"></path>
                            <path d="M14 3h7v7h-7z"></path>
                            <path d="M14 14h7v7h-7z"></path>
                            <path d="M3 14h7v7H3z"></path>
                        </svg>
                    </div>
                    <div class="stat-info">
                        <div class="stat-value">${tableCount}</div>
                        <div class="stat-label">Tables</div>
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path>
                            <polyline points="13 2 13 9 20 9"></polyline>
                        </svg>
                    </div>
                    <div class="stat-info">
                        <div class="stat-value">${columnCount}</div>
                        <div class="stat-label">Columns</div>
                    </div>
                </div>
            </div>

            ${connectionData ? `
            <div class="details-section">
                <h4>Connection Information</h4>
                <div class="details-grid">
                    <div class="detail-row">
                        <span class="detail-label">Host:</span>
                        <span class="detail-value">${connectionData.host || 'localhost'}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Port:</span>
                        <span class="detail-value">${connectionData.port || 'N/A'}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Database:</span>
                        <span class="detail-value">${connectionData.database_name || 'N/A'}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Username:</span>
                        <span class="detail-value">${connectionData.username || 'N/A'}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Status:</span>
                        <span class="detail-value">
                            <span class="status-badge ${connectionData.is_active ? 'active' : 'inactive'}">
                                ${connectionData.is_active ? 'Active' : 'Inactive'}
                            </span>
                        </span>
                    </div>
                    ${connectionData.last_tested ? `
                    <div class="detail-row">
                        <span class="detail-label">Last Tested:</span>
                        <span class="detail-value">${formatTime(connectionData.last_tested)}</span>
                    </div>
                    ` : ''}
                </div>
            </div>
            ` : ''}

            <div class="details-actions">
                ${connectionId !== 'default' ? `
                    <button class="btn-primary" onclick='editConnectionFromDetails(${JSON.stringify(connectionData)})'>
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M12 20h9"></path>
                            <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path>
                        </svg>
                        Edit Connection
                    </button>
                    <button class="btn-secondary-sm" onclick="testConnection(${connectionId})">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="20 6 9 17 4 12"></polyline>
                        </svg>
                        Test Connection
                    </button>
                ` : `
                    <button class="btn-secondary-sm" onclick="loadConnectionsTree()">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="23 4 23 10 17 10"></polyline>
                            <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path>
                        </svg>
                        Refresh Schema
                    </button>
                `}
            </div>
        `;
    } catch (error) {
        console.error('Error loading connection details:', error);
        detailsPanel.innerHTML = `
            <div class="details-error">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="15" y1="9" x2="9" y2="15"></line>
                    <line x1="9" y1="9" x2="15" y2="15"></line>
                </svg>
                <p>Failed to load connection details</p>
                <small>${error.message}</small>
            </div>
        `;
    }
}

async function showTableDetails(node) {
    const tableName = node.dataset.table;
    const connectionNode = node.closest('.tree-node[data-type="connection"]');
    const connectionId = connectionNode.dataset.connectionId;
    const connectionName = connectionNode.querySelector('.tree-node-label').textContent;

    const detailsPanel = document.querySelector('.connection-details-panel');

    // Show loading state
    detailsPanel.innerHTML = `
        <div class="details-loading">
            <svg class="spin" width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="12" y1="2" x2="12" y2="6"></line>
                <line x1="12" y1="18" x2="12" y2="22"></line>
                <line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line>
                <line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line>
                <line x1="2" y1="12" x2="6" y2="12"></line>
                <line x1="18" y1="12" x2="22" y2="12"></line>
                <line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line>
                <line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line>
            </svg>
            <p>Loading table details...</p>
        </div>
    `;

    try {
        // Get columns from tree
        const columns = Array.from(node.querySelectorAll('.tree-node[data-type="column"]')).map(col => {
            const name = col.dataset.column;
            const type = col.querySelector('.tree-column-type').textContent;
            return { name, type };
        });

        // Fetch row count
        let rowCount = '?';
        try {
            const countQuery = `SELECT COUNT(*) as count FROM ${tableName}`;
            const requestBody = { query: countQuery };
            if (connectionId !== 'default') {
                requestBody.connection_id = parseInt(connectionId);
            }

            const response = await fetch(`${API_BASE}/api/query`, {
                method: 'POST',
                headers: getAuthHeaders(),
                body: JSON.stringify(requestBody)
            });

            const data = await response.json();
            if (data.success && data.results && data.results.length > 0) {
                rowCount = data.results[0].count || data.results[0].COUNT || 0;
            }
        } catch (e) {
            console.error('Error fetching row count:', e);
        }

        // Display table details
        detailsPanel.innerHTML = `
            <div class="details-header">
                <div class="details-icon">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M3 3h7v7H3z"></path>
                        <path d="M14 3h7v7h-7z"></path>
                        <path d="M14 14h7v7h-7z"></path>
                        <path d="M3 14h7v7H3z"></path>
                    </svg>
                </div>
                <h3>${tableName}</h3>
                <span class="details-type">Table</span>
            </div>

            <div class="details-breadcrumb">
                <span>${connectionName}</span>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="9 18 15 12 9 6"></polyline>
                </svg>
                <span>${tableName}</span>
            </div>

            <div class="details-stats">
                <div class="stat-card">
                    <div class="stat-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <line x1="8" y1="6" x2="21" y2="6"></line>
                            <line x1="8" y1="12" x2="21" y2="12"></line>
                            <line x1="8" y1="18" x2="21" y2="18"></line>
                            <line x1="3" y1="6" x2="3.01" y2="6"></line>
                            <line x1="3" y1="12" x2="3.01" y2="12"></line>
                            <line x1="3" y1="18" x2="3.01" y2="18"></line>
                        </svg>
                    </div>
                    <div class="stat-info">
                        <div class="stat-value">${rowCount.toLocaleString()}</div>
                        <div class="stat-label">Rows</div>
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path>
                            <polyline points="13 2 13 9 20 9"></polyline>
                        </svg>
                    </div>
                    <div class="stat-info">
                        <div class="stat-value">${columns.length}</div>
                        <div class="stat-label">Columns</div>
                    </div>
                </div>
            </div>

            <div class="details-section">
                <h4>Columns (${columns.length})</h4>
                <div class="columns-list">
                    ${columns.map((col, idx) => `
                        <div class="column-item">
                            <div class="column-index">${idx + 1}</div>
                            <div class="column-info">
                                <div class="column-name">${col.name}</div>
                                <div class="column-type">${col.type}</div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>

            <div class="details-actions">
                <button class="btn-primary" onclick='queryTable("${tableName}", ${connectionId !== "default" ? connectionId : "null"})'>
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polygon points="5 3 19 12 5 21 5 3"></polygon>
                    </svg>
                    Query Table
                </button>
                <button class="btn-secondary-sm" onclick='previewTableData("${tableName}", ${connectionId !== "default" ? connectionId : "null"})'>
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                        <circle cx="12" cy="12" r="3"></circle>
                    </svg>
                    Preview Data
                </button>
            </div>
        `;
    } catch (error) {
        console.error('Error loading table details:', error);
        detailsPanel.innerHTML = `
            <div class="details-error">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="15" y1="9" x2="9" y2="15"></line>
                    <line x1="9" y1="9" x2="15" y2="15"></line>
                </svg>
                <p>Failed to load table details</p>
                <small>${error.message}</small>
            </div>
        `;
    }
}

function showColumnDetails(node) {
    const columnName = node.dataset.column;
    const columnType = node.querySelector('.tree-column-type').textContent;

    const tableNode = node.closest('.tree-node[data-type="table"]');
    const tableName = tableNode.dataset.table;

    const connectionNode = node.closest('.tree-node[data-type="connection"]');
    const connectionName = connectionNode.querySelector('.tree-node-label').textContent;

    const detailsPanel = document.querySelector('.connection-details-panel');

    detailsPanel.innerHTML = `
        <div class="details-header">
            <div class="details-icon">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path>
                    <polyline points="13 2 13 9 20 9"></polyline>
                </svg>
            </div>
            <h3>${columnName}</h3>
            <span class="details-type">Column</span>
        </div>

        <div class="details-breadcrumb">
            <span>${connectionName}</span>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="9 18 15 12 9 6"></polyline>
            </svg>
            <span>${tableName}</span>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="9 18 15 12 9 6"></polyline>
            </svg>
            <span>${columnName}</span>
        </div>

        <div class="details-section">
            <h4>Column Information</h4>
            <div class="details-grid">
                <div class="detail-row">
                    <span class="detail-label">Column Name:</span>
                    <span class="detail-value"><code>${columnName}</code></span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Data Type:</span>
                    <span class="detail-value"><code>${columnType}</code></span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Table:</span>
                    <span class="detail-value">${tableName}</span>
                </div>
            </div>
        </div>

        <div class="details-section">
            <h4>Sample Queries</h4>
            <div class="sample-queries">
                <div class="sample-query">
                    <div class="sample-query-title">Select this column</div>
                    <code>SELECT ${columnName} FROM ${tableName};</code>
                </div>
                <div class="sample-query">
                    <div class="sample-query-title">Filter by this column</div>
                    <code>SELECT * FROM ${tableName} WHERE ${columnName} = 'value';</code>
                </div>
                <div class="sample-query">
                    <div class="sample-query-title">Count unique values</div>
                    <code>SELECT COUNT(DISTINCT ${columnName}) FROM ${tableName};</code>
                </div>
            </div>
        </div>
    `;
}

// Helper functions for detail actions
function editConnectionFromDetails(connectionData) {
    // Open the connection modal
    openConnectionModal();

    // Wait for modal to load, then trigger edit
    setTimeout(() => {
        editConnection(connectionData);
    }, 100);
}

function queryTable(tableName, connectionId) {
    // Switch to Home section (Query Builder)
    switchSection('home');

    // Update active nav item
    document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
    document.querySelector('.nav-item[data-section="home"]').classList.add('active');

    // Set the query
    const query = `SELECT * FROM ${tableName} LIMIT 100`;
    document.getElementById('queryInput').value = query;

    // Set connection if specified
    if (connectionId) {
        document.getElementById('connectionSelect').value = connectionId;
        currentConnection = connectionId;
    }

    // Focus on query input
    document.getElementById('queryInput').focus();
}

function previewTableData(tableName, connectionId) {
    queryTable(tableName, connectionId);

    // Auto-execute after a short delay
    setTimeout(() => {
        executeQuery();
    }, 500);
}

// ============================================================================
// DATA VISUALIZATION
// ============================================================================

let currentChart = null;
let currentResults = null;

// Visualization state
const vizState = {
    chartType: 'bar',
    colorScheme: 'modern',
    dataLimit: 20,
    labelColumn: 'auto',
    valueColumn: 'auto',
    showGrid: true,
    showLegend: true,
    animate: true,
    showValues: false,
    customTitle: ''
};

// Color schemes
const colorSchemes = {
    modern: [
        'rgba(99, 102, 241, 0.7)',
        'rgba(139, 92, 246, 0.7)',
        'rgba(236, 72, 153, 0.7)',
        'rgba(16, 185, 129, 0.7)',
        'rgba(245, 158, 11, 0.7)',
        'rgba(239, 68, 68, 0.7)',
        'rgba(14, 165, 233, 0.7)',
        'rgba(234, 179, 8, 0.7)'
    ],
    ocean: [
        'rgba(14, 165, 233, 0.7)',
        'rgba(6, 182, 212, 0.7)',
        'rgba(16, 185, 129, 0.7)',
        'rgba(34, 197, 94, 0.7)',
        'rgba(59, 130, 246, 0.7)',
        'rgba(99, 102, 241, 0.7)',
        'rgba(139, 92, 246, 0.7)',
        'rgba(168, 85, 247, 0.7)'
    ],
    sunset: [
        'rgba(245, 158, 11, 0.7)',
        'rgba(239, 68, 68, 0.7)',
        'rgba(236, 72, 153, 0.7)',
        'rgba(251, 146, 60, 0.7)',
        'rgba(248, 113, 113, 0.7)',
        'rgba(252, 165, 165, 0.7)',
        'rgba(251, 207, 232, 0.7)',
        'rgba(254, 215, 170, 0.7)'
    ],
    forest: [
        'rgba(34, 197, 94, 0.7)',
        'rgba(132, 204, 22, 0.7)',
        'rgba(234, 179, 8, 0.7)',
        'rgba(16, 185, 129, 0.7)',
        'rgba(20, 184, 166, 0.7)',
        'rgba(6, 182, 212, 0.7)',
        'rgba(14, 165, 233, 0.7)',
        'rgba(99, 102, 241, 0.7)'
    ]
};

// Initialize visualization controls
function initializeVizControls() {
    // Chart type buttons
    document.querySelectorAll('.viz-chart-type-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.viz-chart-type-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            vizState.chartType = btn.dataset.chartType;
        });
    });

    // Color scheme buttons
    document.querySelectorAll('.viz-color-scheme').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.viz-color-scheme').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            vizState.colorScheme = btn.dataset.scheme;
        });
    });

    // Data limit slider
    const dataLimitSlider = document.getElementById('vizDataLimit');
    const dataLimitValue = document.getElementById('vizDataLimitValue');
    if (dataLimitSlider && dataLimitValue) {
        dataLimitSlider.addEventListener('input', (e) => {
            vizState.dataLimit = parseInt(e.target.value);
            dataLimitValue.textContent = `${vizState.dataLimit} rows`;
        });
    }

    // Column selects
    const labelColumnSelect = document.getElementById('vizLabelColumn');
    const valueColumnSelect = document.getElementById('vizValueColumn');
    if (labelColumnSelect) {
        labelColumnSelect.addEventListener('change', (e) => {
            vizState.labelColumn = e.target.value;
        });
    }
    if (valueColumnSelect) {
        valueColumnSelect.addEventListener('change', (e) => {
            vizState.valueColumn = e.target.value;
        });
    }

    // Chart options checkboxes
    const showGridCheck = document.getElementById('vizShowGrid');
    const showLegendCheck = document.getElementById('vizShowLegend');
    const animateCheck = document.getElementById('vizAnimate');
    const showValuesCheck = document.getElementById('vizShowValues');

    if (showGridCheck) showGridCheck.addEventListener('change', (e) => vizState.showGrid = e.target.checked);
    if (showLegendCheck) showLegendCheck.addEventListener('change', (e) => vizState.showLegend = e.target.checked);
    if (animateCheck) animateCheck.addEventListener('change', (e) => vizState.animate = e.target.checked);
    if (showValuesCheck) showValuesCheck.addEventListener('change', (e) => vizState.showValues = e.target.checked);

    // Chart title input
    const titleInput = document.getElementById('vizChartTitle');
    if (titleInput) {
        titleInput.addEventListener('input', (e) => {
            vizState.customTitle = e.target.value;
        });
    }

    // Apply settings button
    const applyBtn = document.getElementById('vizApplySettings');
    if (applyBtn) {
        applyBtn.addEventListener('click', () => {
            updateChart();
        });
    }

    // Export buttons
    const exportPNGBtn = document.getElementById('vizExportPNG');
    const exportCSVBtn = document.getElementById('vizExportCSV');
    if (exportPNGBtn) exportPNGBtn.addEventListener('click', exportChartAsPNG);
    if (exportCSVBtn) exportCSVBtn.addEventListener('click', exportDataAsCSV);

    // Toggle table button
    const toggleTableBtn = document.getElementById('vizToggleTable');
    if (toggleTableBtn) toggleTableBtn.addEventListener('click', toggleDataTable);
}

// Show visualization
function showVisualization(chartType) {
    if (!currentResults || currentResults.length === 0) {
        showNotification('No data to visualize. Please execute a query first.', 'error');
        return;
    }

    // Set initial chart type
    vizState.chartType = chartType;

    // Get viz modal
    const vizModal = document.getElementById('vizModal');
    if (!vizModal) {
        console.error('[Viz] Visualization modal not found');
        return;
    }

    // Show visualization modal
    vizModal.style.display = 'flex';
    document.body.style.overflow = 'hidden';

    // Populate column selectors
    populateColumnSelectors();

    // Update active chart type button
    document.querySelectorAll('.viz-chart-type-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.chartType === chartType);
    });

    // Create chart
    setTimeout(() => {
        updateChart();
        showNotification(`Visualization opened!`, 'success');
    }, 100);
}

// Populate column selectors with data columns
function populateColumnSelectors() {
    if (!currentResults || currentResults.length === 0) return;

    const columns = Object.keys(currentResults[0]);
    const labelSelect = document.getElementById('vizLabelColumn');
    const valueSelect = document.getElementById('vizValueColumn');

    if (labelSelect) {
        labelSelect.innerHTML = '<option value="auto">Auto-detect</option>';
        columns.forEach(col => {
            const option = document.createElement('option');
            option.value = col;
            option.textContent = col;
            labelSelect.appendChild(option);
        });
    }

    if (valueSelect) {
        valueSelect.innerHTML = '<option value="auto">Auto-detect</option>';
        columns.forEach(col => {
            const option = document.createElement('option');
            option.value = col;
            option.textContent = col;
            valueSelect.appendChild(option);
        });
    }
}

// Update chart with current settings
function updateChart() {
    if (!currentResults || currentResults.length === 0) return;

    // Destroy previous chart
    if (currentChart) {
        currentChart.destroy();
    }

    // Prepare chart data
    const chartData = prepareChartData();

    // Create new chart
    const ctx = document.getElementById('dashboardChart');
    if (!ctx) {
        console.error('[Viz] Chart canvas not found');
        return;
    }

    try {
        currentChart = new Chart(ctx.getContext('2d'), chartData);
    } catch (error) {
        console.error('[Viz] Error creating chart:', error);
        showNotification('Error creating chart: ' + error.message, 'error');
    }
}

// Prepare chart data with advanced options
function prepareChartData() {
    // Get columns
    const columns = Object.keys(currentResults[0]);
    const numericCols = columns.filter(col => typeof currentResults[0][col] === 'number');

    // Determine label and value columns
    let labelCol, valueCol;

    if (vizState.labelColumn === 'auto') {
        labelCol = columns[0];
    } else {
        labelCol = vizState.labelColumn;
    }

    if (vizState.valueColumn === 'auto') {
        valueCol = numericCols[0] || columns[1];
    } else {
        valueCol = vizState.valueColumn;
    }

    // Get data with limit
    const limitedResults = currentResults.slice(0, vizState.dataLimit);
    const labels = limitedResults.map(row => String(row[labelCol]));
    const data = limitedResults.map(row => {
        const val = row[valueCol];
        return typeof val === 'number' ? val : 0;
    });

    // Get color scheme
    const colors = colorSchemes[vizState.colorScheme];
    const borderColors = colors.map(c => c.replace('0.7', '1'));

    // Determine chart type (handle special cases)
    let actualChartType = vizState.chartType;
    if (vizState.chartType === 'horizontalBar') {
        actualChartType = 'bar';
    } else if (vizState.chartType === 'area') {
        actualChartType = 'line';
    }

    // Build dataset config
    const datasetConfig = {
        label: valueCol,
        data: data,
        borderWidth: 2
    };

    // Chart type specific configs
    const isPieType = ['pie', 'doughnut', 'radar'].includes(vizState.chartType);

    if (isPieType) {
        datasetConfig.backgroundColor = colors;
        datasetConfig.borderColor = borderColors;
    } else if (vizState.chartType === 'area') {
        datasetConfig.backgroundColor = colors[0].replace('0.7', '0.3');
        datasetConfig.borderColor = borderColors[0];
        datasetConfig.fill = true;
        datasetConfig.tension = 0.4;
    } else if (vizState.chartType === 'scatter') {
        datasetConfig.backgroundColor = borderColors[0];
        datasetConfig.borderColor = borderColors[0];
        datasetConfig.pointRadius = 6;
        datasetConfig.pointHoverRadius = 8;
    } else {
        datasetConfig.backgroundColor = colors[0];
        datasetConfig.borderColor = borderColors[0];
        if (vizState.chartType === 'line') {
            datasetConfig.tension = 0.4;
        }
    }

    // Build chart config
    const chartConfig = {
        type: actualChartType,
        data: {
            labels: labels,
            datasets: [datasetConfig]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: vizState.chartType === 'horizontalBar' ? 'y' : 'x',
            animation: {
                duration: vizState.animate ? 750 : 0
            },
            plugins: {
                legend: {
                    display: vizState.showLegend && (isPieType || vizState.chartType === 'scatter'),
                    position: isPieType ? 'right' : 'top',
                    labels: {
                        color: '#e5e7eb',
                        font: { size: 12 },
                        padding: 15
                    }
                },
                title: {
                    display: !!vizState.customTitle || true,
                    text: vizState.customTitle || `${valueCol} by ${labelCol}`,
                    color: '#f3f4f6',
                    font: {
                        size: 18,
                        weight: 'bold'
                    },
                    padding: 20
                },
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#f3f4f6',
                    bodyColor: '#e5e7eb',
                    borderColor: '#6366f1',
                    borderWidth: 1,
                    padding: 12,
                    titleFont: { size: 14, weight: 'bold' },
                    bodyFont: { size: 13 }
                }
            }
        }
    };

    // Add scales for non-pie charts
    if (!isPieType) {
        const axisConfig = {
            ticks: {
                color: '#9ca3af',
                font: { size: 11 }
            },
            grid: {
                color: vizState.showGrid ? 'rgba(156, 163, 175, 0.1)' : 'rgba(0, 0, 0, 0)',
                borderColor: 'rgba(156, 163, 175, 0.2)'
            }
        };

        if (vizState.chartType === 'horizontalBar') {
            chartConfig.options.scales = {
                x: { ...axisConfig, beginAtZero: true },
                y: axisConfig
            };
        } else {
            chartConfig.options.scales = {
                y: { ...axisConfig, beginAtZero: true },
                x: axisConfig
            };
        }
    }

    return chartConfig;
}

// Export chart as PNG
function exportChartAsPNG() {
    if (!currentChart) {
        showNotification('No chart to export', 'error');
        return;
    }

    try {
        const canvas = document.getElementById('dashboardChart');
        const url = canvas.toDataURL('image/png');
        const link = document.createElement('a');
        link.download = `chart_${Date.now()}.png`;
        link.href = url;
        link.click();
        showNotification('Chart exported as PNG', 'success');
    } catch (error) {
        showNotification('Error exporting chart: ' + error.message, 'error');
    }
}

// Export data as CSV
function exportDataAsCSV() {
    if (!currentResults || currentResults.length === 0) {
        showNotification('No data to export', 'error');
        return;
    }

    try {
        const limitedResults = currentResults.slice(0, vizState.dataLimit);
        const columns = Object.keys(limitedResults[0]);

        // Create CSV content
        let csvContent = columns.join(',') + '\n';
        limitedResults.forEach(row => {
            const values = columns.map(col => {
                const val = row[col];
                // Escape quotes and wrap in quotes if contains comma
                if (typeof val === 'string' && (val.includes(',') || val.includes('"'))) {
                    return `"${val.replace(/"/g, '""')}"`;
                }
                return val;
            });
            csvContent += values.join(',') + '\n';
        });

        // Download CSV
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.download = `data_${Date.now()}.csv`;
        link.href = url;
        link.click();
        URL.revokeObjectURL(url);

        showNotification('Data exported as CSV', 'success');
    } catch (error) {
        showNotification('Error exporting data: ' + error.message, 'error');
    }
}

// Toggle data table view
function toggleDataTable() {
    const chartContainer = document.getElementById('chartContainer');
    const dataTable = document.getElementById('vizDataTable');
    const toggleBtn = document.getElementById('vizToggleTable');

    if (!dataTable || !chartContainer) return;

    if (dataTable.style.display === 'none' || !dataTable.style.display) {
        // Show table, hide chart
        chartContainer.style.display = 'none';
        dataTable.style.display = 'block';
        toggleBtn.textContent = '📊 Chart';

        // Populate table
        populateDataTable();
    } else {
        // Show chart, hide table
        chartContainer.style.display = 'flex';
        dataTable.style.display = 'none';
        toggleBtn.innerHTML = `
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="3" width="18" height="18" rx="2"></rect>
                <line x1="3" y1="9" x2="21" y2="9"></line>
                <line x1="3" y1="15" x2="21" y2="15"></line>
                <line x1="9" y1="9" x2="9" y2="21"></line>
            </svg>
            Table
        `;
    }
}

// Populate data table
function populateDataTable() {
    if (!currentResults || currentResults.length === 0) return;

    const limitedResults = currentResults.slice(0, vizState.dataLimit);
    const columns = Object.keys(limitedResults[0]);

    const tableHead = document.getElementById('vizTableHead');
    const tableBody = document.getElementById('vizTableBody');

    if (!tableHead || !tableBody) return;

    // Clear existing content
    tableHead.innerHTML = '';
    tableBody.innerHTML = '';

    // Create header row
    const headerRow = document.createElement('tr');
    columns.forEach(col => {
        const th = document.createElement('th');
        th.textContent = col;
        headerRow.appendChild(th);
    });
    tableHead.appendChild(headerRow);

    // Create data rows
    limitedResults.forEach(row => {
        const tr = document.createElement('tr');
        columns.forEach(col => {
            const td = document.createElement('td');
            td.textContent = row[col];
            tr.appendChild(td);
        });
        tableBody.appendChild(tr);
    });
}

// Close visualization
function closeVisualization() {
    const vizModal = document.getElementById('vizModal');
    if (vizModal) {
        vizModal.style.display = 'none';
        document.body.style.overflow = ''; // Restore scrolling
    }

    // Reset data table if open
    const chartContainer = document.getElementById('chartContainer');
    const dataTable = document.getElementById('vizDataTable');
    if (chartContainer) chartContainer.style.display = 'flex';
    if (dataTable) dataTable.style.display = 'none';

    if (currentChart) {
        currentChart.destroy();
        currentChart = null;
    }
}

// ============================================================================
// DATABASE SCHEMA EXPLORER
// ============================================================================

let currentSchemaData = null;

// Load database schema for selected connection
async function loadDatabaseSchema(connectionId) {
    const schemaExplorer = document.getElementById('schemaExplorer');
    const schemaPlaceholder = document.getElementById('schemaPlaceholder');
    const schemaTablesList = document.getElementById('schemaTablesList');

    if (!schemaExplorer || !schemaTablesList) return;

    // Show explorer, hide placeholder
    schemaPlaceholder.style.display = 'none';
    schemaExplorer.style.display = 'flex';

    // Show loading state
    schemaTablesList.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <p>Loading database schema...</p>
        </div>
    `;

    try {
        // Fetch schema from backend
        const response = await fetch(`${API_BASE}/api/connections/${connectionId || 'default'}/schema`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success && data.tables) {
            currentSchemaData = data.tables;
            renderSchemaExplorer(data.tables, data.database_name);
        } else {
            throw new Error(data.error || 'Failed to load schema');
        }
    } catch (error) {
        console.error('Error loading schema:', error);
        schemaTablesList.innerHTML = `
            <div class="empty-state">
                <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="8" x2="12" y2="12"></line>
                    <line x1="12" y1="16" x2="12.01" y2="16"></line>
                </svg>
                <p>Failed to load database schema</p>
                <p style="font-size: 12px; color: var(--text-tertiary);">${error.message}</p>
            </div>
        `;
    }
}

// Render schema explorer with tables
function renderSchemaExplorer(tables, databaseName) {
    const schemaTablesList = document.getElementById('schemaTablesList');
    const schemaConnectionName = document.getElementById('schemaConnectionName');
    const schemaTableCount = document.getElementById('schemaTableCount');

    if (!schemaTablesList) return;

    // Update header
    if (schemaConnectionName) {
        schemaConnectionName.textContent = databaseName || 'Database Schema';
    }
    if (schemaTableCount) {
        schemaTableCount.textContent = `${tables.length} ${tables.length === 1 ? 'table' : 'tables'}`;
    }

    // Check if no tables
    if (tables.length === 0) {
        schemaTablesList.innerHTML = `
            <div class="empty-state">
                <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                    <line x1="9" y1="9" x2="15" y2="9"></line>
                    <line x1="9" y1="15" x2="15" y2="15"></line>
                </svg>
                <p>No tables found in this database</p>
            </div>
        `;
        return;
    }

    // Render table cards
    schemaTablesList.innerHTML = tables.map((table, index) => `
        <div class="table-card" data-table-name="${table.name}">
            <div class="table-card-header" onclick="toggleTableCard(this)">
                <div class="table-card-header-left">
                    <div class="table-icon">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <rect x="3" y="3" width="7" height="7"></rect>
                            <rect x="14" y="3" width="7" height="7"></rect>
                            <rect x="14" y="14" width="7" height="7"></rect>
                            <rect x="3" y="14" width="7" height="7"></rect>
                        </svg>
                    </div>
                    <div class="table-info">
                        <h4>${table.name}</h4>
                        <div class="table-meta">
                            <div class="table-meta-item">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <rect x="2" y="7" width="20" height="14" rx="2"></rect>
                                    <path d="M16 21V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v16"></path>
                                </svg>
                                <span>${table.columns ? table.columns.length : 0} columns</span>
                            </div>
                            ${table.row_count !== undefined ? `
                            <div class="table-meta-item">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2"></path>
                                    <circle cx="9" cy="7" r="4"></circle>
                                    <path d="M23 21v-2a4 4 0 00-3-3.87M16 3.13a4 4 0 010 7.75"></path>
                                </svg>
                                <span>${table.row_count} rows</span>
                            </div>
                            ` : ''}
                        </div>
                    </div>
                </div>
                <div class="table-card-header-right">
                    <div class="table-actions" onclick="event.stopPropagation()">
                        <button class="table-action-btn" onclick="quickQuery('${table.name}', 'select')" title="SELECT * FROM ${table.name}">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <polyline points="9 11 12 14 22 4"></polyline>
                                <path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11"></path>
                            </svg>
                            SELECT
                        </button>
                        <button class="table-action-btn" onclick="quickQuery('${table.name}', 'count')" title="COUNT rows">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <line x1="10" y1="14" x2="21" y2="3"></line>
                                <circle cx="12" cy="12" r="10"></circle>
                            </svg>
                            COUNT
                        </button>
                        <button class="table-action-btn" onclick="quickQuery('${table.name}', 'describe')" title="Describe table">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <circle cx="12" cy="12" r="10"></circle>
                                <path d="M12 16v-4M12 8h.01"></path>
                            </svg>
                            INFO
                        </button>
                    </div>
                    <svg class="table-expand-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="6 9 12 15 18 9"></polyline>
                    </svg>
                </div>
            </div>
            <div class="table-card-body">
                <div class="columns-list">
                    ${table.columns ? table.columns.map(col => `
                        <div class="column-item">
                            <div class="column-info">
                                <div class="column-icon">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                        ${getColumnIcon(col.type)}
                                    </svg>
                                </div>
                                <div class="column-details">
                                    <h5>${col.name}</h5>
                                    <div class="column-type">${col.type}</div>
                                </div>
                            </div>
                            <div class="column-badges">
                                ${col.primary_key ? '<span class="column-badge primary-key">PK</span>' : ''}
                                ${col.nullable ? '<span class="column-badge nullable">NULL</span>' : ''}
                                ${col.unique ? '<span class="column-badge unique">UNIQUE</span>' : ''}
                            </div>
                        </div>
                    `).join('') : '<p style="color: var(--text-secondary); margin: 0;">No column information available</p>'}
                </div>
            </div>
        </div>
    `).join('');
}

// Get icon for column type
function getColumnIcon(type) {
    const typeStr = String(type).toLowerCase();

    if (typeStr.includes('int') || typeStr.includes('number') || typeStr.includes('decimal') || typeStr.includes('float')) {
        return '<circle cx="9" cy="12" r="1"></circle><circle cx="12" cy="12" r="1"></circle><circle cx="15" cy="12" r="1"></circle><rect x="5" y="6" width="14" height="12" rx="2"></rect>';
    } else if (typeStr.includes('char') || typeStr.includes('text') || typeStr.includes('varchar')) {
        return '<path d="M4 7V4h16v3M9 20h6M12 4v16"></path>';
    } else if (typeStr.includes('date') || typeStr.includes('time')) {
        return '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line>';
    } else if (typeStr.includes('bool')) {
        return '<polyline points="20 6 9 17 4 12"></polyline>';
    } else {
        return '<rect x="3" y="3" width="18" height="18" rx="2"></rect>';
    }
}

// Toggle table card expansion
function toggleTableCard(headerElement) {
    const tableCard = headerElement.closest('.table-card');
    tableCard.classList.toggle('expanded');
}

// Quick query actions
function quickQuery(tableName, action) {
    let query = '';

    switch (action) {
        case 'select':
            query = `SELECT * FROM ${tableName} LIMIT 100`;
            break;
        case 'count':
            query = `SELECT COUNT(*) as row_count FROM ${tableName}`;
            break;
        case 'describe':
            query = `PRAGMA table_info(${tableName})`;
            break;
        default:
            return;
    }

    // Set query in input and switch to home section
    const queryInput = document.getElementById('queryInput');
    if (queryInput) {
        queryInput.value = query;
    }

    // Switch to SQL mode if needed
    if (queryMode !== 'sql') {
        switchQueryMode('sql');
    }

    // Switch to home section
    switchSection('home');

    // Execute the query
    setTimeout(() => {
        executeQuery();
    }, 300);

    showNotification(`Executing: ${action.toUpperCase()} on ${tableName}`, 'info');
}

// Search schema tables and columns
function searchSchema() {
    const searchInput = document.getElementById('schemaSearchInput');
    if (!searchInput || !currentSchemaData) return;

    const searchTerm = searchInput.value.toLowerCase().trim();

    // If empty, show all tables
    if (!searchTerm) {
        document.querySelectorAll('.table-card').forEach(card => {
            card.style.display = 'block';
        });
        return;
    }

    // Filter tables
    document.querySelectorAll('.table-card').forEach(card => {
        const tableName = card.dataset.tableName.toLowerCase();
        const columnNames = Array.from(card.querySelectorAll('.column-details h5'))
            .map(h5 => h5.textContent.toLowerCase());

        const matchesTable = tableName.includes(searchTerm);
        const matchesColumn = columnNames.some(col => col.includes(searchTerm));

        if (matchesTable || matchesColumn) {
            card.style.display = 'block';

            // If matches column, expand the card
            if (matchesColumn && !matchesTable) {
                card.classList.add('expanded');
            }
        } else {
            card.style.display = 'none';
        }
    });
}

// ============================================================================
// VISUAL QUERY BUILDER
// ============================================================================

// VQB State
const vqbState = {
    selectedColumns: [],
    fromTable: null,
    whereConditions: [],
    orderByColumns: [],
    limit: 100
};

// Load tables into VQB
async function loadVQBTables() {
    const vqbTablesList = document.getElementById('vqbTablesList');
    if (!vqbTablesList) return;

    // Show loading
    vqbTablesList.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <p>Loading tables...</p>
        </div>
    `;

    try {
        const response = await fetch(`${API_BASE}/api/connections/${currentConnection || 'default'}/schema`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success && data.tables) {
            renderVQBTables(data.tables);
        } else {
            throw new Error(data.error || 'Failed to load tables');
        }
    } catch (error) {
        console.error('Error loading VQB tables:', error);
        vqbTablesList.innerHTML = `
            <div class="vqb-empty-state">
                <p>Failed to load tables</p>
            </div>
        `;
    }
}

// Render tables in VQB
function renderVQBTables(tables) {
    const vqbTablesList = document.getElementById('vqbTablesList');
    if (!vqbTablesList || tables.length === 0) {
        vqbTablesList.innerHTML = `
            <div class="vqb-empty-state">
                <p>No tables found</p>
            </div>
        `;
        return;
    }

    vqbTablesList.innerHTML = tables.map(table => `
        <div class="vqb-table-item" data-table="${table.name}">
            <div class="vqb-table-header" onclick="toggleVQBTable(this)">
                <div class="vqb-table-name">
                    <div class="vqb-table-icon">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <rect x="3" y="3" width="7" height="7"></rect>
                            <rect x="14" y="3" width="7" height="7"></rect>
                            <rect x="14" y="14" width="7" height="7"></rect>
                            <rect x="3" y="14" width="7" height="7"></rect>
                        </svg>
                    </div>
                    ${table.name}
                </div>
                <svg class="vqb-table-expand" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="6 9 12 15 18 9"></polyline>
                </svg>
            </div>
            <div class="vqb-columns-list">
                ${table.columns ? table.columns.map(col => `
                    <div class="vqb-column" draggable="true"
                         data-table="${table.name}"
                         data-column="${col.name}"
                         data-type="${col.type}"
                         ondragstart="handleVQBDragStart(event)">
                        <div class="vqb-column-icon">
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                ${getColumnIcon(col.type)}
                            </svg>
                        </div>
                        <span>${col.name}</span>
                        <span class="vqb-column-type">${col.type}</span>
                    </div>
                `).join('') : ''}
            </div>
        </div>
    `).join('');

    // Setup drop zones
    setupVQBDropZones();
}

// Toggle VQB table expansion
function toggleVQBTable(headerElement) {
    const tableItem = headerElement.closest('.vqb-table-item');
    tableItem.classList.toggle('expanded');
}

// Handle drag start
function handleVQBDragStart(event) {
    const table = event.target.dataset.table;
    const column = event.target.dataset.column;
    const type = event.target.dataset.type;

    event.dataTransfer.setData('table', table);
    event.dataTransfer.setData('column', column);
    event.dataTransfer.setData('type', type);
    event.dataTransfer.effectAllowed = 'copy';

    event.target.classList.add('dragging');
}

// Setup drop zones
function setupVQBDropZones() {
    const dropZones = document.querySelectorAll('.vqb-drop-zone');

    dropZones.forEach(zone => {
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('drag-over');
        });

        zone.addEventListener('dragleave', () => {
            zone.classList.remove('drag-over');
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('drag-over');

            const table = e.dataTransfer.getData('table');
            const column = e.dataTransfer.getData('column');
            const type = e.dataTransfer.getData('type');

            const zoneName = zone.dataset.zone;

            handleVQBDrop(zoneName, table, column, type);

            // Remove dragging class
            document.querySelectorAll('.vqb-column.dragging').forEach(el => {
                el.classList.remove('dragging');
            });
        });
    });
}

// Handle drop
function handleVQBDrop(zoneName, table, column, type) {
    switch (zoneName) {
        case 'select':
            addSelectColumn(table, column);
            break;
        case 'where':
            addWhereCondition(table, column, type);
            break;
        case 'orderby':
            addOrderByColumn(table, column);
            break;
    }

    updateVQBSQL();
}

// Add column to SELECT
function addSelectColumn(table, column) {
    const fullColumn = `${table}.${column}`;

    // Check if already added
    if (vqbState.selectedColumns.some(c => c.full === fullColumn)) {
        showNotification('Column already selected', 'warning');
        return;
    }

    vqbState.selectedColumns.push({ table, column, full: fullColumn });

    // Set FROM table if not set
    if (!vqbState.fromTable) {
        vqbState.fromTable = table;
        updateFromDisplay();
    }

    renderSelectColumns();
}

// Render SELECT columns
function renderSelectColumns() {
    const selectZone = document.getElementById('selectDropZone');
    if (!selectZone) return;

    if (vqbState.selectedColumns.length === 0) {
        selectZone.innerHTML = `
            <div class="vqb-placeholder">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="8" x2="12" y2="16"></line>
                    <line x1="8" y1="12" x2="16" y2="12"></line>
                </svg>
                <p>Drag columns here to select them</p>
            </div>
        `;
        return;
    }

    selectZone.innerHTML = vqbState.selectedColumns.map((col, index) => `
        <div class="vqb-column-chip">
            <span class="vqb-chip-table">${col.table}.</span>
            <span>${col.column}</span>
            <div class="vqb-chip-remove" onclick="removeSelectColumn(${index})">
                <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
            </div>
        </div>
    `).join('');
}

// Remove SELECT column
function removeSelectColumn(index) {
    vqbState.selectedColumns.splice(index, 1);
    renderSelectColumns();
    updateVQBSQL();
}

// Update FROM display
function updateFromDisplay() {
    const fromDisplay = document.getElementById('fromDisplay');
    if (!fromDisplay) return;

    if (!vqbState.fromTable) {
        fromDisplay.innerHTML = '<span class="vqb-from-empty">No table selected</span>';
    } else {
        fromDisplay.innerHTML = `
            <div class="vqb-from-table">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <rect x="3" y="3" width="7" height="7"></rect>
                    <rect x="14" y="3" width="7" height="7"></rect>
                    <rect x="14" y="14" width="7" height="7"></rect>
                    <rect x="3" y="14" width="7" height="7"></rect>
                </svg>
                ${vqbState.fromTable}
            </div>
        `;
    }
}

// Add WHERE condition
function addWhereCondition(table, column, type) {
    const condition = {
        table,
        column,
        operator: '=',
        value: ''
    };

    vqbState.whereConditions.push(condition);
    renderWhereConditions();
}

// Render WHERE conditions
function renderWhereConditions() {
    const whereZone = document.getElementById('whereDropZone');
    if (!whereZone) return;

    if (vqbState.whereConditions.length === 0) {
        whereZone.innerHTML = `
            <div class="vqb-placeholder">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <line x1="4" y1="21" x2="4" y2="14"></line>
                    <line x1="4" y1="10" x2="4" y2="3"></line>
                    <line x1="12" y1="21" x2="12" y2="12"></line>
                    <line x1="12" y1="8" x2="12" y2="3"></line>
                    <line x1="20" y1="21" x2="20" y2="16"></line>
                    <line x1="20" y1="12" x2="20" y2="3"></line>
                    <line x1="1" y1="14" x2="7" y2="14"></line>
                    <line x1="9" y1="8" x2="15" y2="8"></line>
                    <line x1="17" y1="16" x2="23" y2="16"></line>
                </svg>
                <p>Drag columns to add conditions</p>
            </div>
        `;
        return;
    }

    whereZone.innerHTML = vqbState.whereConditions.map((cond, index) => `
        <div class="vqb-where-condition">
            <div class="vqb-where-column">${cond.table}.${cond.column}</div>
            <select class="vqb-where-operator" onchange="updateWhereOperator(${index}, this.value)">
                <option value="=" ${cond.operator === '=' ? 'selected' : ''}>=</option>
                <option value="!=" ${cond.operator === '!=' ? 'selected' : ''}>!=</option>
                <option value=">" ${cond.operator === '>' ? 'selected' : ''}>&gt;</option>
                <option value="<" ${cond.operator === '<' ? 'selected' : ''}>&lt;</option>
                <option value=">=" ${cond.operator === '>=' ? 'selected' : ''}>&gt;=</option>
                <option value="<=" ${cond.operator === '<=' ? 'selected' : ''}>&lt;=</option>
                <option value="LIKE" ${cond.operator === 'LIKE' ? 'selected' : ''}>LIKE</option>
            </select>
            <input type="text" class="vqb-where-value" value="${cond.value}"
                   onchange="updateWhereValue(${index}, this.value)"
                   placeholder="value">
            <button class="vqb-where-remove" onclick="removeWhereCondition(${index})">Remove</button>
        </div>
    `).join('');
}

// Update WHERE operator
function updateWhereOperator(index, operator) {
    vqbState.whereConditions[index].operator = operator;
    updateVQBSQL();
}

// Update WHERE value
function updateWhereValue(index, value) {
    vqbState.whereConditions[index].value = value;
    updateVQBSQL();
}

// Remove WHERE condition
function removeWhereCondition(index) {
    vqbState.whereConditions.splice(index, 1);
    renderWhereConditions();
    updateVQBSQL();
}

// Add ORDER BY column
function addOrderByColumn(table, column) {
    const fullColumn = `${table}.${column}`;

    // Check if already added
    if (vqbState.orderByColumns.some(c => c.full === fullColumn)) {
        showNotification('Column already in ORDER BY', 'warning');
        return;
    }

    vqbState.orderByColumns.push({
        table,
        column,
        full: fullColumn,
        direction: 'ASC'
    });

    renderOrderByColumns();
}

// Render ORDER BY columns
function renderOrderByColumns() {
    const orderByZone = document.getElementById('orderByDropZone');
    if (!orderByZone) return;

    if (vqbState.orderByColumns.length === 0) {
        orderByZone.innerHTML = `
            <div class="vqb-placeholder">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <line x1="12" y1="5" x2="12" y2="19"></line>
                    <polyline points="19 12 12 19 5 12"></polyline>
                </svg>
                <p>Drag columns to sort results</p>
            </div>
        `;
        return;
    }

    orderByZone.innerHTML = vqbState.orderByColumns.map((col, index) => `
        <div class="vqb-order-chip">
            <span class="vqb-chip-table">${col.table}.</span>
            <span>${col.column}</span>
            <div class="vqb-order-direction" onclick="toggleOrderDirection(${index})">
                ${col.direction}
            </div>
            <div class="vqb-chip-remove" onclick="removeOrderByColumn(${index})">
                <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
            </div>
        </div>
    `).join('');
}

// Toggle ORDER BY direction
function toggleOrderDirection(index) {
    vqbState.orderByColumns[index].direction =
        vqbState.orderByColumns[index].direction === 'ASC' ? 'DESC' : 'ASC';
    renderOrderByColumns();
    updateVQBSQL();
}

// Remove ORDER BY column
function removeOrderByColumn(index) {
    vqbState.orderByColumns.splice(index, 1);
    renderOrderByColumns();
    updateVQBSQL();
}

// Update generated SQL
function updateVQBSQL() {
    const vqbSqlCode = document.getElementById('vqbSqlCode');
    if (!vqbSqlCode) return;

    const sql = generateVQBSQL();
    vqbSqlCode.textContent = sql;
}

// Generate SQL from VQB state
function generateVQBSQL() {
    if (!vqbState.fromTable) {
        return 'SELECT * FROM table LIMIT 100';
    }

    // SELECT clause
    let selectClause = 'SELECT ';
    if (vqbState.selectedColumns.length === 0) {
        selectClause += '*';
    } else {
        selectClause += vqbState.selectedColumns.map(c => c.full).join(', ');
    }

    // FROM clause
    const fromClause = `FROM ${vqbState.fromTable}`;

    // WHERE clause
    let whereClause = '';
    if (vqbState.whereConditions.length > 0) {
        const conditions = vqbState.whereConditions
            .filter(c => c.value !== '')
            .map(c => {
                const value = c.operator === 'LIKE' ? `'%${c.value}%'` : `'${c.value}'`;
                return `${c.table}.${c.column} ${c.operator} ${value}`;
            });

        if (conditions.length > 0) {
            whereClause = 'WHERE ' + conditions.join(' AND ');
        }
    }

    // ORDER BY clause
    let orderByClause = '';
    if (vqbState.orderByColumns.length > 0) {
        orderByClause = 'ORDER BY ' + vqbState.orderByColumns
            .map(c => `${c.full} ${c.direction}`)
            .join(', ');
    }

    // LIMIT clause
    const limitValue = document.getElementById('limitInput')?.value || vqbState.limit;
    const limitClause = `LIMIT ${limitValue}`;

    // Combine all parts
    const parts = [selectClause, fromClause, whereClause, orderByClause, limitClause].filter(p => p);
    return parts.join('\n');
}

// Execute VQB query
function executeVQBQuery() {
    const sql = generateVQBSQL();

    // Set the SQL in the query input (for history)
    const queryInput = document.getElementById('queryInput');
    if (queryInput) {
        queryInput.value = sql;
    }

    // Execute the query
    executeQuery();
}

// Clear VQB
function clearVQB() {
    vqbState.selectedColumns = [];
    vqbState.fromTable = null;
    vqbState.whereConditions = [];
    vqbState.orderByColumns = [];
    vqbState.limit = 100;

    renderSelectColumns();
    updateFromDisplay();
    renderWhereConditions();
    renderOrderByColumns();
    updateVQBSQL();

    document.getElementById('limitInput').value = 100;

    showNotification('Visual Query Builder cleared', 'success');
}

// Copy VQB SQL
function copyVQBSQL() {
    const sql = generateVQBSQL();
    navigator.clipboard.writeText(sql).then(() => {
        showNotification('SQL copied to clipboard', 'success');
    }).catch(() => {
        showNotification('Failed to copy SQL', 'error');
    });
}

// Initialize VQB event listeners
document.getElementById('executeVQB')?.addEventListener('click', executeVQBQuery);
document.getElementById('clearVQB')?.addEventListener('click', clearVQB);
document.getElementById('copyVQBSql')?.addEventListener('click', copyVQBSQL);
document.getElementById('refreshVQBTables')?.addEventListener('click', loadVQBTables);
document.getElementById('limitInput')?.addEventListener('input', updateVQBSQL);

// ============================================================================
// QUERY TEMPLATES
// ============================================================================

let allTemplates = [];
let currentCategory = 'all';

// Update category tabs based on loaded templates
function updateCategoryTabs(templates) {
    const categoryContainer = document.getElementById('templateCategories');
    if (!categoryContainer) return;

    // Extract unique categories from templates
    const categories = new Set();
    templates.forEach(template => {
        if (template.category) {
            categories.add(template.category);
        }
    });

    // Convert to array and sort
    const categoryArray = Array.from(categories).sort();

    // Category display names and icons
    const categoryInfo = {
        'basic': { name: 'Basic', icon: '📝' },
        'analytics': { name: 'Analytics', icon: '📊' },
        'filters': { name: 'Filters', icon: '🔍' },
        'joins': { name: 'Joins', icon: '🔗' },
        'aggregations': { name: 'Aggregations', icon: '📈' },
        'customers': { name: 'Customers', icon: '👥' },
        'inventory': { name: 'Inventory', icon: '📦' },
        'operations': { name: 'Operations', icon: '⚙️' },
        'finance': { name: 'Finance', icon: '💰' }
    };

    // Build category tabs HTML
    let tabsHTML = '<button class="category-tab active" data-category="all">All</button>';

    categoryArray.forEach(category => {
        const info = categoryInfo[category] || { name: category.charAt(0).toUpperCase() + category.slice(1), icon: '📁' };
        tabsHTML += `<button class="category-tab" data-category="${category}">${info.icon} ${info.name}</button>`;
    });

    // Update the DOM
    categoryContainer.innerHTML = tabsHTML;

    // Re-attach event listeners to new tabs
    categoryContainer.querySelectorAll('.category-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            filterTemplatesByCategory(tab.dataset.category);
        });
    });

    console.log('[DEBUG] Updated category tabs:', categoryArray);
}

// Load query templates on page load
async function loadQueryTemplates() {
    const templatesGrid = document.getElementById('templatesGrid');
    if (!templatesGrid) return;

    try {
        // Show loading state
        templatesGrid.innerHTML = `
            <div class="templates-loading">
                <div class="spinner"></div>
                <p>Loading templates...</p>
            </div>
        `;

        // Determine which API endpoint to use based on current connection
        let apiUrl;
        const connectionSelect = document.getElementById('connectionSelect');
        const selectedConnectionId = connectionSelect ? connectionSelect.value : '';

        if (selectedConnectionId) {
            // Load dynamic templates for selected connection
            apiUrl = `${API_BASE}/api/templates/dynamic?connection_id=${selectedConnectionId}`;
        } else {
            // Load dynamic templates for default database
            apiUrl = `${API_BASE}/api/templates/dynamic`;
        }

        const response = await fetch(apiUrl, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            allTemplates = data.templates || [];

            // Update count badge with connection info
            const templateCount = document.getElementById('templateCount');
            if (templateCount) {
                const dbName = data.connection_name || 'Default Database';
                templateCount.textContent = `${allTemplates.length} templates`;
                templateCount.title = `${allTemplates.length} templates for ${dbName}`;
            }

            // Update templates header to show current database
            const templatesHeader = document.querySelector('.templates-header-left h3');
            if (templatesHeader && data.connection_name) {
                templatesHeader.innerHTML = `Query Templates <small style="font-size: 0.7em; color: #718096; font-weight: normal;">for ${data.connection_name}</small>`;
            }

            // Update category tabs dynamically based on loaded templates
            updateCategoryTabs(allTemplates);

            // Reset to 'all' category
            currentCategory = 'all';

            // Render templates
            renderTemplates(allTemplates);
        } else {
            throw new Error(data.error || 'Failed to load templates');
        }
    } catch (error) {
        console.error('Error loading templates:', error);
        templatesGrid.innerHTML = `
            <div class="templates-empty">
                <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                    <polyline points="14 2 14 8 20 8"></polyline>
                </svg>
                <p>Failed to load templates</p>
            </div>
        `;
    }
}

// Render templates in grid
function renderTemplates(templates) {
    const templatesGrid = document.getElementById('templatesGrid');
    if (!templatesGrid) return;

    if (templates.length === 0) {
        templatesGrid.innerHTML = `
            <div class="templates-empty">
                <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                    <polyline points="14 2 14 8 20 8"></polyline>
                </svg>
                <p>No templates found</p>
            </div>
        `;
        return;
    }

    templatesGrid.innerHTML = templates.map(template => `
        <div class="template-card" onclick="useTemplate('${template.id}')">
            <div class="template-card-header">
                <h4 class="template-name">${template.name}</h4>
                <span class="template-category-badge">${template.category}</span>
            </div>
            <p class="template-description">${template.description}</p>
            <div class="template-natural-query">"${template.natural_query}"</div>
            <div class="template-tags">
                ${template.tags.map(tag => `<span class="template-tag">#${tag}</span>`).join('')}
            </div>
            <div class="template-footer">
                <span class="template-difficulty difficulty-${template.difficulty}">
                    ${getDifficultyIcon(template.difficulty)} ${capitalize(template.difficulty)}
                </span>
                <button class="template-use-btn" onclick="event.stopPropagation(); useTemplate('${template.id}')">
                    Use Template
                </button>
            </div>
        </div>
    `).join('');
}

// Get difficulty icon
function getDifficultyIcon(difficulty) {
    const icons = {
        'beginner': '⭐',
        'intermediate': '⭐⭐',
        'advanced': '⭐⭐⭐'
    };
    return icons[difficulty] || '⭐';
}

// Capitalize first letter
function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

// Use a template
function useTemplate(templateId) {
    const template = allTemplates.find(t => t.id === templateId);
    if (!template) return;

    // Always use SQL template for reliability
    // Switch to SQL mode if not already
    if (queryMode !== 'sql') {
        // Switch to SQL mode
        document.getElementById('sqlModeBtn')?.click();
    }

    // Fill SQL query
    const queryInput = document.getElementById('queryInput');
    if (queryInput) {
        queryInput.value = template.sql_template;
    }

    // Show notification
    showNotification(`Template "${template.name}" loaded! Ready to execute.`, 'success');

    // Scroll to query input
    document.querySelector('.query-input-container')?.scrollIntoView({
        behavior: 'smooth',
        block: 'center'
    });

    // Focus on the input
    if (queryInput) {
        queryInput.focus();
    }
}

// Filter templates by category
function filterTemplatesByCategory(category) {
    currentCategory = category;

    // Update active tab
    document.querySelectorAll('.category-tab').forEach(tab => {
        tab.classList.remove('active');
        if (tab.dataset.category === category) {
            tab.classList.add('active');
        }
    });

    // Filter templates
    let filtered = allTemplates;
    if (category !== 'all') {
        filtered = allTemplates.filter(t => t.category === category);
    }

    // Apply search filter if active
    const searchInput = document.getElementById('templateSearchInput');
    if (searchInput && searchInput.value.trim()) {
        const searchTerm = searchInput.value.toLowerCase();
        filtered = filtered.filter(t =>
            t.name.toLowerCase().includes(searchTerm) ||
            t.description.toLowerCase().includes(searchTerm) ||
            t.natural_query.toLowerCase().includes(searchTerm) ||
            t.tags.some(tag => tag.toLowerCase().includes(searchTerm))
        );
    }

    renderTemplates(filtered);
}

// Search templates
function searchTemplates() {
    const searchInput = document.getElementById('templateSearchInput');
    if (!searchInput) return;

    const searchTerm = searchInput.value.toLowerCase().trim();

    // Start with current category
    let filtered = currentCategory === 'all'
        ? allTemplates
        : allTemplates.filter(t => t.category === currentCategory);

    // Apply search filter
    if (searchTerm) {
        filtered = filtered.filter(t =>
            t.name.toLowerCase().includes(searchTerm) ||
            t.description.toLowerCase().includes(searchTerm) ||
            t.natural_query.toLowerCase().includes(searchTerm) ||
            t.tags.some(tag => tag.toLowerCase().includes(searchTerm))
        );
    }

    renderTemplates(filtered);
}

// Toggle templates section
function toggleTemplatesSection() {
    const templatesBody = document.getElementById('templatesBody');
    const toggleBtn = document.getElementById('toggleTemplates');

    if (templatesBody && toggleBtn) {
        templatesBody.classList.toggle('collapsed');
        toggleBtn.querySelector('svg').style.transform =
            templatesBody.classList.contains('collapsed')
                ? 'rotate(-90deg)'
                : 'rotate(0deg)';
    }
}

// Initialize templates event listeners
document.getElementById('refreshTemplates')?.addEventListener('click', loadQueryTemplates);
document.getElementById('toggleTemplates')?.addEventListener('click', toggleTemplatesSection);
document.getElementById('templateSearchInput')?.addEventListener('input', searchTemplates);

// Note: Category tab event listeners are now set up dynamically in updateCategoryTabs()
// when templates are loaded, as categories depend on the selected database

// Load templates on page load
setTimeout(() => {
    loadQueryTemplates();
}, 1000);


/* ============================================================================
   DASHBOARD BUILDER FUNCTIONALITY
   ============================================================================ */

// Dashboard state management
let currentDashboards = [];
let currentDashboard = null;
let dashboardStats = {
    total_dashboards: 0,
    favorite_count: 0,
    total_widgets: 0,
    total_views: 0
};

// Load dashboards from API
async function loadDashboards() {
    const dashboardsGrid = document.getElementById('dashboardsGrid');
    if (!dashboardsGrid) return;

    try {
        // Show loading overlay if available
        if (typeof showLoading === 'function') {
            showLoading('Loading dashboards...', 'Please wait while we fetch your dashboards');
        } else {
            // Fallback to inline loading state
            dashboardsGrid.innerHTML = `
                <div class="loading-state">
                    <div class="spinner"></div>
                    <p>Loading dashboards...</p>
                </div>
            `;
        }

        // Fetch dashboards
        const response = await fetch(`${API_BASE}/api/dashboards`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        // Hide loading overlay
        if (typeof hideLoading === 'function') {
            hideLoading();
        }

        if (data.success) {
            currentDashboards = data.dashboards || [];
            renderDashboards(currentDashboards);
            await loadDashboardStats();
        } else {
            throw new Error(data.error || 'Failed to load dashboards');
        }
    } catch (error) {
        console.error('Error loading dashboards:', error);

        // Hide loading overlay
        if (typeof hideLoading === 'function') {
            hideLoading();
        }

        // Use new error handler if available
        if (typeof handleError === 'function') {
            handleError(error, 'loading dashboards');
        } else {
            showNotification('Failed to load dashboards', 'error');
        }

        // Show empty state with retry button
        if (typeof showEmptyState === 'function') {
            showEmptyState('#dashboardsGrid', {
                icon: 'database',
                title: 'Failed to load dashboards',
                message: 'There was an error loading your dashboards. Please try again.',
                className: 'empty-state-error',
                actions: [{
                    text: 'Try Again',
                    primary: true,
                    onClick: loadDashboards
                }]
            });
        } else {
            // Fallback to basic error state
            dashboardsGrid.innerHTML = `
                <div class="empty-state">
                    <p style="color: #ef4444;">Failed to load dashboards</p>
                    <button class="btn-secondary-sm" onclick="loadDashboards()">Try Again</button>
                </div>
            `;
        }
    }
}

// Load dashboard statistics
async function loadDashboardStats() {
    try {
        const response = await fetch(`${API_BASE}/api/dashboards/stats`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            dashboardStats = data.stats;
            updateDashboardStats();
        }
    } catch (error) {
        console.error('Error loading dashboard stats:', error);
    }
}

// Update dashboard stats display
function updateDashboardStats() {
    const totalDashboards = document.getElementById('totalDashboardsCount');
    const favoriteDashboards = document.getElementById('favoriteDashboardsCount');
    const totalWidgets = document.getElementById('totalWidgetsCount');
    const totalViews = document.getElementById('totalViewsCount');

    if (totalDashboards) totalDashboards.textContent = dashboardStats.total_dashboards || 0;
    if (favoriteDashboards) favoriteDashboards.textContent = dashboardStats.favorite_count || 0;
    if (totalWidgets) totalWidgets.textContent = dashboardStats.total_widgets || 0;
    if (totalViews) totalViews.textContent = dashboardStats.total_views || 0;
}

// Render dashboards grid
function renderDashboards(dashboards) {
    const dashboardsGrid = document.getElementById('dashboardsGrid');
    const emptyState = document.getElementById('dashboardsEmptyState');

    if (!dashboardsGrid) return;

    if (!dashboards || dashboards.length === 0) {
        // Use new empty state component if available
        if (typeof showEmptyState === 'function') {
            showEmptyState('#dashboardsGrid', {
                icon: 'chart',
                title: 'No dashboards yet',
                message: 'Create your first dashboard to visualize your data with beautiful charts and widgets',
                className: 'empty-state-dashboards',
                actions: [{
                    text: 'Create Dashboard',
                    primary: true,
                    onClick: () => {
                        document.getElementById('createDashboardBtn')?.click();
                    }
                }]
            });
        } else {
            // Fallback to existing empty state
            dashboardsGrid.style.display = 'none';
            if (emptyState) emptyState.style.display = 'flex';
        }
        return;
    }

    dashboardsGrid.style.display = 'grid';
    if (emptyState) emptyState.style.display = 'none';

    dashboardsGrid.innerHTML = dashboards.map(dashboard => `
        <div class="dashboard-card" onclick="openDashboard(${dashboard.id})">
            <div class="dashboard-card-header">
                <div>
                    <h3 class="dashboard-card-title">${escapeHtml(dashboard.name)}</h3>
                    ${dashboard.is_favorite ? '<span class="dashboard-favorite-badge">⭐</span>' : ''}
                </div>
                <div class="dashboard-card-actions" onclick="event.stopPropagation()">
                    <button class="btn-icon-dashboard" onclick="toggleDashboardFavoriteFromCard(${dashboard.id}, ${dashboard.is_favorite})" title="${dashboard.is_favorite ? 'Remove from favorites' : 'Add to favorites'}">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="${dashboard.is_favorite ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="2">
                            <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
                        </svg>
                    </button>
                    <button class="btn-icon-dashboard" onclick="duplicateDashboardFromCard(${dashboard.id})" title="Duplicate">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                        </svg>
                    </button>
                    <button class="btn-icon-dashboard" onclick="deleteDashboardFromCard(${dashboard.id})" title="Delete">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="3 6 5 6 21 6"></polyline>
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                        </svg>
                    </button>
                </div>
            </div>
            <p class="dashboard-card-description">${dashboard.description || 'No description'}</p>
            <div class="dashboard-card-footer">
                <div class="dashboard-meta">
                    <div class="dashboard-meta-item">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <rect x="3" y="3" width="7" height="7"></rect>
                            <rect x="14" y="3" width="7" height="7"></rect>
                            <rect x="14" y="14" width="7" height="7"></rect>
                            <rect x="3" y="14" width="7" height="7"></rect>
                        </svg>
                        ${dashboard.widget_count || 0} widgets
                    </div>
                    <div class="dashboard-meta-item">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                            <circle cx="12" cy="12" r="3"></circle>
                        </svg>
                        ${dashboard.view_count || 0} views
                    </div>
                </div>
                <span class="dashboard-layout-badge">${dashboard.layout_type || 'custom'}</span>
            </div>
        </div>
    `).join('');
}

// Open create dashboard modal
document.getElementById('createDashboardBtn')?.addEventListener('click', () => {
    const modal = document.getElementById('createDashboardModal');
    if (modal) {
        modal.style.display = 'flex';
        document.getElementById('dashboardName').focus();
    }
});

// Close create dashboard modal
function closeCreateDashboardModal() {
    const modal = document.getElementById('createDashboardModal');
    if (modal) {
        modal.style.display = 'none';
        document.getElementById('createDashboardForm').reset();
    }
}

// Create dashboard form submission
document.getElementById('createDashboardForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();

    const name = document.getElementById('dashboardName').value.trim();
    const description = document.getElementById('dashboardDescription').value.trim();
    const layout_type = document.getElementById('dashboardLayout').value;

    if (!name) {
        showNotification('Please enter a dashboard name', 'error');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/dashboards`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({ name, description, layout_type })
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Dashboard created successfully!', 'success');
            closeCreateDashboardModal();
            await loadDashboards();
            // Open the newly created dashboard
            if (data.dashboard && data.dashboard.id) {
                setTimeout(() => openDashboard(data.dashboard.id), 500);
            }
        } else {
            throw new Error(data.error || 'Failed to create dashboard');
        }
    } catch (error) {
        console.error('Error creating dashboard:', error);
        showNotification(error.message, 'error');
    }
});

// Open dashboard in view mode
async function openDashboard(dashboardId) {
    try {
        const response = await fetch(`${API_BASE}/api/dashboards/${dashboardId}`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            currentDashboard = data.dashboard;
            showDashboardView(data.dashboard);
        } else {
            throw new Error(data.error || 'Failed to load dashboard');
        }
    } catch (error) {
        console.error('Error opening dashboard:', error);
        showNotification(error.message, 'error');
    }
}

// Show dashboard view modal
function showDashboardView(dashboard) {
    const modal = document.getElementById('dashboardViewModal');
    const title = document.getElementById('dashboardViewTitle');
    const container = document.getElementById('dashboardGridContainer');

    if (!modal || !title || !container) return;

    title.textContent = dashboard.name;
    modal.style.display = 'flex';

    // Render widgets
    renderDashboardWidgets(dashboard);
}

// Render dashboard widgets
function renderDashboardWidgets(dashboard) {
    const container = document.getElementById('dashboardGridContainer');
    if (!container) return;

    const widgets = dashboard.widgets || [];

    if (widgets.length === 0) {
        container.innerHTML = `
            <div class="dashboard-empty-state">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <rect x="3" y="3" width="7" height="7"></rect>
                    <rect x="14" y="3" width="7" height="7"></rect>
                    <rect x="14" y="14" width="7" height="7"></rect>
                    <rect x="3" y="14" width="7" height="7"></rect>
                </svg>
                <p>No widgets added yet</p>
                <button class="btn-primary-sm" onclick="document.getElementById('addWidgetBtn').click()">Add Your First Widget</button>
            </div>
        `;
        return;
    }

    container.innerHTML = widgets.map(widget => `
        <div class="dashboard-widget" style="grid-column: span ${Math.min(widget.width, 12)}; grid-row: span ${widget.height};">
            <div class="dashboard-widget-header">
                <h3 class="dashboard-widget-title">${escapeHtml(widget.title)}</h3>
                <div class="dashboard-widget-actions">
                    <button class="btn-icon-sm" onclick="executeWidgetQuery(${widget.id})" title="Refresh">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="23 4 23 10 17 10"></polyline>
                            <polyline points="1 20 1 14 7 14"></polyline>
                            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                        </svg>
                    </button>
                    <button class="btn-icon-sm" onclick="deleteWidget(${widget.id})" title="Delete">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <line x1="18" y1="6" x2="6" y2="18"></line>
                            <line x1="6" y1="6" x2="18" y2="18"></line>
                        </svg>
                    </button>
                </div>
            </div>
            <div class="dashboard-widget-body" id="widget-${widget.id}">
                <div class="widget-loading">
                    <div class="spinner"></div>
                    <p>Loading data...</p>
                </div>
            </div>
        </div>
    `).join('');

    // Execute queries for all widgets
    widgets.forEach(widget => {
        if (widget.query_text) {
            executeWidgetQuery(widget.id);
        }
    });
}

// Execute widget query
async function executeWidgetQuery(widgetId) {
    if (!currentDashboard || !currentDashboard.widgets) return;

    const widget = currentDashboard.widgets.find(w => w.id === widgetId);
    if (!widget || !widget.query_text) return;

    const widgetBody = document.getElementById(`widget-${widgetId}`);
    if (!widgetBody) return;

    try {
        // Show loading state
        widgetBody.innerHTML = `
            <div class="widget-loading">
                <div class="spinner"></div>
                <p>Loading data...</p>
            </div>
        `;

        // Execute query
        const response = await fetch(`${API_BASE}/api/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({
                query: widget.query_text,
                connection_id: widget.connection_id
            })
        });

        const data = await response.json();

        if (data.success && data.results) {
            renderWidgetData(widgetBody, widget, data.results);
        } else {
            throw new Error(data.error || 'Query failed');
        }
    } catch (error) {
        console.error('Error executing widget query:', error);
        widgetBody.innerHTML = `
            <div class="widget-error">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="8" x2="12" y2="12"></line>
                    <line x1="12" y1="16" x2="12.01" y2="16"></line>
                </svg>
                <p>${error.message}</p>
            </div>
        `;
    }
}

// Render widget data based on type
function renderWidgetData(container, widget, results) {
    if (!results || results.length === 0) {
        container.innerHTML = '<div class="widget-error"><p>No data available</p></div>';
        return;
    }

    switch (widget.widget_type) {
        case 'metric':
            renderMetricWidget(container, results);
            break;
        case 'kpi':
            renderKPIWidget(container, results);
            break;
        case 'table':
            renderTableWidget(container, results);
            break;
        default:
            // For charts, render a simple table as fallback
            renderTableWidget(container, results);
    }
}

// Render metric widget (single number)
function renderMetricWidget(container, results) {
    const firstRow = results[0];
    const value = Object.values(firstRow)[0];

    container.innerHTML = `
        <div class="widget-metric">
            <div class="widget-metric-value">${formatNumber(value)}</div>
            <div class="widget-metric-label">${Object.keys(firstRow)[0]}</div>
        </div>
    `;
}

// Render KPI widget (number with optional trend)
function renderKPIWidget(container, results) {
    const firstRow = results[0];
    const keys = Object.keys(firstRow);
    const value = firstRow[keys[0]];
    const trend = keys.length > 1 ? firstRow[keys[1]] : null;

    container.innerHTML = `
        <div class="widget-kpi">
            <div class="widget-kpi-value">${formatNumber(value)}</div>
            ${trend ? `<div class="widget-kpi-trend ${trend > 0 ? 'positive' : 'negative'}">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    ${trend > 0 ?
                        '<polyline points="18 15 12 9 6 15"></polyline>' :
                        '<polyline points="6 9 12 15 18 9"></polyline>'
                    }
                </svg>
                ${Math.abs(trend)}%
            </div>` : ''}
        </div>
    `;
}

// Render table widget
function renderTableWidget(container, results) {
    const keys = Object.keys(results[0]);

    container.innerHTML = `
        <div style="overflow-x: auto; max-height: 300px;">
            <table class="results-table" style="width: 100%; font-size: 12px;">
                <thead>
                    <tr>
                        ${keys.map(key => `<th>${escapeHtml(key)}</th>`).join('')}
                    </tr>
                </thead>
                <tbody>
                    ${results.slice(0, 10).map(row => `
                        <tr>
                            ${keys.map(key => `<td>${escapeHtml(String(row[key] ?? ''))}</td>`).join('')}
                        </tr>
                    `).join('')}
                </tbody>
            </table>
            ${results.length > 10 ? `<p style="text-align: center; margin-top: 8px; font-size: 11px; color: var(--text-secondary);">Showing 10 of ${results.length} rows</p>` : ''}
        </div>
    `;
}

// Helper: Format number
function formatNumber(value) {
    if (typeof value === 'number') {
        return value.toLocaleString();
    }
    return value;
}

// Close dashboard view
function closeDashboardView() {
    const modal = document.getElementById('dashboardViewModal');
    if (modal) {
        modal.style.display = 'none';
        currentDashboard = null;
    }
}

// Add widget button handler
document.getElementById('addWidgetBtn')?.addEventListener('click', () => {
    const modal = document.getElementById('addWidgetModal');
    if (modal && currentDashboard) {
        modal.style.display = 'flex';
        document.getElementById('widgetType').focus();
    }
});

// Close add widget modal
function closeAddWidgetModal() {
    const modal = document.getElementById('addWidgetModal');
    if (modal) {
        modal.style.display = 'none';
        document.getElementById('addWidgetForm').reset();
    }
}

// Add widget form submission
document.getElementById('addWidgetForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();

    if (!currentDashboard) return;

    const widget_type = document.getElementById('widgetType').value;
    const title = document.getElementById('widgetTitle').value.trim();
    const query_text = document.getElementById('widgetQuery').value.trim();
    const width = parseInt(document.getElementById('widgetWidth').value);
    const height = parseInt(document.getElementById('widgetHeight').value);

    try {
        const response = await fetch(`${API_BASE}/api/dashboards/${currentDashboard.id}/widgets`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({
                widget_type,
                title,
                query_text,
                position_x: 0,
                position_y: 0,
                width,
                height
            })
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Widget added successfully!', 'success');
            closeAddWidgetModal();
            // Reload dashboard
            await openDashboard(currentDashboard.id);
        } else {
            throw new Error(data.error || 'Failed to add widget');
        }
    } catch (error) {
        console.error('Error adding widget:', error);
        showNotification(error.message, 'error');
    }
});

// Delete widget
async function deleteWidget(widgetId) {
    if (!currentDashboard || !confirm('Are you sure you want to delete this widget?')) return;

    try {
        const response = await fetch(`${API_BASE}/api/dashboards/${currentDashboard.id}/widgets/${widgetId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Widget deleted successfully!', 'success');
            await openDashboard(currentDashboard.id);
        } else {
            throw new Error(data.error || 'Failed to delete widget');
        }
    } catch (error) {
        console.error('Error deleting widget:', error);
        showNotification(error.message, 'error');
    }
}

// Toggle dashboard favorite from card
async function toggleDashboardFavoriteFromCard(dashboardId, currentFavorite) {
    try {
        const response = await fetch(`${API_BASE}/api/dashboards/${dashboardId}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({ is_favorite: !currentFavorite })
        });

        const data = await response.json();

        if (data.success) {
            await loadDashboards();
        } else {
            throw new Error(data.error || 'Failed to update favorite');
        }
    } catch (error) {
        console.error('Error toggling favorite:', error);
        showNotification(error.message, 'error');
    }
}

// Duplicate dashboard from card
async function duplicateDashboardFromCard(dashboardId) {
    try {
        const response = await fetch(`${API_BASE}/api/dashboards/${dashboardId}/duplicate`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Dashboard duplicated successfully!', 'success');
            await loadDashboards();
        } else {
            throw new Error(data.error || 'Failed to duplicate dashboard');
        }
    } catch (error) {
        console.error('Error duplicating dashboard:', error);
        showNotification(error.message, 'error');
    }
}

// Delete dashboard from card
async function deleteDashboardFromCard(dashboardId) {
    if (!confirm('Are you sure you want to delete this dashboard? This action cannot be undone.')) return;

    try {
        const response = await fetch(`${API_BASE}/api/dashboards/${dashboardId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Dashboard deleted successfully!', 'success');
            await loadDashboards();
        } else {
            throw new Error(data.error || 'Failed to delete dashboard');
        }
    } catch (error) {
        console.error('Error deleting dashboard:', error);
        showNotification(error.message, 'error');
    }
}

// Initialize dashboards when section is shown
function initializeDashboardsSection() {
    const dashboardsSection = document.getElementById('dashboardsSection');
    if (!dashboardsSection) return;

    // Check if section is visible
    const observer = new MutationObserver((mutations) => {
        mutations.forEach((mutation) => {
            if (mutation.target.classList.contains('active')) {
                loadDashboards();
            }
        });
    });

    observer.observe(dashboardsSection, {
        attributes: true,
        attributeFilter: ['class']
    });

    // Also load on initial page load if section is active
    if (dashboardsSection.classList.contains('active')) {
        loadDashboards();
    }
}

// Initialize on page load
setTimeout(() => {
    initializeDashboardsSection();
    initializeSchedulesSection();
}, 1000);

/* ============================================================================
   SCHEDULED QUERIES & EMAIL REPORTS
   ============================================================================ */

// Schedule state management
let currentSchedules = [];
let scheduleStats = {
    total: 0,
    active: 0,
    executions: 0,
    emails_sent: 0
};

// Load schedules from API
async function loadSchedules() {
    try {
        // Show loading if available
        if (typeof showLoading === 'function') {
            showLoading('Loading schedules...', 'Fetching your scheduled queries');
        }

        const response = await fetch(`${API_BASE}/api/schedules`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        // Hide loading
        if (typeof hideLoading === 'function') {
            hideLoading();
        }

        if (data.success) {
            currentSchedules = data.schedules || [];
            renderSchedules(currentSchedules);
            await loadScheduleStats();
        } else {
            throw new Error(data.error || 'Failed to load schedules');
        }
    } catch (error) {
        console.error('Error loading schedules:', error);

        // Hide loading
        if (typeof hideLoading === 'function') {
            hideLoading();
        }

        // Use new error handler if available
        if (typeof handleError === 'function') {
            handleError(error, 'loading schedules');
        } else {
            showNotification('Failed to load schedules', 'error');
        }
    }
}

// Render schedules grid
function renderSchedules(schedules) {
    const schedulesGrid = document.getElementById('schedulesGrid');
    const emptyState = document.getElementById('schedulesEmptyState');

    if (!schedules || schedules.length === 0) {
        // Use new empty state component if available
        if (typeof showEmptyState === 'function') {
            showEmptyState('#schedulesGrid', {
                icon: 'clock',
                title: 'No scheduled queries yet',
                message: 'Set up automated queries to run on a schedule and receive results via email',
                className: 'empty-state-schedules',
                actions: [{
                    text: 'Create Schedule',
                    primary: true,
                    onClick: () => {
                        document.getElementById('createScheduleBtn')?.click();
                    }
                }]
            });
        } else {
            // Fallback to existing empty state
            schedulesGrid.innerHTML = '';
            if (emptyState) emptyState.style.display = 'flex';
        }
        return;
    }

    if (emptyState) emptyState.style.display = 'none';

    schedulesGrid.innerHTML = schedules.map(schedule => `
        <div class="schedule-card">
            <div class="schedule-card-header">
                <h3 class="schedule-card-title">${escapeHtml(schedule.name)}</h3>
                <span class="schedule-status-badge ${schedule.is_active ? 'active' : 'inactive'}">
                    <span class="status-dot"></span>
                    ${schedule.is_active ? 'Active' : 'Inactive'}
                </span>
            </div>

            ${schedule.description ? `<p class="schedule-card-description">${escapeHtml(schedule.description)}</p>` : ''}

            <div class="schedule-meta">
                <div class="schedule-meta-item">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"></circle>
                        <polyline points="12 6 12 12 16 14"></polyline>
                    </svg>
                    <span>Frequency: <strong>${escapeHtml(schedule.frequency || 'N/A')}</strong></span>
                </div>
                ${schedule.next_run_at ? `
                <div class="schedule-meta-item">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"></path>
                    </svg>
                    <span>Next Run: <strong>${formatDateTime(schedule.next_run_at)}</strong></span>
                </div>
                ` : ''}
                <div class="schedule-meta-item">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path>
                        <polyline points="22,6 12,13 2,6"></polyline>
                    </svg>
                    <span>Recipients: <strong>${(schedule.email_recipients || '').split(',').length}</strong></span>
                </div>
            </div>

            <div class="schedule-card-footer">
                <span class="schedule-frequency-badge">${escapeHtml(schedule.frequency || 'once')}</span>
                <div class="schedule-card-actions">
                    <button class="btn-icon-schedule" onclick="executeScheduleNow(${schedule.id})" title="Run Now">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polygon points="5 3 19 12 5 21 5 3"></polygon>
                        </svg>
                    </button>
                    <button class="btn-icon-schedule" onclick="viewScheduleHistory(${schedule.id})" title="View History">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="12" cy="12" r="10"></circle>
                            <polyline points="12 6 12 12 16 14"></polyline>
                        </svg>
                    </button>
                    <button class="btn-icon-schedule" onclick="toggleScheduleActive(${schedule.id}, ${!schedule.is_active})" title="${schedule.is_active ? 'Deactivate' : 'Activate'}">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            ${schedule.is_active ?
                                '<rect x="6" y="4" width="4" height="16"></rect><rect x="14" y="4" width="4" height="16"></rect>' :
                                '<circle cx="12" cy="12" r="10"></circle><polyline points="10 8 16 12 10 16 10 8"></polyline>'
                            }
                        </svg>
                    </button>
                    <button class="btn-icon-schedule" onclick="editSchedule(${schedule.id})" title="Edit">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                            <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                        </svg>
                    </button>
                    <button class="btn-icon-schedule" onclick="deleteSchedule(${schedule.id})" title="Delete">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="3 6 5 6 21 6"></polyline>
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                        </svg>
                    </button>
                </div>
            </div>
        </div>
    `).join('');
}

// Load schedule statistics
async function loadScheduleStats() {
    try {
        const response = await fetch(`${API_BASE}/api/schedules/stats`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success && data.stats) {
            scheduleStats = data.stats;
            updateScheduleStatsUI();
        }
    } catch (error) {
        console.error('Error loading schedule stats:', error);
    }
}

// Update schedule stats UI
function updateScheduleStatsUI() {
    const totalCount = document.getElementById('totalSchedulesCount');
    const activeCount = document.getElementById('activeSchedulesCount');
    const executionsCount = document.getElementById('totalExecutionsCount');
    const emailsCount = document.getElementById('totalEmailsSentCount');

    if (totalCount) totalCount.textContent = scheduleStats.total || 0;
    if (activeCount) activeCount.textContent = scheduleStats.active || 0;
    if (executionsCount) executionsCount.textContent = scheduleStats.executions || 0;
    if (emailsCount) emailsCount.textContent = scheduleStats.emails_sent || 0;
}

// Open create schedule modal
function openCreateScheduleModal() {
    const modal = document.getElementById('createScheduleModal');
    if (modal) {
        modal.style.display = 'flex';
        document.getElementById('createScheduleForm')?.reset();
    }
}

// Close create schedule modal
function closeCreateScheduleModal() {
    const modal = document.getElementById('createScheduleModal');
    if (modal) {
        modal.style.display = 'none';
    }
}

// Handle schedule frequency change (show/hide cron expression)
document.getElementById('scheduleFrequency')?.addEventListener('change', (e) => {
    const cronGroup = document.getElementById('cronExpressionGroup');
    if (cronGroup) {
        cronGroup.style.display = e.target.value === 'custom' ? 'block' : 'none';
    }
});

// Create schedule form submission
document.getElementById('createScheduleForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();

    const name = document.getElementById('scheduleName').value.trim();
    const description = document.getElementById('scheduleDescription').value.trim();
    const query_text = document.getElementById('scheduleQuery').value.trim();
    const frequency = document.getElementById('scheduleFrequency').value;
    const email_recipients = document.getElementById('scheduleEmailRecipients').value.trim();
    const email_subject = document.getElementById('scheduleEmailSubject').value.trim();
    const email_format = document.getElementById('scheduleEmailFormat').value;
    const connection_id = document.getElementById('scheduleConnection').value;
    const cron_expression = document.getElementById('scheduleCronExpression').value.trim();

    if (!name || !query_text || !frequency || !email_recipients) {
        showNotification('Please fill in all required fields', 'error');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/schedules`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({
                name,
                description,
                query_text,
                frequency,
                email_recipients,
                email_subject: email_subject || null,
                email_format,
                connection_id: connection_id || null,
                cron_expression: frequency === 'custom' ? cron_expression : null
            })
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Schedule created successfully!', 'success');
            closeCreateScheduleModal();
            await loadSchedules();
        } else {
            throw new Error(data.error || 'Failed to create schedule');
        }
    } catch (error) {
        console.error('Error creating schedule:', error);
        showNotification(error.message, 'error');
    }
});

// Execute schedule immediately
async function executeScheduleNow(scheduleId) {
    if (!confirm('Execute this schedule now? This will send an email with the current results.')) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/schedules/${scheduleId}/execute`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Schedule executed successfully! Email sent.', 'success');
            await loadSchedules();
        } else {
            throw new Error(data.error || 'Failed to execute schedule');
        }
    } catch (error) {
        console.error('Error executing schedule:', error);
        showNotification(error.message, 'error');
    }
}

// Toggle schedule active/inactive
async function toggleScheduleActive(scheduleId, isActive) {
    try {
        const response = await fetch(`${API_BASE}/api/schedules/${scheduleId}/toggle`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({ is_active: isActive })
        });

        const data = await response.json();

        if (data.success) {
            showNotification(`Schedule ${isActive ? 'activated' : 'deactivated'} successfully!`, 'success');
            await loadSchedules();
        } else {
            throw new Error(data.error || 'Failed to toggle schedule');
        }
    } catch (error) {
        console.error('Error toggling schedule:', error);
        showNotification(error.message, 'error');
    }
}

// View schedule execution history
async function viewScheduleHistory(scheduleId) {
    try {
        const response = await fetch(`${API_BASE}/api/schedules/${scheduleId}/history`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            openScheduleHistoryModal(data.schedule, data.history || []);
        } else {
            throw new Error(data.error || 'Failed to load schedule history');
        }
    } catch (error) {
        console.error('Error loading schedule history:', error);
        showNotification(error.message, 'error');
    }
}

// Open schedule history modal
function openScheduleHistoryModal(schedule, history) {
    const modal = document.getElementById('scheduleHistoryModal');
    const title = document.getElementById('scheduleHistoryTitle');
    const tableBody = document.getElementById('scheduleHistoryTableBody');

    if (!modal || !tableBody) return;

    if (title) {
        title.textContent = `Execution History: ${schedule.name}`;
    }

    if (history.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="6" style="text-align: center; padding: 40px; color: var(--text-secondary);">
                    No execution history yet
                </td>
            </tr>
        `;
    } else {
        tableBody.innerHTML = history.map(exec => `
            <tr>
                <td>${formatDateTime(exec.executed_at)}</td>
                <td>
                    <span class="execution-status ${exec.status || 'success'}">
                        ${exec.status || 'success'}
                    </span>
                </td>
                <td>${exec.execution_time ? exec.execution_time.toFixed(2) + 's' : 'N/A'}</td>
                <td>${exec.result_count || 0} rows</td>
                <td>${exec.email_sent ? '✓ Sent' : '✗ Failed'}</td>
                <td>${exec.error_message ? escapeHtml(exec.error_message) : '-'}</td>
            </tr>
        `).join('');
    }

    modal.style.display = 'flex';
}

// Close schedule history modal
function closeScheduleHistoryModal() {
    const modal = document.getElementById('scheduleHistoryModal');
    if (modal) {
        modal.style.display = 'none';
    }
}

// Edit schedule (placeholder - can be expanded)
function editSchedule(scheduleId) {
    showNotification('Edit functionality coming soon!', 'info');
}

// Delete schedule
async function deleteSchedule(scheduleId) {
    if (!confirm('Are you sure you want to delete this schedule? This action cannot be undone.')) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/schedules/${scheduleId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });

        const data = await response.json();

        if (data.success) {
            showNotification('Schedule deleted successfully!', 'success');
            await loadSchedules();
        } else {
            throw new Error(data.error || 'Failed to delete schedule');
        }
    } catch (error) {
        console.error('Error deleting schedule:', error);
        showNotification(error.message, 'error');
    }
}

// Initialize schedules section
function initializeSchedulesSection() {
    const schedulesSection = document.getElementById('schedulesSection');
    if (!schedulesSection) return;

    // Set up create button
    const createBtn = document.getElementById('createScheduleBtn');
    if (createBtn) {
        createBtn.addEventListener('click', openCreateScheduleModal);
    }

    // Check if section is visible
    const observer = new MutationObserver((mutations) => {
        mutations.forEach((mutation) => {
            if (mutation.target.classList.contains('active')) {
                loadSchedules();
            }
        });
    });

    observer.observe(schedulesSection, {
        attributes: true,
        attributeFilter: ['class']
    });

    // Also load on initial page load if section is active
    if (schedulesSection.classList.contains('active')) {
        loadSchedules();
    }
}

// Helper function to format date/time
function formatDateTime(dateString) {
    if (!dateString) return 'N/A';

    const date = new Date(dateString);
    const now = new Date();
    const diffMs = date - now;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    // If in the past
    if (diffMs < 0) {
        const absMins = Math.abs(diffMins);
        const absHours = Math.abs(diffHours);
        const absDays = Math.abs(diffDays);

        if (absMins < 60) return `${absMins} min ago`;
        if (absHours < 24) return `${absHours} hours ago`;
        if (absDays < 7) return `${absDays} days ago`;
    } else {
        // If in the future
        if (diffMins < 60) return `in ${diffMins} min`;
        if (diffHours < 24) return `in ${diffHours} hours`;
        if (diffDays < 7) return `in ${diffDays} days`;
    }

    // Default format
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

/* ============================================================================
   DATA EXPORT & SHARING
   ============================================================================ */

// Store current query results for export
let currentQueryResults = {
    query: '',
    results: [],
    columns: []
};

// Handle export dropdown clicks
document.addEventListener('click', async function(e) {
    const exportItem = e.target.closest('[data-action^="export-"]');
    if (exportItem) {
        const action = exportItem.dataset.action;
        const format = action.replace('export-', '');
        await handleExport(format);
    }
});

// Handle export
async function handleExport(format) {
    if (!currentQueryResults.results || currentQueryResults.results.length === 0) {
        showNotification('No results to export', 'error');
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/api/export`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({
                results: currentQueryResults.results,
                format: format,
                query_text: currentQueryResults.query
            })
        });

        const data = await response.json();

        if (data.success) {
            // Download the export
            downloadExport(data.export.data, format, `query_export_${Date.now()}`);
            showNotification(`Exported ${data.export.row_count} rows as ${format.toUpperCase()}`, 'success');
        } else {
            throw new Error(data.error || 'Export failed');
        }
    } catch (error) {
        console.error('Export error:', error);
        showNotification(error.message, 'error');
    }
}

// Download export file
function downloadExport(data, format, filename) {
    const blob = new Blob([data], {
        type: format === 'json' ? 'application/json' :
             format === 'csv' ? 'text/csv' :
             format === 'sql' ? 'text/plain' :
             'application/octet-stream'
    });

    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${filename}.${format}`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
}

// Add "Share Results" button handler
document.addEventListener('click', async function(e) {
    if (e.target.closest('#shareResultsBtn')) {
        await openShareResultsModal();
    }
});

// Open share results modal
async function openShareResultsModal() {
    if (!currentQueryResults.results || currentQueryResults.results.length === 0) {
        showNotification('No results to share', 'error');
        return;
    }

    // Create modal dynamically if it doesn't exist
    let modal = document.getElementById('shareResultsModal');
    if (!modal) {
        modal = createShareResultsModal();
        document.body.appendChild(modal);
    }

    modal.style.display = 'flex';
}

// Create share results modal
function createShareResultsModal() {
    const modal = document.createElement('div');
    modal.id = 'shareResultsModal';
    modal.className = 'modal';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2>Share Query Results</h2>
                <button class="modal-close" onclick="closeShareResultsModal()">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
            <div class="modal-body">
                <form id="shareResultsForm">
                    <div class="form-group">
                        <label for="shareTitle">Title (optional)</label>
                        <input type="text" id="shareTitle" class="form-input" placeholder="e.g., Q3 Sales Report">
                    </div>
                    <div class="form-group">
                        <label for="shareDescription">Description (optional)</label>
                        <textarea id="shareDescription" class="form-input" rows="2" placeholder="Brief description of the data..."></textarea>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label for="shareExpiresHours">Link expires in</label>
                            <select id="shareExpiresHours" class="form-input">
                                <option value="1">1 hour</option>
                                <option value="24" selected>24 hours</option>
                                <option value="168">7 days</option>
                                <option value="720">30 days</option>
                                <option value="">Never</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label for="shareMaxViews">Max views (optional)</label>
                            <input type="number" id="shareMaxViews" class="form-input" placeholder="Unlimited" min="1">
                        </div>
                    </div>
                    <div id="shareLinkDisplay" style="display: none; margin-top: 20px; padding: 16px; background: rgba(99, 102, 241, 0.1); border-radius: 8px;">
                        <label style="display: block; margin-bottom: 8px; font-weight: 600; color: var(--text-primary);">Shareable Link:</label>
                        <div style="display: flex; gap: 8px;">
                            <input type="text" id="generatedShareLink" class="form-input" readonly style="flex: 1; font-family: monospace; font-size: 13px;">
                            <button type="button" class="btn-secondary-sm" onclick="copyShareLink()">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                                    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                                </svg>
                                Copy
                            </button>
                        </div>
                        <p style="margin-top: 8px; font-size: 12px; color: var(--text-secondary);">
                            Share this link with anyone to view the query results
                        </p>
                    </div>
                    <div class="modal-actions">
                        <button type="button" class="btn-secondary" onclick="closeShareResultsModal()">Cancel</button>
                        <button type="submit" class="btn-primary">Generate Link</button>
                    </div>
                </form>
            </div>
        </div>
    `;

    // Add form submit handler
    modal.querySelector('#shareResultsForm').addEventListener('submit', handleShareResultsSubmit);

    return modal;
}

// Handle share results form submission
async function handleShareResultsSubmit(e) {
    e.preventDefault();

    const title = document.getElementById('shareTitle').value.trim();
    const description = document.getElementById('shareDescription').value.trim();
    const expiresHours = document.getElementById('shareExpiresHours').value;
    const maxViews = document.getElementById('shareMaxViews').value;

    try {
        const response = await fetch(`${API_BASE}/api/share`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            },
            body: JSON.stringify({
                results: currentQueryResults.results,
                query_text: currentQueryResults.query,
                title: title || null,
                description: description || null,
                expires_hours: expiresHours ? parseInt(expiresHours) : null,
                max_views: maxViews ? parseInt(maxViews) : null
            })
        });

        const data = await response.json();

        if (data.success) {
            const fullUrl = `${window.location.origin}${data.link.share_url}`;
            document.getElementById('generatedShareLink').value = fullUrl;
            document.getElementById('shareLinkDisplay').style.display = 'block';
            showNotification('Shareable link created successfully!', 'success');
        } else {
            throw new Error(data.error || 'Failed to create share link');
        }
    } catch (error) {
        console.error('Share error:', error);
        showNotification(error.message, 'error');
    }
}

// Close share results modal
function closeShareResultsModal() {
    const modal = document.getElementById('shareResultsModal');
    if (modal) {
        modal.style.display = 'none';
        // Reset form
        const form = document.getElementById('shareResultsForm');
        if (form) form.reset();
        const linkDisplay = document.getElementById('shareLinkDisplay');
        if (linkDisplay) linkDisplay.style.display = 'none';
    }
}

// Copy share link to clipboard
function copyShareLink() {
    const linkInput = document.getElementById('generatedShareLink');
    linkInput.select();
    document.execCommand('copy');
    showNotification('Link copied to clipboard!', 'success');
}

// Update currentQueryResults when a query is executed
// We need to hook into the existing query execution
const originalExecuteQuery = window.executeQuery;
if (typeof executeQuery === 'function') {
    window.executeQuery = async function(...args) {
        const result = await originalExecuteQuery.apply(this, args);
        // Store results for export
        if (result && result.results) {
            currentQueryResults.query = document.getElementById('queryInput')?.value || '';
            currentQueryResults.results = result.results;
            currentQueryResults.columns = result.results.length > 0 ? Object.keys(result.results[0]) : [];
        }
        return result;
    };
}
