// DOM 요소
const chatMessages = document.getElementById('chat-messages');
const messageInput = document.getElementById('message-input');
const sendButton = document.getElementById('send-button');
const chatForm = document.getElementById('chat-form');
const connectionStatus = document.getElementById('connection-status');
const toolsList = document.getElementById('tools-list');

// 상태 관리
let isLoading = false;

// 초기화
document.addEventListener('DOMContentLoaded', function() {
    checkConnectionStatus();
    loadTools();
    
    // 빠른 예시 버튼 이벤트
    document.querySelectorAll('.quick-example').forEach(button => {
        button.addEventListener('click', function() {
            const message = this.getAttribute('data-message');
            messageInput.value = message;
            sendMessage();
        });
    });
    
    // 폼 제출 이벤트
    chatForm.addEventListener('submit', function(e) {
        e.preventDefault();
        sendMessage();
    });
    
    // 엔터 키 이벤트
    messageInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
});

// 연결 상태 확인
async function checkConnectionStatus() {
    try {
        const response = await fetch('/health/');
        const data = await response.json();
        
        updateConnectionStatus(data);
    } catch (error) {
        console.error('연결 상태 확인 실패:', error);
        updateConnectionStatus({ status: 'error', error: error.message });
    }
}

// 연결 상태 업데이트
function updateConnectionStatus(data) {
    let statusHtml = '';
    
    if (data.status === 'healthy') {
        statusHtml = `
            <div class="d-flex align-items-center status-healthy">
                <i class="bi bi-check-circle-fill me-2"></i>
                <span>연결됨</span>
            </div>
            <small class="text-muted">
                LLM: ${data.components?.llm?.provider || 'Unknown'}<br>
                MCP: ${data.components?.mcp_server?.status || 'Unknown'}
            </small>
        `;
    } else {
        statusHtml = `
            <div class="d-flex align-items-center status-unhealthy">
                <i class="bi bi-x-circle-fill me-2"></i>
                <span>연결 실패</span>
            </div>
            <small class="text-muted">${data.error || '알 수 없는 오류'}</small>
        `;
    }
    
    connectionStatus.innerHTML = statusHtml;
}

// 도구 목록 로드
async function loadTools() {
    try {
        const response = await fetch('/tools/');
        const data = await response.json();
        
        updateToolsList(data.tools);
    } catch (error) {
        console.error('도구 목록 로드 실패:', error);
        toolsList.innerHTML = `
            <div class="text-danger">
                <i class="bi bi-exclamation-triangle me-1"></i>
                로드 실패
            </div>
        `;
    }
}

// 도구 목록 업데이트
function updateToolsList(tools) {
    if (!tools || tools.length === 0) {
        toolsList.innerHTML = '<div class="text-muted">사용 가능한 도구가 없습니다.</div>';
        return;
    }
    
    const toolsHtml = tools.slice(0, 5).map(tool => `
        <div class="tool-item">
            <div class="tool-name">${tool.name}</div>
            <div class="tool-description">${tool.description || '설명 없음'}</div>
        </div>
    `).join('');
    
    toolsList.innerHTML = toolsHtml;
    
    if (tools.length > 5) {
        toolsList.innerHTML += `<div class="text-muted mt-2">... 외 ${tools.length - 5}개</div>`;
    }
}

// 메시지 전송
async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message || isLoading) return;
    
    // UI 상태 업데이트
    isLoading = true;
    updateSendButton();
    
    // 사용자 메시지 추가
    addMessage(message, 'user');
    messageInput.value = '';
    
    // 로딩 메시지 추가
    const loadingId = addLoadingMessage();
    
    try {
        const response = await fetch('/chat/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: message })
        });
        
        const data = await response.json();
        
        // 로딩 메시지 제거
        removeMessage(loadingId);
        
        if (response.ok) {
            addMessage(data.response, 'assistant');
        } else {
            addMessage(data.detail || '오류가 발생했습니다.', 'error');
        }
        
    } catch (error) {
        console.error('메시지 전송 실패:', error);
        removeMessage(loadingId);
        addMessage('네트워크 오류가 발생했습니다.', 'error');
    } finally {
        isLoading = false;
        updateSendButton();
        messageInput.focus();
    }
}

// 메시지 추가
function addMessage(content, type) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    messageDiv.innerHTML = `
        <div>${content}</div>
        <div class="timestamp">${new Date().toLocaleTimeString()}</div>
    `;
    
    // 웰컴 메시지 제거
    const welcomeMessage = chatMessages.querySelector('.welcome-message');
    if (welcomeMessage) {
        welcomeMessage.remove();
    }
    
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
    
    return messageDiv;
}

// 로딩 메시지 추가
function addLoadingMessage() {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message loading';
    messageDiv.innerHTML = `
        <div class="spinner-border spinner-border-sm me-2" role="status"></div>
        <span>AI가 응답을 생성하고 있습니다...</span>
    `;
    
    // 웰컴 메시지 제거
    const welcomeMessage = chatMessages.querySelector('.welcome-message');
    if (welcomeMessage) {
        welcomeMessage.remove();
    }
    
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
    
    return messageDiv;
}

// 메시지 제거
function removeMessage(messageElement) {
    if (messageElement && messageElement.parentNode) {
        messageElement.parentNode.removeChild(messageElement);
    }
}

// 전송 버튼 상태 업데이트
function updateSendButton() {
    sendButton.disabled = isLoading;
    sendButton.innerHTML = isLoading ? 
        '<div class="spinner-border spinner-border-sm me-1" role="status"></div>전송 중...' : 
        '<i class="bi bi-send"></i> 전송';
}

// 채팅 영역 하단으로 스크롤
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// 페이지 포커스 시 입력 필드에 포커스
document.addEventListener('visibilitychange', function() {
    if (!document.hidden && !isLoading) {
        messageInput.focus();
    }
});

// 주기적으로 연결 상태 확인 (5분마다)
setInterval(checkConnectionStatus, 5 * 60 * 1000);
