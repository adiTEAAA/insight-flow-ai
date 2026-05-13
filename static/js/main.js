document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const chatContainer = document.getElementById('chat-container');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const fileInfo = document.getElementById('file-info');
    const activeFilename = document.getElementById('active-filename');
    const exportBtn = document.getElementById('export-btn');

    let currentFile = null;
    // Generate a fresh session ID every page load — no history carryover
    const sessionId = 'sess_' + Math.random().toString(36).substr(2, 9);

    // --- File Upload Logic ---

    dropZone.addEventListener('click', () => fileInput.click());

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            uploadFile(e.target.files[0]);
        }
    });

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drop-zone--over');
    });

    ['dragleave', 'dragend'].forEach(type => {
        dropZone.addEventListener(type, () => {
            dropZone.classList.remove('drop-zone--over');
        });
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        if (e.dataTransfer.files.length) {
            uploadFile(e.dataTransfer.files[0]);
        }
        dropZone.classList.remove('drop-zone--over');
    });

    async function uploadFile(file) {
        if (!file.name.endsWith('.csv')) {
            addMessage('System', 'Please upload a CSV file.', 'ai-message');
            return;
        }

        const formData = new FormData();
        formData.append('file', file);

        addMessage('System', `Uploading ${file.name}...`, 'ai-message');

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();

            if (data.error) {
                addMessage('AI', `Error: ${data.error}`, 'ai-message');
            } else {
                currentFile = data.filename;
                fileInfo.classList.remove('hidden');
                activeFilename.textContent = `Active: ${data.filename}`;
                exportBtn.style.display = 'block';
                
                // Clear chat and load history
                chatContainer.innerHTML = '';
                addMessage('System', `Success! I've loaded ${data.filename}. Loading history...`, 'ai-message');
                loadHistory();
            }
        } catch (error) {
            addMessage('AI', 'Upload failed. Is the backend running?', 'ai-message');
        }
    }

    // --- Chat Logic ---

    function addMessage(sender, text, className) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${className}`;
        msgDiv.innerHTML = `<strong>${sender}:</strong> ${text}`;
        chatContainer.appendChild(msgDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
        
        // Remove welcome message if it exists
        const welcome = document.querySelector('.welcome-message');
        if (welcome) welcome.remove();
    }

    async function loadHistory() {
        try {
            const response = await fetch(`/history?session_id=${sessionId}&filename=${currentFile}`);
            const messages = await response.json();
            
            // Remove system message
            chatContainer.innerHTML = '';
            
            if (messages.length === 0) {
                addMessage('AI', `I'm ready! What would you like to know about the dataset?`, 'ai-message');
            } else {
                messages.forEach(msg => {
                    const className = msg.sender === 'You' ? 'user-message' : 'ai-message';
                    let formatted = msg.text
                        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                        .replace(/\*(.*?)\*/g, '<em>$1</em>')
                        .replace(/\n/g, '<br>');
                    addMessage(msg.sender, formatted, className);
                });
            }
        } catch (error) {
            console.error("Error loading history:", error);
        }
    }

    async function handleSend() {
        const text = userInput.value.trim();
        if (!text) return;

        if (!currentFile) {
            addMessage('AI', 'Please upload a dataset first!', 'ai-message');
            return;
        }

        addMessage('You', text, 'user-message');
        userInput.value = '';

        // Show loading state
        const loadingId = 'loading-' + Date.now();
        addMessage('AI', '<span class="loading">Thinking...</span>', `ai-message ${loadingId}`);

        try {
            const response = await fetch('/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    message: text,
                    filename: currentFile,
                    session_id: sessionId
                })
            });
            
            const data = await response.json();
            
            // Remove loading indicator
            const loadingMsg = document.getElementsByClassName(loadingId)[0];
            if (loadingMsg) loadingMsg.remove();

            if (data.error) {
                addMessage('AI', `Error: ${data.error}`, 'ai-message');
            } else {
                // Convert basic markdown to HTML for better display
                let formattedResponse = data.response
                    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                    .replace(/\*(.*?)\*/g, '<em>$1</em>')
                    .replace(/\n/g, '<br>');
                addMessage('AI', formattedResponse, 'ai-message');
            }
        } catch (error) {
            const loadingMsg = document.getElementsByClassName(loadingId)[0];
            if (loadingMsg) loadingMsg.remove();
            addMessage('AI', 'Error connecting to the AI server. Is the backend running?', 'ai-message');
        }
    }

    sendBtn.addEventListener('click', handleSend);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') handleSend();
    });

    exportBtn.addEventListener('click', () => {
        if (!currentFile) return;
        window.location.href = `/export?session_id=${sessionId}&filename=${currentFile}`;
    });
});
