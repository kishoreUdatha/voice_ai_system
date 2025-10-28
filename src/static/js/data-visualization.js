/**
 * Data Visualization and Pagination Module
 * Handles charts, graphs, and paginated table display
 */

// Global state for pagination and visualization
let currentPage = 1;
let rowsPerPage = 25;
let totalRows = 0;
let allResultsData = [];
let currentChart = null;
let currentChartType = 'bar';

// ============================================================================
// PAGINATION
// ============================================================================

function initializePagination(data) {
    allResultsData = data;
    totalRows = data.length;
    currentPage = 1;

    console.log('[DEBUG] Initializing pagination:', {
        totalRows,
        rowsPerPage,
        totalPages: Math.ceil(totalRows / rowsPerPage)
    });

    // Show pagination controls if there are enough rows
    const paginationContainer = document.getElementById('paginationContainer');
    if (paginationContainer) {
        paginationContainer.style.display = totalRows > 10 ? 'flex' : 'none';
    }

    updatePaginationInfo();
    displayPageData();
}

function updatePaginationInfo() {
    const totalPages = Math.ceil(totalRows / rowsPerPage);
    const startRow = ((currentPage - 1) * rowsPerPage) + 1;
    const endRow = Math.min(currentPage * rowsPerPage, totalRows);

    // Update pagination info text
    const paginationInfo = document.getElementById('paginationInfo');
    if (paginationInfo) {
        paginationInfo.textContent = `Showing ${startRow}-${endRow} of ${totalRows} rows`;
    }

    // Update page indicator
    const pageIndicator = document.getElementById('pageIndicator');
    if (pageIndicator) {
        pageIndicator.textContent = `Page ${currentPage} of ${totalPages}`;
    }

    // Enable/disable navigation buttons
    updatePaginationButtons(totalPages);
}

function updatePaginationButtons(totalPages) {
    const firstBtn = document.getElementById('firstPageBtn');
    const prevBtn = document.getElementById('prevPageBtn');
    const nextBtn = document.getElementById('nextPageBtn');
    const lastBtn = document.getElementById('lastPageBtn');

    if (firstBtn) firstBtn.disabled = currentPage === 1;
    if (prevBtn) prevBtn.disabled = currentPage === 1;
    if (nextBtn) nextBtn.disabled = currentPage === totalPages;
    if (lastBtn) lastBtn.disabled = currentPage === totalPages;
}

function displayPageData() {
    const startIdx = (currentPage - 1) * rowsPerPage;
    const endIdx = Math.min(startIdx + rowsPerPage, totalRows);
    const pageData = allResultsData.slice(startIdx, endIdx);

    // Display the page data in the table
    const tbody = document.getElementById('resultsTableBody');
    if (!tbody || pageData.length === 0) return;

    tbody.innerHTML = pageData.map(row => {
        const cells = Object.values(row).map(value =>
            `<td>${value !== null && value !== undefined ? value : '<span class="null-value">NULL</span>'}</td>`
        ).join('');
        return `<tr>${cells}</tr>`;
    }).join('');
}

function goToPage(page) {
    const totalPages = Math.ceil(totalRows / rowsPerPage);
    currentPage = Math.max(1, Math.min(page, totalPages));
    updatePaginationInfo();
    displayPageData();
}

function changeRowsPerPage(rows) {
    rowsPerPage = rows === 'all' ? totalRows : parseInt(rows);
    currentPage = 1;
    updatePaginationInfo();
    displayPageData();
}

// ============================================================================
// DATA VISUALIZATION / CHARTS
// ============================================================================

function analyzeDataForCharts(data) {
    if (!data || data.length === 0) return null;

    const columns = Object.keys(data[0]);
    const analysis = {};

    columns.forEach(col => {
        const values = data.map(row => row[col]);
        const nonNullValues = values.filter(v => v !== null && v !== undefined);

        // Detect data type
        const isNumeric = nonNullValues.every(v => !isNaN(parseFloat(v)));
        const isDate = nonNullValues.some(v => !isNaN(Date.parse(v)));
        const uniqueCount = new Set(nonNullValues).size;

        analysis[col] = {
            type: isNumeric ? 'numeric' : (isDate ? 'date' : 'categorical'),
            uniqueCount,
            sampleValues: nonNullValues.slice(0, 5),
            isNumericallyViable: isNumeric,
            isCategoricalViable: uniqueCount <= 50 && uniqueCount > 1
        };
    });

    console.log('[DEBUG] Data analysis for charts:', analysis);
    return analysis;
}

function populateChartAxisOptions(data) {
    const analysis = analyzeDataForCharts(data);
    if (!analysis) return;

    const xAxisSelect = document.getElementById('xAxisColumn');
    const yAxisSelect = document.getElementById('yAxisColumn');

    if (!xAxisSelect || !yAxisSelect) return;

    // Clear existing options
    xAxisSelect.innerHTML = '<option value="">Select X-Axis...</option>';
    yAxisSelect.innerHTML = '<option value="">Select Y-Axis...</option>';

    // Populate with viable columns
    Object.entries(analysis).forEach(([col, info]) => {
        // X-axis: good for categorical or date data
        if (info.isCategoricalViable || info.type === 'date') {
            const option = document.createElement('option');
            option.value = col;
            option.textContent = `${col} (${info.type})`;
            xAxisSelect.appendChild(option);
        }

        // Y-axis: good for numeric data
        if (info.isNumericallyViable) {
            const option = document.createElement('option');
            option.value = col;
            option.textContent = `${col} (numeric)`;
            yAxisSelect.appendChild(option);
        }
    });
}

function generateChart(xColumn, yColumn, chartType = 'bar') {
    if (!xColumn || !yColumn) {
        alert('Please select both X and Y axis columns');
        return;
    }

    // Aggregate data by X column
    const aggregatedData = {};
    allResultsData.forEach(row => {
        const xValue = row[xColumn];
        const yValue = parseFloat(row[yColumn]);

        if (xValue !== null && xValue !== undefined && !isNaN(yValue)) {
            if (!aggregatedData[xValue]) {
                aggregatedData[xValue] = [];
            }
            aggregatedData[xValue].push(yValue);
        }
    });

    // Calculate averages
    const labels = Object.keys(aggregatedData);
    const data = labels.map(label => {
        const values = aggregatedData[label];
        return values.reduce((a, b) => a + b, 0) / values.length;
    });

    // Limit to top 20 for readability
    if (labels.length > 20) {
        const sorted = labels.map((label, i) => ({ label, value: data[i] }))
            .sort((a, b) => b.value - a.value)
            .slice(0, 20);
        labels.length = 0;
        data.length = 0;
        sorted.forEach(item => {
            labels.push(item.label);
            data.push(item.value);
        });
    }

    renderChart(labels, data, xColumn, yColumn, chartType);
}

function renderChart(labels, data, xLabel, yLabel, chartType) {
    const canvas = document.getElementById('resultsChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');

    // Destroy existing chart
    if (currentChart) {
        currentChart.destroy();
    }

    // Color schemes
    const colors = {
        primary: 'rgba(99, 102, 241, 0.8)',
        success: 'rgba(16, 185, 129, 0.8)',
        warning: 'rgba(245, 158, 11, 0.8)',
        danger: 'rgba(239, 68, 68, 0.8)',
        info: 'rgba(59, 130, 246, 0.8)'
    };

    const backgroundColors = [
        'rgba(99, 102, 241, 0.6)',
        'rgba(16, 185, 129, 0.6)',
        'rgba(245, 158, 11, 0.6)',
        'rgba(239, 68, 68, 0.6)',
        'rgba(59, 130, 246, 0.6)',
        'rgba(139, 92, 246, 0.6)',
        'rgba(236, 72, 153, 0.6)',
        'rgba(20, 184, 166, 0.6)'
    ];

    const config = {
        type: chartType,
        data: {
            labels: labels,
            datasets: [{
                label: yLabel,
                data: data,
                backgroundColor: chartType === 'pie' || chartType === 'doughnut'
                    ? backgroundColors.slice(0, data.length)
                    : colors.primary,
                borderColor: chartType === 'line' ? colors.primary : 'rgba(255, 255, 255, 0.8)',
                borderWidth: chartType === 'line' ? 3 : 1,
                tension: chartType === 'line' ? 0.4 : 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: chartType === 'pie' || chartType === 'doughnut',
                    position: 'right',
                    labels: {
                        color: '#E5E7EB',
                        font: {
                            size: 12
                        }
                    }
                },
                title: {
                    display: true,
                    text: `${yLabel} by ${xLabel}`,
                    color: '#F9FAFB',
                    font: {
                        size: 16,
                        weight: 'bold'
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(17, 24, 39, 0.95)',
                    titleColor: '#F9FAFB',
                    bodyColor: '#E5E7EB',
                    borderColor: 'rgba(99, 102, 241, 0.5)',
                    borderWidth: 1,
                    padding: 12,
                    displayColors: true
                }
            },
            scales: chartType !== 'pie' && chartType !== 'doughnut' ? {
                x: {
                    ticks: {
                        color: '#9CA3AF',
                        maxRotation: 45,
                        minRotation: 0
                    },
                    grid: {
                        color: 'rgba(75, 85, 99, 0.3)'
                    }
                },
                y: {
                    ticks: {
                        color: '#9CA3AF'
                    },
                    grid: {
                        color: 'rgba(75, 85, 99, 0.3)'
                    }
                }
            } : undefined
        }
    };

    currentChart = new Chart(ctx, config);
    console.log('[DEBUG] Chart rendered:', chartType, 'with', data.length, 'data points');
}

// ============================================================================
// VIEW MANAGEMENT
// ============================================================================

function switchView(view) {
    const tableView = document.getElementById('tableView');
    const chartView = document.getElementById('chartView');
    const tableBtn = document.getElementById('tableViewBtn');
    const chartBtn = document.getElementById('chartViewBtn');

    if (view === 'table') {
        if (tableView) tableView.style.display = 'block';
        if (chartView) chartView.style.display = 'none';
        if (tableBtn) tableBtn.classList.add('active');
        if (chartBtn) chartBtn.classList.remove('active');
    } else {
        if (tableView) tableView.style.display = 'none';
        if (chartView) chartView.style.display = 'block';
        if (tableBtn) tableBtn.classList.remove('active');
        if (chartBtn) chartBtn.classList.add('active');

        // Populate chart options when switching to chart view
        populateChartAxisOptions(allResultsData);
    }
}

function switchChartType(type) {
    currentChartType = type;

    // Update active button
    document.querySelectorAll('.chart-type-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelector(`[data-chart="${type}"]`)?.classList.add('active');

    // Regenerate chart if axes are selected
    const xColumn = document.getElementById('xAxisColumn')?.value;
    const yColumn = document.getElementById('yAxisColumn')?.value;

    if (xColumn && yColumn) {
        generateChart(xColumn, yColumn, type);
    }
}

// ============================================================================
// EVENT LISTENERS
// ============================================================================

function initializeDataVisualization() {
    console.log('[DEBUG] Initializing data visualization module');

    // Pagination controls
    const firstPageBtn = document.getElementById('firstPageBtn');
    if (firstPageBtn) {
        firstPageBtn.addEventListener('click', () => goToPage(1));
    }

    const prevPageBtn = document.getElementById('prevPageBtn');
    if (prevPageBtn) {
        prevPageBtn.addEventListener('click', () => goToPage(currentPage - 1));
    }

    const nextPageBtn = document.getElementById('nextPageBtn');
    if (nextPageBtn) {
        nextPageBtn.addEventListener('click', () => goToPage(currentPage + 1));
    }

    const lastPageBtn = document.getElementById('lastPageBtn');
    if (lastPageBtn) {
        lastPageBtn.addEventListener('click', () => {
            const totalPages = Math.ceil(totalRows / rowsPerPage);
            goToPage(totalPages);
        });
    }

    const rowsPerPageSelect = document.getElementById('rowsPerPage');
    if (rowsPerPageSelect) {
        rowsPerPageSelect.addEventListener('change', (e) => {
            changeRowsPerPage(e.target.value);
        });
    }

    // View toggle
    const tableViewBtn = document.getElementById('tableViewBtn');
    if (tableViewBtn) {
        tableViewBtn.addEventListener('click', () => switchView('table'));
    }

    const chartViewBtn = document.getElementById('chartViewBtn');
    if (chartViewBtn) {
        chartViewBtn.addEventListener('click', () => switchView('chart'));
    }

    // Chart type buttons
    document.querySelectorAll('.chart-type-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const chartType = btn.dataset.chart;
            switchChartType(chartType);
        });
    });

    // Generate chart button
    const generateChartBtn = document.getElementById('generateChartBtn');
    if (generateChartBtn) {
        generateChartBtn.addEventListener('click', () => {
            const xColumn = document.getElementById('xAxisColumn')?.value;
            const yColumn = document.getElementById('yAxisColumn')?.value;
            generateChart(xColumn, yColumn, currentChartType);
        });
    }

    console.log('[DEBUG] Data visualization module initialized');
}

// Export functions for use in main dashboard
window.dataVisualization = {
    initializePagination,
    populateChartAxisOptions,
    generateChart,
    switchView,
    initializeDataVisualization
};
