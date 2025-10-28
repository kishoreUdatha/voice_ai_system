/**
 * UI Utilities for Voice AI Database System
 * Provides toast notifications, loading spinners, and other UI enhancements
 */

// ============================================================================
// TOAST NOTIFICATIONS
// ============================================================================

let toastContainer = null;
let toastId = 0;

/**
 * Initialize toast container
 */
function initToasts() {
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.className = 'toast-container';
        document.body.appendChild(toastContainer);
    }
}

/**
 * Show a toast notification
 * @param {string} message - Main message to display
 * @param {string} type - Type of toast (success, error, warning, info)
 * @param {string} title - Optional title
 * @param {number} duration - Duration in milliseconds (default: 5000)
 */
function showToast(message, type = 'info', title = null, duration = 5000) {
    initToasts();

    const id = ++toastId;
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.dataset.toastId = id;

    // Icon based on type
    const icons = {
        success: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>',
        error: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line></svg>',
        warning: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>',
        info: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>'
    };

    // Default titles
    const titles = {
        success: title || 'Success',
        error: title || 'Error',
        warning: title || 'Warning',
        info: title || 'Info'
    };

    toast.innerHTML = `
        <div class="toast-icon">${icons[type] || icons.info}</div>
        <div class="toast-content">
            <div class="toast-title">${titles[type]}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button class="toast-close" onclick="closeToast(${id})">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="18" y1="6" x2="6" y2="18"></line>
                <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
        </button>
        <div class="toast-progress"></div>
    `;

    toastContainer.appendChild(toast);

    // Auto remove after duration
    if (duration > 0) {
        setTimeout(() => closeToast(id), duration);
    }

    return id;
}

/**
 * Close a specific toast
 */
function closeToast(id) {
    const toast = document.querySelector(`[data-toast-id="${id}"]`);
    if (toast) {
        toast.classList.add('hiding');
        setTimeout(() => toast.remove(), 300);
    }
}

/**
 * Close all toasts
 */
function closeAllToasts() {
    if (toastContainer) {
        toastContainer.innerHTML = '';
    }
}

// ============================================================================
// LOADING SPINNER
// ============================================================================

let loadingOverlay = null;

/**
 * Show loading spinner
 * @param {string} text - Loading message
 * @param {string} subtext - Optional subtext
 */
function showLoading(text = 'Loading...', subtext = '') {
    if (!loadingOverlay) {
        loadingOverlay = document.createElement('div');
        loadingOverlay.className = 'loading-overlay';
        loadingOverlay.innerHTML = `
            <div class="loading-spinner">
                <div class="spinner"></div>
                <div class="loading-text"></div>
                <div class="loading-subtext"></div>
            </div>
        `;
        document.body.appendChild(loadingOverlay);
    }

    loadingOverlay.querySelector('.loading-text').textContent = text;
    loadingOverlay.querySelector('.loading-subtext').textContent = subtext;
    loadingOverlay.classList.remove('hidden');

    // Disable scrolling when loading
    document.body.style.overflow = 'hidden';
}

/**
 * Hide loading spinner
 */
function hideLoading() {
    if (loadingOverlay) {
        loadingOverlay.classList.add('hidden');
        document.body.style.overflow = '';
    }
}

/**
 * Update loading text
 */
function updateLoadingText(text, subtext = '') {
    if (loadingOverlay) {
        loadingOverlay.querySelector('.loading-text').textContent = text;
        loadingOverlay.querySelector('.loading-subtext').textContent = subtext;
    }
}

// ============================================================================
// BUTTON LOADING STATE
// ============================================================================

/**
 * Set button to loading state
 * @param {HTMLElement} button - Button element
 * @param {string} loadingText - Optional text to show while loading
 */
function setButtonLoading(button, loadingText = null) {
    if (!button) return;

    button.disabled = true;
    button.classList.add('btn-loading');

    if (loadingText) {
        button.dataset.originalText = button.textContent;
        button.textContent = loadingText;
    }
}

/**
 * Remove loading state from button
 * @param {HTMLElement} button - Button element
 */
function removeButtonLoading(button) {
    if (!button) return;

    button.disabled = false;
    button.classList.remove('btn-loading');

    if (button.dataset.originalText) {
        button.textContent = button.dataset.originalText;
        delete button.dataset.originalText;
    }
}

// ============================================================================
// EMPTY STATES
// ============================================================================

/**
 * Create an empty state component
 * @param {Object} options - Configuration options
 * @returns {HTMLElement} - Empty state element
 */
function createEmptyState(options = {}) {
    const {
        icon = 'inbox',
        title = 'No data found',
        message = 'Get started by creating something new',
        actions = [],
        className = ''
    } = options;

    const icons = {
        inbox: '<svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12"></polyline><path d="M5.45 5.11L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"></path></svg>',
        search: '<svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"></circle><path d="m21 21-4.35-4.35"></path></svg>',
        database: '<svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="9" ry="3"></ellipse><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path></svg>',
        chart: '<svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><line x1="12" y1="20" x2="12" y2="10"></line><line x1="18" y1="20" x2="18" y2="4"></line><line x1="6" y1="20" x2="6" y2="16"></line></svg>',
        clock: '<svg fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline></svg>'
    };

    const emptyState = document.createElement('div');
    emptyState.className = `empty-state ${className}`;

    emptyState.innerHTML = `
        <div class="empty-state-icon">${icons[icon] || icons.inbox}</div>
        <h3 class="empty-state-title">${title}</h3>
        <p class="empty-state-message">${message}</p>
        ${actions.length > 0 ? '<div class="empty-state-actions"></div>' : ''}
    `;

    if (actions.length > 0) {
        const actionsContainer = emptyState.querySelector('.empty-state-actions');
        actions.forEach(action => {
            const button = document.createElement('button');
            button.className = action.primary ? 'btn-primary' : 'btn-secondary';
            button.textContent = action.text;
            button.onclick = action.onClick;
            actionsContainer.appendChild(button);
        });
    }

    return emptyState;
}

/**
 * Show empty state in a container
 */
function showEmptyState(container, options) {
    if (typeof container === 'string') {
        container = document.querySelector(container);
    }

    if (!container) return;

    // Remove existing content
    container.innerHTML = '';

    // Add empty state
    container.appendChild(createEmptyState(options));
}

// ============================================================================
// ERROR HANDLING
// ============================================================================

/**
 * Format user-friendly error messages
 */
function formatErrorMessage(error) {
    // Common error patterns and their user-friendly messages
    const errorPatterns = {
        'ModuleNotFoundError': 'Setup incomplete. Please run setup_production.bat to install required components.',
        'Network request failed': 'Unable to connect. Please check your internet connection.',
        'Unauthorized': 'Your session has expired. Please log in again.',
        '403': 'You don\'t have permission to perform this action.',
        '404': 'The requested resource was not found.',
        '500': 'Server error occurred. Please try again later.',
        'timeout': 'The request took too long. Please try again.',
        'ECONNREFUSED': 'Unable to connect to the database. Please check your connection settings.',
        'Validation failed': 'Please check your input and try again.',
        'Database connection': 'Database connection failed. Please verify your credentials.'
    };

    let message = error;
    if (error instanceof Error) {
        message = error.message;
    }

    // Check for pattern matches
    for (const [pattern, friendlyMessage] of Object.entries(errorPatterns)) {
        if (message.includes(pattern)) {
            return friendlyMessage;
        }
    }

    // Generic error message
    return 'An unexpected error occurred. Please try again.';
}

/**
 * Handle and display errors
 */
function handleError(error, context = '') {
    console.error(`Error ${context}:`, error);

    const friendlyMessage = formatErrorMessage(error);
    const fullMessage = context ? `${context}: ${friendlyMessage}` : friendlyMessage;

    showToast(fullMessage, 'error', 'Error');
}

// ============================================================================
// FORM VALIDATION
// ============================================================================

/**
 * Add error to form field
 */
function showFieldError(fieldId, message) {
    const field = document.getElementById(fieldId);
    if (!field) return;

    const formGroup = field.closest('.form-group');
    if (formGroup) {
        formGroup.classList.add('has-error');

        let errorElement = formGroup.querySelector('.form-error');
        if (!errorElement) {
            errorElement = document.createElement('div');
            errorElement.className = 'form-error';
            field.parentNode.appendChild(errorElement);
        }
        errorElement.textContent = message;
    }
}

/**
 * Clear field error
 */
function clearFieldError(fieldId) {
    const field = document.getElementById(fieldId);
    if (!field) return;

    const formGroup = field.closest('.form-group');
    if (formGroup) {
        formGroup.classList.remove('has-error');
        const errorElement = formGroup.querySelector('.form-error');
        if (errorElement) {
            errorElement.textContent = '';
        }
    }
}

/**
 * Clear all form errors
 */
function clearFormErrors(formId) {
    const form = document.getElementById(formId);
    if (!form) return;

    form.querySelectorAll('.has-error').forEach(group => {
        group.classList.remove('has-error');
    });

    form.querySelectorAll('.form-error').forEach(error => {
        error.textContent = '';
    });
}

// ============================================================================
// WELCOME MODAL (for first-time users)
// ============================================================================

/**
 * Show welcome modal for first-time users
 */
function showWelcomeModal() {
    // Check if user has seen welcome modal
    const hasSeenWelcome = localStorage.getItem('hasSeenWelcome');
    if (hasSeenWelcome) return;

    const modal = document.createElement('div');
    modal.className = 'welcome-modal';
    modal.innerHTML = `
        <div class="welcome-content">
            <div class="welcome-header">
                <div class="welcome-icon">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
                        <polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline>
                        <line x1="12" y1="22.08" x2="12" y2="12"></line>
                    </svg>
                </div>
                <h2 class="welcome-title">Welcome to Voice AI Database</h2>
                <p class="welcome-subtitle">Let's get you started with your intelligent database assistant</p>
            </div>
            <div class="welcome-body">
                <div class="welcome-steps">
                    <div class="welcome-step">
                        <div class="step-number">1</div>
                        <div class="step-content">
                            <h3>Connect Your Database</h3>
                            <p>Navigate to the Databases section to add your database connections. We support MySQL, PostgreSQL, and SQLite.</p>
                        </div>
                    </div>
                    <div class="welcome-step">
                        <div class="step-number">2</div>
                        <div class="step-content">
                            <h3>Ask Natural Language Questions</h3>
                            <p>Simply type or speak your queries in plain English. Our AI will convert them to SQL automatically.</p>
                        </div>
                    </div>
                    <div class="welcome-step">
                        <div class="step-number">3</div>
                        <div class="step-content">
                            <h3>Create Dashboards & Schedules</h3>
                            <p>Build visual dashboards, save queries as templates, and schedule automated reports via email.</p>
                        </div>
                    </div>
                </div>
            </div>
            <div class="welcome-footer">
                <button class="btn-secondary" onclick="skipWelcome()">Skip Tour</button>
                <button class="btn-primary" onclick="closeWelcomeModal()">Get Started</button>
            </div>
        </div>
    `;

    document.body.appendChild(modal);

    // Prevent scrolling
    document.body.style.overflow = 'hidden';
}

/**
 * Close welcome modal
 */
function closeWelcomeModal() {
    const modal = document.querySelector('.welcome-modal');
    if (modal) {
        modal.remove();
        document.body.style.overflow = '';
        localStorage.setItem('hasSeenWelcome', 'true');
        showToast('Welcome aboard! Start by connecting a database or exploring the features.', 'success', 'Let\'s Begin!');
    }
}

/**
 * Skip welcome tour
 */
function skipWelcome() {
    localStorage.setItem('hasSeenWelcome', 'true');
    closeWelcomeModal();
}

// ============================================================================
// UTILITIES
// ============================================================================

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Format date/time
 */
function formatDateTime(dateString) {
    if (!dateString) return 'N/A';

    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins} minute${diffMins === 1 ? '' : 's'} ago`;
    if (diffHours < 24) return `${diffHours} hour${diffHours === 1 ? '' : 's'} ago`;
    if (diffDays < 7) return `${diffDays} day${diffDays === 1 ? '' : 's'} ago`;

    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
}

/**
 * Debounce function
 */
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
// INITIALIZATION
// ============================================================================

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', function() {
    // Initialize toast container
    initToasts();

    // Show welcome modal for first-time users
    // Uncomment the next line to enable welcome modal
    // setTimeout(showWelcomeModal, 500);

    console.log('[UI Utils] Initialized successfully');
});

// Export functions for global use
window.showToast = showToast;
window.closeToast = closeToast;
window.closeAllToasts = closeAllToasts;
window.showLoading = showLoading;
window.hideLoading = hideLoading;
window.updateLoadingText = updateLoadingText;
window.setButtonLoading = setButtonLoading;
window.removeButtonLoading = removeButtonLoading;
window.createEmptyState = createEmptyState;
window.showEmptyState = showEmptyState;
window.formatErrorMessage = formatErrorMessage;
window.handleError = handleError;
window.showFieldError = showFieldError;
window.clearFieldError = clearFieldError;
window.clearFormErrors = clearFormErrors;
window.showWelcomeModal = showWelcomeModal;
window.closeWelcomeModal = closeWelcomeModal;
window.skipWelcome = skipWelcome;
window.escapeHtml = escapeHtml;
window.formatDateTime = formatDateTime;
window.debounce = debounce;
