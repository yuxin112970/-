const logOutput = document.getElementById("log-output");

function addLog(message, type = "info") {
    const time = new Date().toLocaleTimeString("zh-CN");
    const entry = document.createElement("div");
    entry.className = `log-entry ${type}`;
    entry.textContent = `[${time}] ${message}`;
    logOutput.appendChild(entry);
    logOutput.scrollTop = logOutput.scrollHeight;
}

function setLoading(btn, loading) {
    if (loading) {
        btn.disabled = true;
        btn.dataset.originalText = btn.textContent;
        btn.innerHTML = '<span class="spinner"></span>处理中...';
    } else {
        btn.disabled = false;
        btn.textContent = btn.dataset.originalText || btn.textContent;
    }
}

async function apiCall(url, options = {}) {
    const response = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        ...options,
    });
    return response.json();
}

// 认证
async function doAuth() {
    const btn = event.currentTarget;
    setLoading(btn, true);
    addLog("正在连接 Google Calendar 和 Notion...");

    try {
        const result = await apiCall("/api/auth");
        if (result.google) {
            addLog("Google Calendar 连接成功", "success");
            document.getElementById("google-dot").classList.replace("disconnected", "connected");
            document.getElementById("google-status").textContent = "已连接";
        } else {
            addLog("Google Calendar 连接失败", "error");
        }
        if (result.notion) {
            addLog("Notion 连接成功", "success");
            document.getElementById("notion-dot").classList.replace("disconnected", "connected");
            document.getElementById("notion-status").textContent = "已连接";
        } else {
            addLog("Notion 连接失败", "error");
        }
    } catch (e) {
        addLog(`认证失败: ${e.message}`, "error");
    }

    setLoading(btn, false);
}

// 双向同步
async function doSync() {
    const btn = event.currentTarget;
    setLoading(btn, true);
    addLog("开始双向同步...");

    try {
        const result = await apiCall("/api/sync", { body: JSON.stringify({ days_ahead: 7 }) });
        const g2n = result.google_to_notion;
        const n2g = result.notion_to_google;
        addLog(`Google -> Notion: 创建 ${g2n.created}, 更新 ${g2n.updated}, 跳过 ${g2n.skipped}`, "success");
        addLog(`Notion -> Google: 创建 ${n2g.created}, 跳过 ${n2g.skipped}`, "success");
        addLog(`同步时间: ${result.sync_time}`, "info");
        loadTodayEvents();
    } catch (e) {
        addLog(`同步失败: ${e.message}`, "error");
    }

    setLoading(btn, false);
}

// Google -> Notion 同步
async function syncGoogleToNotion() {
    const btn = event.currentTarget;
    setLoading(btn, true);
    addLog("开始 Google Calendar -> Notion 同步...");

    try {
        const result = await apiCall("/api/sync/google-to-notion", { body: JSON.stringify({ days_ahead: 7 }) });
        addLog(`完成: 创建 ${result.created}, 更新 ${result.updated}, 跳过 ${result.skipped}`, "success");
        if (result.errors > 0) addLog(`${result.errors} 个事件同步失败`, "warn");
    } catch (e) {
        addLog(`同步失败: ${e.message}`, "error");
    }

    setLoading(btn, false);
}

// Notion -> Google 同步
async function syncNotionToGoogle() {
    const btn = event.currentTarget;
    setLoading(btn, true);
    addLog("开始 Notion -> Google Calendar 同步...");

    try {
        const result = await apiCall("/api/sync/notion-to-google");
        addLog(`完成: 创建 ${result.created}, 跳过 ${result.skipped}`, "success");
        if (result.errors > 0) addLog(`${result.errors} 个事件同步失败`, "warn");
    } catch (e) {
        addLog(`同步失败: ${e.message}`, "error");
    }

    setLoading(btn, false);
}

// 生成每日计划
async function generateDaily() {
    const btn = event.currentTarget;
    setLoading(btn, true);
    addLog("正在生成每日计划...");

    try {
        const result = await apiCall("/api/plan/daily");
        if (result.success) {
            addLog(result.message, "success");
        } else {
            addLog(result.message, "error");
        }
    } catch (e) {
        addLog(`生成失败: ${e.message}`, "error");
    }

    setLoading(btn, false);
}

// 生成每周计划
async function generateWeekly() {
    const btn = event.currentTarget;
    setLoading(btn, true);
    addLog("正在生成每周计划...");

    try {
        const result = await apiCall("/api/plan/weekly");
        if (result.success) {
            addLog(result.message, "success");
        } else {
            addLog(result.message, "error");
        }
    } catch (e) {
        addLog(`生成失败: ${e.message}`, "error");
    }

    setLoading(btn, false);
}

// 加载今日事件
async function loadTodayEvents() {
    const container = document.getElementById("today-events");
    try {
        const response = await fetch("/api/events/today");
        const events = await response.json();

        if (events.error) {
            container.innerHTML = '<div class="no-events">请先连接 Google Calendar</div>';
            return;
        }

        if (events.length === 0) {
            container.innerHTML = '<div class="no-events">今天暂无安排</div>';
            return;
        }

        container.innerHTML = events.map(e => {
            let time = "全天";
            if (e.start && e.start.includes("T")) {
                time = e.start.split("T")[1].substring(0, 5);
            }
            return `<div class="event-item">
                <span class="event-time">${time}</span>
                <span class="event-title">${escapeHtml(e.title)}</span>
            </div>`;
        }).join("");
    } catch {
        container.innerHTML = '<div class="no-events">请先连接 Google Calendar</div>';
    }
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

// 页面加载
document.addEventListener("DOMContentLoaded", () => {
    addLog("个人规划管理系统已启动", "info");
    addLog("请先点击「连接服务」进行认证", "info");
    loadTodayEvents();
});
