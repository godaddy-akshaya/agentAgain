// Initialize Socket.IO connection
const socket = io();

// DOM Elements
const chatTab = document.getElementById('chat-tab');
const csvTab = document.getElementById('csv-tab');
const chatSection = document.getElementById('chat-section');
const csvSection = document.getElementById('csv-section');
const chatMessages = document.getElementById('chat-messages');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const uploadBox = document.getElementById('upload-box');
const fileInput = document.getElementById('file-input');
const analyzeBtn = document.getElementById('analyze-btn');
const generatedPrompts = document.getElementById('generated-prompts');
const analysisResults = document.getElementById('analysis-results');

// State
let isWaitingForResponse = false;
let currentPrompt = '';

// Tab Navigation
chatTab.addEventListener('click', () => {
    chatTab.classList.add('active');
    csvTab.classList.remove('active');
    chatSection.classList.add('active');
    csvSection.classList.remove('active');
});

csvTab.addEventListener('click', () => {
    csvTab.classList.add('active');
    chatTab.classList.remove('active');
    csvSection.classList.add('active');
    chatSection.classList.remove('active');
});

// Chat Functions
function addMessage(content, isUser = false, isError = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'user-message' : isError ? 'error-message' : 'assistant-message'}`;
    
    // Format the content
    if (isUser) {
        messageDiv.textContent = content;
    } else {
        // Convert line breaks to <br> tags and preserve formatting
        const formattedContent = content
            .split('\n')
            .map(line => {
                // Check if line is a numbered option
                if (line.match(/^\d+\.\s/)) {
                    return `<strong>${line}</strong>`;
                }
                // Check if line is a section header (all caps with optional dashes)
                else if (line.match(/^[A-Z\s-]+$/)) {
                    return `<h3>${line}</h3>`;
                }
                // Check if line starts with a bullet point
                else if (line.match(/^[-•]\s/)) {
                    return `<span class="bullet-point">${line}</span>`;
                }
                return line;
            })
            .join('<br>');
        
        messageDiv.innerHTML = formattedContent;
    }
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    // If it's an assistant message, enable the input field and button
    if (!isUser) {
        isWaitingForResponse = false;
        userInput.disabled = false;
        sendBtn.disabled = false;
        userInput.focus();
    }
}

function handleUserInput() {
    const message = userInput.value.trim();
    if (message && !isWaitingForResponse) {
        // Disable input while waiting for response
        isWaitingForResponse = true;
        userInput.disabled = true;
        sendBtn.disabled = true;
        userInput.value = ''; // Clear input immediately
        
        // Add user message and emit to socket
        addMessage(message, true);
        socket.emit('message', { data: message });
        
        // Show typing indicator immediately
        const typingDiv = document.createElement('div');
        typingDiv.className = 'typing-indicator';
        typingDiv.innerHTML = '<span>Assistant is typing</span><span class="dots"><span>.</span><span>.</span><span>.</span></span>';
        chatMessages.appendChild(typingDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}

// Event Listeners
userInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleUserInput();
    }
});

sendBtn.addEventListener('click', handleUserInput);

// Socket Events
socket.on('connect', () => {
    // Clear any existing messages
    chatMessages.innerHTML = '';
    // Reset progress steps
    updateProgressSteps('START');
    // Get initial message
    socket.emit('message', { data: '' });
});

// Handle typing indicator
socket.on('typing', (data) => {
    const existingIndicator = chatMessages.querySelector('.typing-indicator');
    if (data.status) {
        if (!existingIndicator) {
            const typingDiv = document.createElement('div');
            typingDiv.className = 'typing-indicator';
            typingDiv.innerHTML = '<span>Assistant is typing</span><span class="dots"><span>.</span><span>.</span><span>.</span></span>';
            chatMessages.appendChild(typingDiv);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
    } else if (existingIndicator) {
        existingIndicator.remove();
    }
});

// Function to update progress steps
function updateProgressSteps(stage) {
    const steps = document.querySelectorAll('.progress-step');
    const stageOrder = ['START', 'CONTEXT', 'OBJECTIVES', 'QUANTITATIVE', 'PRIORITIZATION', 'RECOMMENDATIONS', 'FORMAT', 'PROMPT_CREATION'];
    const currentIndex = stageOrder.indexOf(stage);
    
    steps.forEach((step, index) => {
        const stepStage = step.getAttribute('data-stage');
        if (stepStage === stage) {
            step.classList.add('active');
            step.classList.remove('completed');
        } else if (stageOrder.indexOf(stepStage) < currentIndex) {
            step.classList.add('completed');
            step.classList.remove('active');
        } else {
            step.classList.remove('active', 'completed');
        }
    });
}

socket.on('message', (msg) => {
    // Remove typing indicator
    const typingIndicator = chatMessages.querySelector('.typing-indicator');
    if (typingIndicator) {
        typingIndicator.remove();
    }
    
    // Check if the message is an error
    if (msg.error) {
        addMessage(`Error: ${msg.error}`, false, true);
        isWaitingForResponse = false;
        userInput.disabled = false;
        sendBtn.disabled = false;
        userInput.focus();
        return;
    }
    
    addMessage(msg.data);
    
    // Update progress based on message content
    if (msg.data.includes('Let\'s begin! First, I need to understand your analysis context')) {
        updateProgressSteps('CONTEXT');
    } else if (msg.data.includes('what are your specific analysis objectives?')) {
        updateProgressSteps('OBJECTIVES');
    } else if (msg.data.includes('what quantitative elements would you like tracked?')) {
        updateProgressSteps('QUANTITATIVE');
    } else if (msg.data.includes('how would you like issues to be identified and ranked?')) {
        updateProgressSteps('PRIORITIZATION');
    } else if (msg.data.includes('what are your requirements for recommendations?')) {
        updateProgressSteps('RECOMMENDATIONS');
    } else if (msg.data.includes('what are your output format preferences?')) {
        updateProgressSteps('FORMAT');
    } else if (msg.data.includes('Based on all the information')) {
        updateProgressSteps('PROMPT_CREATION');
        currentPrompt = msg.data;
        // Extract the prompt part
        const promptStart = msg.data.indexOf('ANALYSIS GOALS AND CONTEXT');
        const promptEnd = msg.data.indexOf('Now, please provide');
        if (promptStart !== -1 && promptEnd !== -1) {
            const prompt = msg.data.substring(promptStart, promptEnd).trim();
            generatedPrompts.style.display = 'block';
            generatedPrompts.innerHTML = `<pre>${prompt}</pre>`;
        }
    }
    
    // Check for specific prompts that require numeric input
    if (msg.data.includes('Please respond with') && 
        (msg.data.includes("'1' or '2'") || msg.data.includes("'1', '2', or '3'"))) {
        userInput.setAttribute('pattern', '[1-3]');
        userInput.setAttribute('title', 'Please enter a valid number from the options provided');
    } else {
        userInput.removeAttribute('pattern');
        userInput.removeAttribute('title');
    }
});

// File Upload Handling
uploadBox.addEventListener('click', () => {
    fileInput.click();
});

uploadBox.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadBox.style.borderColor = '#1a73e8';
});

uploadBox.addEventListener('dragleave', () => {
    uploadBox.style.borderColor = '#ddd';
});

uploadBox.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadBox.style.borderColor = '#ddd';
    const file = e.dataTransfer.files[0];
    if (file && file.name.endsWith('.csv')) {
        handleFileUpload(file);
    }
});

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        handleFileUpload(file);
    }
});

function handleFileUpload(file) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('prompt', currentPrompt);
    
    analyzeBtn.disabled = false;
    uploadBox.querySelector('p').textContent = `Selected: ${file.name}`;
}

analyzeBtn.addEventListener('click', () => {
    if (!fileInput.files[0]) return;
    
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    formData.append('prompt', currentPrompt);
    
    // Show loading state
    analysisResults.style.display = 'block';
    analysisResults.innerHTML = '<div class="loading">Analyzing data...</div>';
    
    fetch('/api/analyze', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(data => {
                throw new Error(data.error || `HTTP error! status: ${response.status}`);
            });
        }
        return response.json();
    })
    .then(data => {
        if (data.error) {
            throw new Error(data.error);
        }
        
        const analysis = data.analysis;
        const summaryHtml = `
            <h2>Analysis Results</h2>
            
            <div class="analysis-section">
                <h3>Overview</h3>
                <p>Total conversations analyzed: ${analysis.total_conversations}</p>
            </div>
            
            <div class="analysis-section">
                <h3>Category Distribution</h3>
                <ul>
                    ${Object.entries(analysis.overall_analysis.categories_distribution).map(([category, data]) => 
                        `<li>${category}: ${data.count} conversations (${data.percentage.toFixed(1)}%)</li>`
                    ).join('')}
                </ul>
            </div>
            
            ${analysis.recommendations.length > 0 ? `
                <div class="analysis-section">
                    <h3>Recommendations</h3>
                    <ul>
                        ${analysis.recommendations.map(rec => `<li>${rec}</li>`).join('')}
                    </ul>
                </div>
            ` : ''}
            
            <div class="analysis-section">
                <h3>Detailed Analysis</h3>
                <div class="summaries-list">
                    ${analysis.summaries_analyzed.map((item, index) => `
                        <details>
                            <summary>Conversation ${index + 1}</summary>
                            <div class="summary-content">
                                <p><strong>Original Summary:</strong></p>
                                <p>${item.summary}</p>
                                <p><strong>Analysis:</strong></p>
                                <p>${item.analysis}</p>
                            </div>
                        </details>
                    `).join('')}
                </div>
            </div>
            
            <div class="analysis-section">
                <h3>Analysis Prompt Used</h3>
                <pre>${analysis.prompt_used}</pre>
            </div>
        `;
        
        analysisResults.innerHTML = summaryHtml;
        uploadBox.querySelector('p').textContent = `Analysis complete: ${fileInput.files[0].name}`;
        uploadBox.style.borderColor = '#4CAF50'; // Success state
    })
    .catch(error => {
        console.error('Error:', error);
        analysisResults.innerHTML = `<p class="error">Error: ${error.message || 'Failed to analyze file. Please try again.'}</p>`;
        uploadBox.querySelector('p').textContent = 'Drag & drop your CSV file here or';
        uploadBox.style.borderColor = '#f44336'; // Error state
    });
});