# 个人规划管理系统

Google Calendar + Notion 双向同步 & 智能计划生成工具。

## 功能

- **日历同步到 Notion** - 将 Google Calendar 事件自动同步到 Notion 数据库
- **每日/每周计划生成** - 根据日历事件在 Notion 中自动生成计划页面
- **双向同步** - Google Calendar 和 Notion 之间双向同步，任一端修改都能同步
- **定时自动同步** - 后台定时任务，按配置间隔自动同步
- **Web 管理界面** - 浏览器中查看状态、手动触发同步和生成计划

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API 密钥

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入：

- **Google Calendar**: 从 [Google Cloud Console](https://console.cloud.google.com/) 创建 OAuth 客户端，下载 `credentials.json` 放在项目根目录
- **Notion**: 从 [Notion Integrations](https://www.notion.so/my-integrations) 创建集成，获取 Token 和数据库 ID

### 3. 启动应用

**命令行模式（推荐）：**
```bash
python cli.py              # 交互模式
python cli.py sync         # 双向同步
python cli.py today        # 查看今日安排
python cli.py plan daily   # 生成每日计划
python cli.py plan weekly  # 生成每周计划
```

**Web 界面模式（需本地运行）：**
```bash
python run.py
# 访问 http://localhost:5000
```

## 项目结构

```
├── app/
│   ├── google_calendar.py  # Google Calendar API 集成
│   ├── notion_client.py    # Notion API 集成
│   ├── sync_manager.py     # 同步管理器
│   ├── web.py              # Flask Web 应用
│   ├── templates/          # HTML 模板
│   └── static/             # CSS/JS 静态资源
├── config.py               # 配置管理
├── cli.py                  # 命令行入口
├── run.py                  # Web 启动入口
├── requirements.txt        # Python 依赖
└── .env.example            # 环境变量示例
```

## API 接口

| 路径 | 方法 | 说明 |
|------|------|------|
| `/api/auth` | POST | 连接 Google Calendar 和 Notion |
| `/api/sync` | POST | 双向同步 |
| `/api/sync/google-to-notion` | POST | 单向: Google -> Notion |
| `/api/sync/notion-to-google` | POST | 单向: Notion -> Google |
| `/api/plan/daily` | POST | 生成每日计划 |
| `/api/plan/weekly` | POST | 生成每周计划 |
| `/api/events/today` | GET | 获取今日事件 |
| `/api/events/week` | GET | 获取本周事件 |
