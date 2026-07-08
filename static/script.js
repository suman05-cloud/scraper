document.addEventListener('DOMContentLoaded', () => {
    const chatForm = document.getElementById('chat-form');
    const queryInput = document.getElementById('query-input');
    const chatMessages = document.getElementById('chat-messages');
    const resultsPlaceholder = document.getElementById('results-placeholder');
    const resultsContent = document.getElementById('results-content');
    const productsGrid = document.getElementById('products-grid');
    const aiReportBody = document.getElementById('ai-report-body');
    const keyStatusIndicator = document.getElementById('key-status-indicator');
    const dataSourceBadge = document.getElementById('data-source-badge');
    const submitBtn = document.getElementById('submit-btn');

    // 1. Check AI & Key Status on Startup
    async function checkKeyStatus() {
        try {
            const response = await fetch('/api/status');
            const data = await response.json();
            
            const settingsTitleEl = document.querySelector('.sidebar-content .section-title:nth-of-type(2)');
            const modelValueEl = document.querySelector('.setting-item .value');
            const keyLabelEl = document.querySelector('.setting-item:nth-child(2) label');
            
            if (data.provider === 'ollama') {
                if (settingsTitleEl) settingsTitleEl.innerHTML = 'Local LLM Settings';
                if (modelValueEl) modelValueEl.textContent = data.model;
                if (keyLabelEl) keyLabelEl.innerHTML = '<i class="fa-solid fa-server"></i> Ollama Status';
                
                keyStatusIndicator.className = 'status-badge ok';
                keyStatusIndicator.innerHTML = '<i class="fa-solid fa-circle-check"></i> Connected';
            } else {
                if (settingsTitleEl) settingsTitleEl.innerHTML = 'OpenRouter Settings';
                if (modelValueEl) modelValueEl.textContent = data.model;
                if (keyLabelEl) keyLabelEl.innerHTML = '<i class="fa-solid fa-key"></i> Key Status';
                
                if (data.key_configured) {
                    keyStatusIndicator.className = 'status-badge ok';
                    keyStatusIndicator.innerHTML = '<i class="fa-solid fa-circle-check"></i> Active';
                } else {
                    keyStatusIndicator.className = 'status-badge missing';
                    keyStatusIndicator.innerHTML = '<i class="fa-solid fa-circle-exclamation"></i> Missing Key';
                }
            }
        } catch (e) {
            console.error('Failed to check API status:', e);
            keyStatusIndicator.className = 'status-badge missing';
            keyStatusIndicator.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> Error';
        }
    }

    checkKeyStatus();

    // 2. Chat Form Submit Handler
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const query = queryInput.value.trim();
        if (!query) return;

        // User message
        appendMessage('user', query);
        queryInput.value = '';
        
        // Disable input & button while loading
        queryInput.disabled = true;
        submitBtn.disabled = true;

        // Bot loading bubble
        const loaderId = appendLoadingBubble();
        
        // Prepare Right Results Pane
        resultsPlaceholder.style.display = 'none';
        resultsContent.style.display = 'block';
        renderSkeletons();
        aiReportBody.innerHTML = `
            <div class="skeleton-text long"></div>
            <div class="skeleton-text"></div>
            <div class="skeleton-text short"></div>
        `;

        try {
            // Fetch backend API
            const response = await fetch(`/api/suggest?q=${encodeURIComponent(query)}`);
            if (!response.ok) {
                throw new Error('API server returned an error');
            }
            const data = await response.json();

            // Remove loading bubble
            removeBubble(loaderId);

            // Display success message
            appendMessage('bot', `I have completed the search and compiled the comparison report for "${query}". Check the right panel!`);

            // Update badge showing source
            dataSourceBadge.style.display = 'inline-block';
            dataSourceBadge.innerHTML = `<i class="fa-solid fa-database"></i> ${data.source}`;

            // Render Products
            renderProducts(data.products);

            // Render AI Markdown analysis
            aiReportBody.innerHTML = marked.parse(data.analysis);

            // Check if key missing status changed
            if (data.key_missing) {
                keyStatusIndicator.className = 'status-badge missing';
                keyStatusIndicator.innerHTML = '<i class="fa-solid fa-circle-exclamation"></i> Missing Key';
            } else {
                checkKeyStatus();
            }

        } catch (error) {
            console.error(error);
            removeBubble(loaderId);
            appendMessage('bot', `Sorry, I encountered an error while searching. Please verify your connection or try again.`);
            
            // Restore placeholder on complete failure
            resultsPlaceholder.style.display = 'flex';
            resultsContent.style.display = 'none';
        } finally {
            // Re-enable form inputs
            queryInput.disabled = false;
            submitBtn.disabled = false;
            queryInput.focus();
            scrollToBottom();
        }
    });

    // Helper: Add text message to chat
    function appendMessage(sender, text) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;
        
        const avatar = document.createElement('div');
        avatar.className = 'avatar';
        avatar.innerHTML = sender === 'bot' ? '<i class="fa-solid fa-robot"></i>' : '<i class="fa-solid fa-user"></i>';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.innerHTML = `<p>${escapeHtml(text)}</p>`;
        
        messageDiv.appendChild(avatar);
        messageDiv.appendChild(contentDiv);
        chatMessages.appendChild(messageDiv);
        scrollToBottom();
    }

    // Helper: Add animated dots loading bubble
    function appendLoadingBubble() {
        const id = 'loader_' + Date.now();
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message bot';
        messageDiv.id = id;
        
        const avatar = document.createElement('div');
        avatar.className = 'avatar';
        avatar.innerHTML = '<i class="fa-solid fa-robot"></i>';
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.innerHTML = `
            <div class="loading-bubble">
                <div class="dot"></div>
                <div class="dot"></div>
                <div class="dot"></div>
            </div>
        `;
        
        messageDiv.appendChild(avatar);
        messageDiv.appendChild(contentDiv);
        chatMessages.appendChild(messageDiv);
        scrollToBottom();
        return id;
    }

    function removeBubble(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Render loading placeholders in grid
    function renderSkeletons() {
        productsGrid.innerHTML = '';
        for (let i = 0; i < 4; i++) {
            productsGrid.innerHTML += `
                <div class="skeleton-card">
                    <div>
                        <div class="skeleton-text long"></div>
                        <div class="skeleton-text short"></div>
                    </div>
                    <div class="skeleton-text" style="width: 40%; height: 16px;"></div>
                    <div class="skeleton-text" style="width: 100%; height: 32px; border-radius: 8px;"></div>
                </div>
            `;
        }
    }

    // Render extracted product list cards
    function renderProducts(products) {
        productsGrid.innerHTML = '';
        if (!products || products.length === 0) {
            productsGrid.innerHTML = '<div style="grid-column: 1/-1; text-align: center; color: var(--text-muted); padding: 2rem;">No products extracted from the listing.</div>';
            return;
        }

        products.forEach(p => {
            const card = document.createElement('div');
            card.className = 'product-card';
            
            card.innerHTML = `
                <div class="product-header">
                    <span class="product-title" title="${escapeHtml(p.title)}">${escapeHtml(p.title)}</span>
                </div>
                <div>
                    <div class="product-price">₹${p.price}</div>
                    <div class="product-rating">
                        <i class="fa-solid fa-star"></i> ${escapeHtml(p.rating)}
                    </div>
                </div>
                <a href="${p.link}" target="_blank" class="buy-btn">
                    <i class="fa-solid fa-arrow-up-right-from-square"></i> View Product
                </a>
            `;
            productsGrid.appendChild(card);
        });
    }

    // Utility: sanitize text outputs
    function escapeHtml(unsafe) {
        return unsafe
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }
});
