"""Flask Web 应用 - 个人规划管理界面"""

import logging
from datetime import datetime

from flask import Flask, render_template, jsonify, request
from apscheduler.schedulers.background import BackgroundScheduler

from config import Config
from app.sync_manager import SyncManager

logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = Config.FLASK_SECRET_KEY

sync_manager = SyncManager()
scheduler = BackgroundScheduler()


def scheduled_sync():
    """定时同步任务"""
    try:
        result = sync_manager.bidirectional_sync()
        logger.info(f"定时同步完成: {result}")
    except Exception as e:
        logger.error(f"定时同步失败: {e}")


@app.route("/")
def index():
    """主页"""
    status = sync_manager.get_status()
    return render_template("index.html", status=status)


@app.route("/api/auth", methods=["POST"])
def authenticate():
    """认证所有服务"""
    results = sync_manager.authenticate_all()
    return jsonify(results)


@app.route("/api/status")
def get_status():
    """获取同步状态"""
    return jsonify(sync_manager.get_status())


@app.route("/api/sync", methods=["POST"])
def do_sync():
    """手动触发双向同步"""
    days = request.json.get("days_ahead", 7) if request.is_json else 7
    result = sync_manager.bidirectional_sync(days_ahead=days)
    return jsonify(result)


@app.route("/api/sync/google-to-notion", methods=["POST"])
def sync_google_to_notion():
    """Google Calendar -> Notion 单向同步"""
    days = request.json.get("days_ahead", 7) if request.is_json else 7
    result = sync_manager.sync_calendar_to_notion(days_ahead=days)
    return jsonify(result)


@app.route("/api/sync/notion-to-google", methods=["POST"])
def sync_notion_to_google():
    """Notion -> Google Calendar 单向同步"""
    result = sync_manager.sync_notion_to_calendar()
    return jsonify(result)


@app.route("/api/plan/daily", methods=["POST"])
def generate_daily():
    """生成每日计划"""
    date_str = None
    if request.is_json:
        date_str = request.json.get("date")
    result = sync_manager.generate_daily_plan(date_str)
    if result:
        return jsonify({"success": True, "message": f"每日计划已创建"})
    return jsonify({"success": False, "message": "创建每日计划失败"}), 500


@app.route("/api/plan/weekly", methods=["POST"])
def generate_weekly():
    """生成每周计划"""
    week_start = None
    if request.is_json:
        week_start = request.json.get("week_start")
    result = sync_manager.generate_weekly_plan(week_start)
    if result:
        return jsonify({"success": True, "message": f"每周计划已创建"})
    return jsonify({"success": False, "message": "创建每周计划失败"}), 500


@app.route("/api/events/today")
def get_today_events():
    """获取今天的事件"""
    try:
        events = sync_manager.gcal.get_today_events()
        parsed = [sync_manager.gcal.parse_event(e) for e in events]
        return jsonify(parsed)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/events/week")
def get_week_events():
    """获取本周的事件"""
    try:
        events = sync_manager.gcal.get_week_events()
        parsed = [sync_manager.gcal.parse_event(e) for e in events]
        return jsonify(parsed)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def create_app():
    """创建并配置 Flask 应用"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # 启动定时同步
    scheduler.add_job(
        scheduled_sync,
        "interval",
        minutes=Config.SYNC_INTERVAL,
        id="auto_sync",
    )
    scheduler.start()

    return app
