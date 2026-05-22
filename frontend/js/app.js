/* MiMo Chat — Application JavaScript */

class MiMoChat {
  constructor() {
    this.ws = null;
    this.currentConvoId = null;
    this.isStreaming = false;
    this.reasoningBuffer = '';
    this.answerBuffer = '';

    this.init();
  }

  async init() {
    this.bindEvents();
    await this.loadConversations();
    this.loadStats();
  }

  bindEvents() {
    // Send message
    document.getElementById('send-btn').addEventListener('click', () => this.sendMessage());
    document.getElementById('message-input').addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        this.sendMessage();
      }
    });

    // Auto-resize textarea
    const input = document.getElementById('message-input');
    input.addEventListener('input', () => {
      input.style.height = 'auto';
      input.style.height = Math.min(input.scrollHeight, 200) + 'px';
    });

    // New chat
    document.getElementById('new-chat-btn').addEventListener('click', () => this.createConversation());

    // Settings
    document.getElementById('settings-btn').addEventListener('click', () => this.toggleSettings());
    document.getElementById('settings-close').addEventListener('click', () => this.toggleSettings());

    // Settings changes
    document.getElementById('setting-mode').addEventListener('change', (e) => {
      this.updateSetting('reasoning_mode', e.target.value);
    });
    document.getElementById('setting-system').addEventListener('input', debounce((e) => {
      this.updateSetting('system_prompt', e.target.value);
    }, 500));

    // Mobile toggle
    document.getElementById('mobile-toggle')?.addEventListener('click', () => {
      document.querySelector('.sidebar').classList.toggle('open');
    });
  }

  // ── API Methods ──

  async loadConversations() {
    try {
      const res = await fetch('/api/conversations');
      const convos = await res.json();
      this.renderConversationList(convos);

      // Auto-select first if none selected
      if (!this.currentConvoId && convos.length > 0) {
        await this.selectConversation(convos[0].id);
      }
    } catch (err) {
      console.error('Failed to load conversations:', err);
    }
  }

  async createConversation() {
    try {
      const res = await fetch('/api/conversations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: 'New Chat' }),
      });
      const data = await res.json();
      await this.loadConversations();
      await this.selectConversation(data.id);
    } catch (err) {
      console.error('Failed to create conversation:', err);
    }
  }

  async selectConversation(convoId) {
    this.currentConvoId = convoId;
    this.disconnectWS();

    try {
      const res = await fetch(`/api/conversations/${convoId}`);
      const data = await res.json();

      // Update UI
      document.getElementById('chat-title').textContent = data.title;
      document.getElementById('model-badge').textContent = data.reasoning_mode || 'default';
      document.getElementById('setting-mode').value = data.reasoning_mode || 'default';
      document.getElementById('setting-system').value = data.system_prompt || '';

      // Render messages
      this.renderMessages(data.messages);

      // Mark active in sidebar
      document.querySelectorAll('.convo-item').forEach(el => {
        el.classList.toggle('active', el.dataset.id === convoId);
      });

      // Connect WebSocket
      this.connectWS(convoId);

      // Close mobile sidebar
      document.querySelector('.sidebar')?.classList.remove('open');
    } catch (err) {
      console.error('Failed to load conversation:', err);
    }
  }

  async deleteConversation(convoId) {
    if (!confirm('Delete this conversation?')) return;
    try {
      await fetch(`/api/conversations/${convoId}`, { method: 'DELETE' });
      if (this.currentConvoId === convoId) {
        this.currentConvoId = null;
      }
      await this.loadConversations();
    } catch (err) {
      console.error('Failed to delete:', err);
    }
  }

  async updateSetting(field, value) {
    if (!this.currentConvoId) return;
    try {
      await fetch(`/api/conversations/${this.currentConvoId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ [field]: value }),
      });
      if (field === 'reasoning_mode') {
        document.getElementById('model-badge').textContent = value;
      }
    } catch (err) {
      console.error('Failed to update setting:', err);
    }
  }

  async exportConversation(format = 'markdown') {
    if (!this.currentConvoId) return;
    try {
      const res = await fetch(`/api/conversations/${this.currentConvoId}/export?format=${format}`);
      const data = await res.json();
      const blob = new Blob([data.markdown || JSON.stringify(data, null, 2)], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `chat-export.${format === 'json' ? 'json' : 'md'}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Failed to export:', err);
    }
  }

  async loadStats() {
    try {
      const res = await fetch('/api/stats');
      const stats = await res.json();
      document.getElementById('stats-text').textContent =
        `${stats.total_conversations} chats · ${stats.total_messages} messages`;
    } catch (err) {}
  }

  // ── WebSocket ──

  connectWS(convoId) {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    this.ws = new WebSocket(`${protocol}//${location.host}/ws/chat/${convoId}`);

    this.ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      this.handleWSMessage(data);
    };

    this.ws.onclose = () => {
      if (this.isStreaming) {
        this.finishStreaming();
      }
    };

    this.ws.onerror = (err) => {
      console.error('WebSocket error:', err);
    };
  }

  disconnectWS() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  handleWSMessage(data) {
    switch (data.type) {
      case 'reasoning':
        this.reasoningBuffer += data.content;
        this.updateStreamingMessage();
        break;
      case 'answer':
        this.answerBuffer += data.content;
        this.updateStreamingMessage();
        break;
      case 'done':
        this.finishStreaming(data.data);
        break;
      case 'error':
        this.appendError(data.content);
        this.finishStreaming();
        break;
    }
  }

  // ── Chat UI ──

  sendMessage() {
    const input = document.getElementById('message-input');
    const content = input.value.trim();
    if (!content || this.isStreaming || !this.ws) return;

    // Append user message
    this.appendMessage({
      role: 'user',
      content: content,
      created_at: new Date().toISOString(),
    });

    // Start streaming
    this.isStreaming = true;
    this.reasoningBuffer = '';
    this.answerBuffer = '';
    this.showTyping(true);
    this.setInputEnabled(false);

    // Send via WebSocket
    this.ws.send(JSON.stringify({ content }));

    input.value = '';
    input.style.height = 'auto';
    this.scrollToBottom();
  }

  updateStreamingMessage() {
    this.showTyping(false);
    let el = document.getElementById('streaming-msg');

    if (!el) {
      el = document.createElement('div');
      el.id = 'streaming-msg';
      el.className = 'message assistant';
      el.innerHTML = `
        <div class="msg-content">
          <div class="reasoning-toggle" id="stream-reasoning"></div>
          <div id="stream-answer"></div>
        </div>
      `;
      document.getElementById('messages-list').appendChild(el);
    }

    // Update reasoning
    const reasoningEl = document.getElementById('stream-reasoning');
    if (this.reasoningBuffer) {
      reasoningEl.innerHTML = `
        <details open>
          <summary>🧠 Reasoning (${this.reasoningBuffer.length} chars)</summary>
          <div class="reasoning-body">${escapeHtml(this.reasoningBuffer)}</div>
        </details>
      `;
    }

    // Update answer
    const answerEl = document.getElementById('stream-answer');
    if (this.answerBuffer) {
      answerEl.innerHTML = renderMarkdown(this.answerBuffer);
    }

    this.scrollToBottom();
  }

  finishStreaming(data = null) {
    this.isStreaming = false;
    this.showTyping(false);
    this.setInputEnabled(true);

    const streamEl = document.getElementById('streaming-msg');
    if (streamEl) {
      streamEl.removeAttribute('id');

      // Add metadata
      if (data) {
        const meta = document.createElement('div');
        meta.className = 'msg-meta';
        meta.innerHTML = `
          <span>${data.elapsed_ms?.toFixed(0) || 0}ms</span>
          <span>${data.tokens_used || 0} tokens</span>
          <span>${data.reasoning_tokens || 0} reasoning</span>
        `;
        streamEl.querySelector('.msg-content').appendChild(meta);
      }
    }

    this.reasoningBuffer = '';
    this.answerBuffer = '';
    this.loadConversations();
    this.loadStats();
  }

  appendMessage(msg) {
    const list = document.getElementById('messages-list');
    const empty = document.getElementById('empty-state');
    if (empty) empty.remove();

    const el = document.createElement('div');
    el.className = `message ${msg.role}`;

    if (msg.role === 'user') {
      el.innerHTML = `
        <div>
          <div class="msg-content">${escapeHtml(msg.content)}</div>
          <div class="msg-meta"><span>${formatTime(msg.created_at)}</span></div>
        </div>
      `;
    } else {
      let reasoningHtml = '';
      if (msg.reasoning_content) {
        reasoningHtml = `
          <details class="reasoning-toggle">
            <summary>🧠 Reasoning</summary>
            <div class="reasoning-body">${escapeHtml(msg.reasoning_content)}</div>
          </details>
        `;
      }
      el.innerHTML = `
        <div class="msg-content">
          ${reasoningHtml}
          ${renderMarkdown(msg.content)}
          <div class="msg-meta">
            <span>${msg.elapsed_ms || 0}ms</span>
            <span>${msg.tokens_used || 0} tokens</span>
          </div>
        </div>
      `;
    }

    list.appendChild(el);
    this.scrollToBottom();
  }

  appendError(content) {
    const list = document.getElementById('messages-list');
    const el = document.createElement('div');
    el.className = 'message assistant';
    el.innerHTML = `
      <div class="msg-content" style="border-color: var(--red);">
        <span style="color: var(--red);">Error: ${escapeHtml(content)}</span>
      </div>
    `;
    list.appendChild(el);
    this.scrollToBottom();
  }

  renderMessages(messages) {
    const list = document.getElementById('messages-list');
    list.innerHTML = '';

    if (messages.length === 0) {
      list.innerHTML = `
        <div class="empty-state" id="empty-state">
          <div class="icon">🧠</div>
          <h2>Start a conversation</h2>
          <p>Send a message to begin chatting with MiMo v2.5 Pro</p>
        </div>
      `;
      return;
    }

    messages.forEach(msg => this.appendMessage(msg));
  }

  renderConversationList(convos) {
    const list = document.getElementById('convo-list');
    list.innerHTML = convos.map(c => `
      <div class="convo-item ${c.id === this.currentConvoId ? 'active' : ''}" data-id="${c.id}">
        <div class="convo-title">${escapeHtml(c.title)}</div>
        <div class="convo-meta">
          <span>${c.message_count} msgs</span>
          <span>${c.reasoning_mode}</span>
        </div>
        <div class="convo-actions">
          <button onclick="app.deleteConversation('${c.id}')" title="Delete">✕</button>
        </div>
      </div>
    `).join('');

    // Bind click events
    list.querySelectorAll('.convo-item').forEach(el => {
      el.addEventListener('click', (e) => {
        if (e.target.closest('.convo-actions')) return;
        this.selectConversation(el.dataset.id);
      });
    });
  }

  // ── UI Helpers ──

  showTyping(show) {
    document.getElementById('typing-indicator').classList.toggle('active', show);
  }

  setInputEnabled(enabled) {
    document.getElementById('send-btn').disabled = !enabled;
    document.getElementById('message-input').disabled = !enabled;
  }

  scrollToBottom() {
    const messages = document.getElementById('messages-list');
    messages.scrollTop = messages.scrollHeight;
  }

  toggleSettings() {
    document.getElementById('settings-panel').classList.toggle('open');
  }
}

// ── Utilities ──

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function renderMarkdown(text) {
  // Simple markdown: bold, italic, code, code blocks, links
  let html = escapeHtml(text);

  // Code blocks
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>');
  // Inline code
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  // Bold
  html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  // Italic
  html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  // Links
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" style="color:var(--cyan)">$1</a>');
  // Newlines
  html = html.replace(/\n/g, '<br>');

  return html;
}

function formatTime(iso) {
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function debounce(fn, ms) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}

// ── Initialize ──
const app = new MiMoChat();
