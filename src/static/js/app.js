// Voice AI Database System - Frontend JavaScript

// DOM Elements
const queryInput = document.getElementById('queryInput');
const executeBtn = document.getElementById('executeBtn');
const voiceBtn = document.getElementById('voiceBtn');
const voiceStatus = document.getElementById('voiceStatus');
const loadingIndicator = document.getElementById('loadingIndicator');
const errorMessage = document.getElementById('errorMessage');
const errorText = document.getElementById('errorText');
const sqlSection = document.getElementById('sqlSection');
const sqlCode = document.getElementById('sqlCode');
const resultsSection = document.getElementById('resultsSection');
const resultsTable = document.getElementById('resultsTable');
const tableHead = document.getElementById('tableHead');
const tableBody = document.getElementById('tableBody');
const resultCount = document.getElementById('resultCount');
const examplesSection = document.getElementById('examplesSection');
const examplesGrid = document.getElementById('examplesGrid');

// Voice Recording State
let wavRecorder = null;
let isRecording = false;

// Chart State
let currentChart = null;
let currentResults = null;
let currentTableName = 'query_results'; // For export

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    setupEventListeners();
    checkMicrophoneSupport();
});

// Setup Event Listeners
function setupEventListeners() {
    // Execute button
    executeBtn.addEventListener('click', executeQuery);

    // Voice button
    voiceBtn.addEventListener('click', toggleVoiceRecording);

    // Enter key to execute
    queryInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            executeQuery();
        }
    });
}

// Check Microphone Support
function checkMicrophoneSupport() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        voiceBtn.disabled = true;
        voiceBtn.title = 'Voice input not supported in this browser';
        voiceBtn.style.opacity = '0.5';
        voiceBtn.style.cursor = 'not-allowed';
    }
}

// Run Example Query
function runExampleQuery(query) {
    // Set the query in the input field
    if (queryInput) {
        queryInput.value = query;

        // Hide example queries card
        const exampleCard = document.getElementById('exampleQueriesCard');
        if (exampleCard) {
            exampleCard.style.display = 'none';
        }

        // Focus on the input
        queryInput.focus();

        // Optionally execute immediately
        setTimeout(() => {
            executeQuery();
        }, 300);
    }
}

// Make function globally available
window.runExampleQuery = runExampleQuery;

// Show Query Pattern Help
function showQueryHelp(type) {
    const helpBox = document.getElementById('queryPatternHelp');
    const description = document.getElementById('patternDescription');
    const example = document.getElementById('patternExample');

    const patterns = {
        'all': {
            desc: 'View all records from a table. Replace [table_name] with your actual table name.',
            examples: [
                'show all users',
                'show all products',
                'list all customers',
                'get all orders'
            ]
        },
        'count': {
            desc: 'Count total records in a table. Replace [table_name] with your actual table name.',
            examples: [
                'count users',
                'how many products',
                'total customers',
                'number of orders'
            ]
        },
        'columns': {
            desc: 'Select specific columns from a table. Replace [col1, col2] and [table] with actual names.',
            examples: [
                'show name, email from users',
                'get product_name, price from products',
                'select id, title from posts',
                'show first_name and last_name from customers'
            ]
        },
        'where': {
            desc: 'Filter records based on conditions. Replace [table], [column], and value with actual data.',
            examples: [
                'show users where age > 18',
                'get products where price < 100',
                'find orders where status = "completed"',
                'show customers where city = "New York"'
            ]
        },
        'limit': {
            desc: 'Limit the number of results returned. Replace [table_name] with your actual table.',
            examples: [
                'show top 10 users',
                'get first 20 products',
                'list 5 recent orders',
                'show top 100 customers'
            ]
        }
    };

    const pattern = patterns[type];
    if (pattern) {
        description.textContent = pattern.desc;
        example.innerHTML = pattern.examples.map(ex => `• ${ex}`).join('<br>');
        helpBox.style.display = 'block';

        // Scroll to help box
        helpBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
}

function closeQueryHelp() {
    document.getElementById('queryPatternHelp').style.display = 'none';
}

// Make functions globally available
window.showQueryHelp = showQueryHelp;
window.closeQueryHelp = closeQueryHelp;

// Toggle Voice Recording
async function toggleVoiceRecording() {
    if (isRecording) {
        stopRecording();
    } else {
        await startRecording();
    }
}

// Start Recording
async function startRecording() {
    try {
        // Create WAV recorder
        wavRecorder = new WavRecorder(16000); // 16kHz sample rate for Whisper

        // Start recording
        const started = await wavRecorder.start();

        if (!started) {
            throw new Error('Could not start recording');
        }

        isRecording = true;

        // Update UI
        voiceBtn.classList.add('recording');
        voiceStatus.style.display = 'flex';
        voiceStatus.className = 'voice-status listening';
        voiceStatus.innerHTML = '🎤 Listening... Click again to stop';

        console.log('Recording started...');
    } catch (error) {
        console.error('Microphone access error:', error);
        showError('Could not access microphone. Please allow microphone access.');
    }
}

// Stop Recording
async function stopRecording() {
    if (wavRecorder && isRecording) {
        isRecording = false;

        // Update UI
        voiceBtn.classList.remove('recording');
        voiceStatus.className = 'voice-status processing';
        voiceStatus.innerHTML = '⏳ Processing audio...';

        console.log('Recording stopped...');

        // Stop recording and get audio blob
        await processRecording();
    }
}

// Process Recording
async function processRecording() {
    try {
        // Get WAV blob from recorder
        const audioBlob = wavRecorder.stop();

        // Create form data
        const formData = new FormData();
        formData.append('audio', audioBlob, 'recording.wav');

        // Show processing status with spinner
        voiceStatus.innerHTML = '<span class="spinner-sm"></span> Transcribing with AI...';

        const startTime = Date.now();

        // Send to backend
        const response = await fetch('/api/transcribe', {
            method: 'POST',
            body: formData
        });

        const processingTime = ((Date.now() - startTime) / 1000).toFixed(1);

        const data = await response.json();

        // Hide status
        voiceStatus.style.display = 'none';

        if (data.success && data.text) {
            // Fill query input with transcribed text
            queryInput.value = data.text;
            queryInput.focus();

            console.log('Transcription:', data.text);

            // Show success message briefly with timing
            voiceStatus.style.display = 'flex';
            voiceStatus.className = 'voice-status success';
            voiceStatus.innerHTML = '✓ Transcribed in ' + processingTime + 's: "' + data.text + '"';

            setTimeout(() => {
                voiceStatus.style.display = 'none';
            }, 4000);
        } else {
            showError(data.error || 'Could not transcribe audio. Please try again.');
        }
    } catch (error) {
        voiceStatus.style.display = 'none';
        console.error('Transcription error:', error);
        showError('Error processing audio. Please try again.');
    }
}

// Load Database Stats
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();

        if (data.success) {
            document.getElementById('userCount').textContent = data.stats.users || 0;
            document.getElementById('productCount').textContent = data.stats.products || 0;
            document.getElementById('orderCount').textContent = data.stats.orders || 0;
        }
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Execute Query
async function executeQuery() {
    const query = queryInput.value.trim();

    if (!query) {
        showToast('Please enter a query', 'warning');
        return;
    }

    // Hide previous results
    hideError();
    sqlSection.style.display = 'none';
    resultsSection.style.display = 'none';
    examplesSection.style.display = 'none';

    // Show loading with spinner on button
    loadingIndicator.style.display = 'block';
    const executeBtnText = document.getElementById('executeBtnText');
    const originalText = executeBtnText.textContent;
    executeBtnText.innerHTML = '<span class="spinner-small"></span> Processing...';
    executeBtn.disabled = true;
    executeBtn.classList.add('btn-loading');

    try {
        const token = localStorage.getItem('token');
        const headers = {
            'Content-Type': 'application/json'
        };

        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const response = await fetch('/api/query', {
            method: 'POST',
            headers: headers,
            body: JSON.stringify({ query })
        });

        const data = await response.json();

        // Hide loading
        loadingIndicator.style.display = 'none';
        executeBtnText.textContent = originalText;
        executeBtn.disabled = false;
        executeBtn.classList.remove('btn-loading');

        if (data.success) {
            // Show success toast
            showToast('Query executed successfully!', 'success', null, 3000);

            // Show SQL
            sqlCode.textContent = data.sql;
            sqlSection.style.display = 'block';

            // Show results
            displayResults(data.results, data.count);
            resultsSection.style.display = 'block';

            // Scroll to results
            resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

            // Reload subscription data to update usage
            if (typeof loadSubscriptionData === 'function') {
                loadSubscriptionData();
            }
        } else {
            // Show error toast with upgrade info if needed
            if (data.upgrade_required) {
                showToast(`${data.error} Click here to upgrade.`, 'error', 'Upgrade Required', 7000);
                // Add click to redirect to pricing
                setTimeout(() => {
                    const toasts = document.querySelectorAll('.toast.error');
                    if (toasts.length > 0) {
                        toasts[toasts.length - 1].style.cursor = 'pointer';
                        toasts[toasts.length - 1].addEventListener('click', () => {
                            window.location.href = '/pricing';
                        });
                    }
                }, 100);
            } else {
                showToast(data.error || 'Query failed', 'error');
            }
            showError(data.error, data.suggestions);
        }
    } catch (error) {
        loadingIndicator.style.display = 'none';
        executeBtnText.textContent = originalText;
        executeBtn.disabled = false;
        executeBtn.classList.remove('btn-loading');

        const errorMessage = 'Network error. Please check if the server is running.';
        showToast(errorMessage, 'error');
        showError(errorMessage);
        console.error('Error:', error);
    }
}

// Display Results
function displayResults(results, count) {
    resultCount.textContent = count;

    if (!results || results.length === 0) {
        tableHead.innerHTML = '';
        tableBody.innerHTML = '<tr><td colspan="100" style="text-align: center; padding: 40px; color: var(--text-muted);">No results found</td></tr>';
        return;
    }

    // Get columns from first result
    const columns = Object.keys(results[0]);

    // Create table header
    let headerHTML = '<tr>';
    columns.forEach(col => {
        headerHTML += `<th>${col}</th>`;
    });
    headerHTML += '</tr>';
    tableHead.innerHTML = headerHTML;

    // Create table body
    let bodyHTML = '';
    results.forEach(row => {
        bodyHTML += '<tr>';
        columns.forEach(col => {
            let value = row[col];
            // Truncate long values
            if (typeof value === 'string' && value.length > 100) {
                value = value.substring(0, 100) + '...';
            }
            bodyHTML += `<td>${value !== null && value !== undefined ? value : '<span style="color: var(--text-muted);">NULL</span>'}</td>`;
        });
        bodyHTML += '</tr>';
    });
    tableBody.innerHTML = bodyHTML;
}

// Show Database Schema
async function showSchema() {
    // Hide other sections
    sqlSection.style.display = 'none';
    resultsSection.style.display = 'none';
    examplesSection.style.display = 'none';

    const schemaSection = document.getElementById('schemaSection');

    // Toggle schema
    if (schemaSection.style.display === 'block') {
        schemaSection.style.display = 'none';
        return;
    }

    try {
        const response = await fetch('/api/schema');
        const data = await response.json();

        if (data.success) {
            displaySchema(data.schema);
            schemaSection.style.display = 'block';
            schemaSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    } catch (error) {
        showError('Failed to load database schema');
        console.error('Error:', error);
    }
}

// Display Database Schema
function displaySchema(schema) {
    const schemaGrid = document.getElementById('schemaGrid');
    let html = '';

    for (const [tableName, columns] of Object.entries(schema)) {
        if (tableName === 'sqlite_sequence') continue; // Skip internal table

        html += `
            <div class="schema-table">
                <div class="schema-table-header">
                    <svg class="schema-table-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                    </svg>
                    <h4 class="schema-table-name">${tableName}</h4>
                    <span class="schema-column-count">${columns.length} columns</span>
                </div>
                <div class="schema-columns">
        `;

        columns.forEach(column => {
            const typeIcon = getTypeIcon(column.type);
            html += `
                <div class="schema-column">
                    <span class="schema-column-icon">${typeIcon}</span>
                    <span class="schema-column-name">${column.name}</span>
                    <span class="schema-column-type">${column.type}</span>
                </div>
            `;
        });

        html += `
                </div>
                <div class="schema-table-footer">
                    <button class="btn-schema-action" onclick="useTableExample('${tableName}')">
                        Try Query
                    </button>
                </div>
            </div>
        `;
    }

    schemaGrid.innerHTML = html;
}

// Get icon for data type
function getTypeIcon(type) {
    type = type.toUpperCase();
    if (type.includes('INT') || type.includes('NUMERIC')) return '🔢';
    if (type.includes('TEXT') || type.includes('VARCHAR') || type.includes('CHAR')) return '📝';
    if (type.includes('DATE') || type.includes('TIME')) return '📅';
    if (type.includes('BOOL')) return '✓';
    if (type.includes('REAL') || type.includes('FLOAT') || type.includes('DOUBLE')) return '💯';
    return '📊';
}

// Use table in example query
function useTableExample(tableName) {
    queryInput.value = `Show me all data from ${tableName}`;
    document.getElementById('schemaSection').style.display = 'none';
    queryInput.focus();
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Close Schema
function closeSchema() {
    document.getElementById('schemaSection').style.display = 'none';
}

// Show Examples
async function showExamples() {
    // Hide other sections
    sqlSection.style.display = 'none';
    resultsSection.style.display = 'none';
    document.getElementById('schemaSection').style.display = 'none';

    // Toggle examples
    if (examplesSection.style.display === 'block') {
        examplesSection.style.display = 'none';
        return;
    }

    try {
        const response = await fetch('/api/examples');
        const data = await response.json();

        if (data.success) {
            displayExamples(data.examples);
            examplesSection.style.display = 'block';
            examplesSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    } catch (error) {
        showError('Failed to load examples');
        console.error('Error:', error);
    }
}

// Display Examples
function displayExamples(examples) {
    let html = '';

    for (const [category, queries] of Object.entries(examples)) {
        queries.forEach(query => {
            html += `
                <div class="example-item" onclick="useExample('${escapeHtml(query)}')">
                    <div class="example-category">${category}</div>
                    <div class="example-text">${escapeHtml(query)}</div>
                </div>
            `;
        });
    }

    examplesGrid.innerHTML = html;
}

// Use Example Query
function useExample(query) {
    queryInput.value = query;
    examplesSection.style.display = 'none';
    queryInput.focus();

    // Scroll to query input
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Copy SQL to Clipboard
function copySql() {
    const sql = sqlCode.textContent;

    navigator.clipboard.writeText(sql).then(() => {
        // Show success feedback
        const originalText = sqlCode.textContent;
        sqlCode.textContent = 'SQL copied to clipboard!';
        sqlCode.style.color = 'var(--secondary-color)';

        setTimeout(() => {
            sqlCode.textContent = originalText;
            sqlCode.style.color = '';
        }, 2000);
    }).catch(err => {
        showError('Failed to copy SQL');
        console.error('Copy failed:', err);
    });
}

// Clear All
function clearAll() {
    queryInput.value = '';
    sqlSection.style.display = 'none';
    resultsSection.style.display = 'none';
    examplesSection.style.display = 'none';
    document.getElementById('schemaSection').style.display = 'none';
    hideError();
    queryInput.focus();
}

// Show Error
function showError(message, suggestions = null) {
    errorText.innerHTML = message;

    if (suggestions && suggestions.length > 0) {
        errorText.innerHTML += '<br><br><strong>Try these instead:</strong><br>';
        suggestions.forEach(s => {
            errorText.innerHTML += `• ${escapeHtml(s)}<br>`;
        });
    }

    errorMessage.style.display = 'block';

    // Auto hide after 8 seconds
    setTimeout(() => {
        hideError();
    }, 8000);
}

// Hide Error
function hideError() {
    errorMessage.style.display = 'none';
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Show Visualization
function showVisualization(chartType) {
    if (!currentResults || currentResults.length === 0) {
        showError('No data to visualize. Please execute a query first.');
        return;
    }

    // Get viz section elements
    const vizSection = document.getElementById('vizSection');

    // Show visualization section
    vizSection.style.display = 'block';
    vizSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

    // Destroy previous chart if exists
    if (currentChart) {
        currentChart.destroy();
    }

    // Prepare data for chart
    const chartData = prepareChartData(currentResults, chartType);

    // Create new chart
    const ctx = document.getElementById('myChart').getContext('2d');
    currentChart = new Chart(ctx, chartData);
}

// Prepare Chart Data
function prepareChartData(results, chartType) {
    // Get first numeric column for values
    const columns = Object.keys(results[0]);
    const numericCols = columns.filter(col => {
        return typeof results[0][col] === 'number';
    });

    const labelCol = columns[0]; // First column as labels
    const valueCol = numericCols[0] || columns[1]; // First numeric column or second column

    const labels = results.map(row => String(row[labelCol])).slice(0, 20); // Limit to 20 items
    const data = results.map(row => {
        const val = row[valueCol];
        return typeof val === 'number' ? val : 0;
    }).slice(0, 20);

    const chartConfig = {
        type: chartType,
        data: {
            labels: labels,
            datasets: [{
                label: valueCol,
                data: data,
                backgroundColor: [
                    'rgba(99, 102, 241, 0.7)',
                    'rgba(16, 185, 129, 0.7)',
                    'rgba(245, 158, 11, 0.7)',
                    'rgba(239, 68, 68, 0.7)',
                    'rgba(139, 92, 246, 0.7)',
                    'rgba(236, 72, 153, 0.7)',
                    'rgba(14, 165, 233, 0.7)',
                    'rgba(34, 197, 94, 0.7)',
                ],
                borderColor: [
                    'rgba(99, 102, 241, 1)',
                    'rgba(16, 185, 129, 1)',
                    'rgba(245, 158, 11, 1)',
                    'rgba(239, 68, 68, 1)',
                    'rgba(139, 92, 246, 1)',
                    'rgba(236, 72, 153, 1)',
                    'rgba(14, 165, 233, 1)',
                    'rgba(34, 197, 94, 1)',
                ],
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {
                        color: '#f1f5f9'
                    }
                },
                title: {
                    display: true,
                    text: `${labelCol} vs ${valueCol}`,
                    color: '#f1f5f9',
                    font: {
                        size: 16
                    }
                }
            },
            scales: chartType !== 'pie' ? {
                x: {
                    ticks: { color: '#94a3b8' },
                    grid: { color: '#334155' }
                },
                y: {
                    ticks: { color: '#94a3b8' },
                    grid: { color: '#334155' }
                }
            } : {}
        }
    };

    return chartConfig;
}

// Close Visualization
function closeVisualization() {
    const vizSection = document.getElementById('vizSection');
    vizSection.style.display = 'none';

    if (currentChart) {
        currentChart.destroy();
        currentChart = null;
    }
}

// Update displayResults to store current results
const originalDisplayResults = displayResults;
displayResults = function(results, count) {
    currentResults = results;
    originalDisplayResults(results, count);
};

// ============================================================================
// EXPORT FUNCTIONALITY
// ============================================================================

function exportResults() {
    if (!currentResults || currentResults.length === 0) {
        alert('No data to export. Please run a query first.');
        return;
    }

    // Extract table name from SQL if available
    const sqlText = sqlCode.textContent || '';
    const fromMatch = sqlText.match(/FROM\s+(\w+)/i);
    if (fromMatch) {
        currentTableName = fromMatch[1];
    }

    // Show export modal
    DataExporter.showExportModal(currentResults, currentTableName);
}

// ============================================================================
// SAVED QUERIES
// ============================================================================

function saveCurrentQuery() {
    const naturalQuery = queryInput.value.trim();
    const sqlQuery = sqlCode.textContent || '';

    if (!naturalQuery) {
        alert('Please enter a query first');
        return;
    }

    if (!sqlQuery) {
        alert('Please execute the query first to generate SQL');
        return;
    }

    SavedQueriesManager.showSaveModal(naturalQuery, sqlQuery);
}

// Add save button to results (after successful query execution)
// This will be called from displayResults

// Keyboard Shortcuts Info
console.log('%cKeyboard Shortcuts:', 'font-weight: bold; font-size: 14px; color: #6366f1;');
console.log('Ctrl + Enter: Execute query');
console.log('%c\nVoice AI Database System v2.0\nWith Visualizations & Export - FREE Forever', 'color: #10b981; font-size: 12px;');
