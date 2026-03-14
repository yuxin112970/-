"""个人规划管理 - 命令行入口"""

import argparse
import sys
import json
import logging
from datetime import datetime

from app.sync_manager import SyncManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def print_banner():
    print()
    print("=" * 50)
    print("  个人规划管理系统")
    print("  Google Calendar + Notion 同步工具")
    print("=" * 50)
    print()


def print_events(events, title="事件列表"):
    """格式化打印事件列表"""
    print(f"\n--- {title} ---")
    if not events:
        print("  暂无事件")
        return

    for i, event in enumerate(events, 1):
        time_str = event.get("start", "全天")
        if "T" in time_str:
            time_str = time_str.split("T")[1][:5]
        status = event.get("status", "")
        print(f"  {i}. [{time_str}] {event['title']}", end="")
        if status:
            print(f"  ({status})", end="")
        print()
    print()


def print_sync_result(result, direction):
    """格式化打印同步结果"""
    print(f"\n  {direction}:")
    for key, value in result.items():
        label = {"created": "创建", "updated": "更新", "skipped": "跳过", "errors": "错误"}.get(key, key)
        print(f"    {label}: {value}")


def cmd_auth(manager):
    """认证命令"""
    print("正在连接服务...")
    results = manager.authenticate_all()

    if results.get("google"):
        print("  [OK] Google Calendar 已连接")
    else:
        print("  [FAIL] Google Calendar 连接失败")
        print("         请确保 credentials.json 文件存在")

    if results.get("notion"):
        print("  [OK] Notion 已连接")
    else:
        print("  [FAIL] Notion 连接失败")
        print("         请检查 .env 中的 NOTION_TOKEN 配置")

    return all(results.values())


def cmd_status(manager):
    """状态命令"""
    status = manager.get_status()
    print("\n--- 服务状态 ---")
    print(f"  Google Calendar: {'已连接' if status['google_authenticated'] else '未连接'}")
    print(f"  Notion:          {'已连接' if status['notion_authenticated'] else '未连接'}")
    print(f"  上次同步:        {status['last_sync_time'] or '尚未同步'}")
    print()


def cmd_sync(manager, args):
    """同步命令"""
    days = args.days if hasattr(args, "days") else 7
    direction = args.direction if hasattr(args, "direction") else "both"

    if direction == "google":
        print(f"正在同步 Google Calendar -> Notion（未来 {days} 天）...")
        result = manager.sync_calendar_to_notion(days_ahead=days)
        print_sync_result(result, "Google -> Notion")
    elif direction == "notion":
        print("正在同步 Notion -> Google Calendar...")
        result = manager.sync_notion_to_calendar()
        print_sync_result(result, "Notion -> Google")
    else:
        print(f"正在双向同步（未来 {days} 天）...")
        result = manager.bidirectional_sync(days_ahead=days)
        print_sync_result(result["google_to_notion"], "Google -> Notion")
        print_sync_result(result["notion_to_google"], "Notion -> Google")
        print(f"\n  同步时间: {result['sync_time']}")

    print()


def cmd_today(manager):
    """查看今日事件"""
    from app.google_calendar import GoogleCalendarClient
    try:
        events = manager.gcal.get_today_events()
        parsed = [GoogleCalendarClient.parse_event(e) for e in events]
        today = datetime.now().strftime("%Y-%m-%d")
        print_events(parsed, f"今日安排 ({today})")
    except Exception as e:
        print(f"获取事件失败: {e}")


def cmd_week(manager):
    """查看本周事件"""
    from app.google_calendar import GoogleCalendarClient
    try:
        events = manager.gcal.get_week_events()
        parsed = [GoogleCalendarClient.parse_event(e) for e in events]
        print_events(parsed, "本周安排")
    except Exception as e:
        print(f"获取事件失败: {e}")


def cmd_plan(manager, args):
    """生成计划"""
    plan_type = args.type if hasattr(args, "type") else "daily"

    if plan_type == "daily":
        date_str = args.date if hasattr(args, "date") and args.date else None
        print(f"正在生成每日计划{f' ({date_str})' if date_str else ''}...")
        result = manager.generate_daily_plan(date_str)
        if result:
            print("  [OK] 每日计划已创建，请到 Notion 中查看")
        else:
            print("  [FAIL] 创建每日计划失败")
    elif plan_type == "weekly":
        week_start = args.date if hasattr(args, "date") and args.date else None
        print(f"正在生成每周计划{f' ({week_start})' if week_start else ''}...")
        result = manager.generate_weekly_plan(week_start)
        if result:
            print("  [OK] 每周计划已创建，请到 Notion 中查看")
        else:
            print("  [FAIL] 创建每周计划失败")
    print()


def cmd_interactive(manager):
    """交互模式"""
    print_banner()

    # 先认证
    if not cmd_auth(manager):
        print("\n部分服务连接失败，某些功能可能不可用。")

    print()

    menu = """可用命令:
  1 | status    查看连接状态
  2 | sync      双向同步
  3 | today     查看今日安排
  4 | week      查看本周安排
  5 | daily     生成每日计划
  6 | weekly    生成每周计划
  7 | google    仅同步 Google -> Notion
  8 | notion    仅同步 Notion -> Google
  q | quit      退出
"""

    while True:
        print(menu)
        try:
            choice = input("请输入命令: ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\n再见！")
            break

        if choice in ("q", "quit", "exit"):
            print("再见！")
            break
        elif choice in ("1", "status"):
            cmd_status(manager)
        elif choice in ("2", "sync"):
            args_obj = type("Args", (), {"days": 7, "direction": "both"})()
            cmd_sync(manager, args_obj)
        elif choice in ("3", "today"):
            cmd_today(manager)
        elif choice in ("4", "week"):
            cmd_week(manager)
        elif choice in ("5", "daily"):
            args_obj = type("Args", (), {"type": "daily", "date": None})()
            cmd_plan(manager, args_obj)
        elif choice in ("6", "weekly"):
            args_obj = type("Args", (), {"type": "weekly", "date": None})()
            cmd_plan(manager, args_obj)
        elif choice in ("7", "google"):
            args_obj = type("Args", (), {"days": 7, "direction": "google"})()
            cmd_sync(manager, args_obj)
        elif choice in ("8", "notion"):
            args_obj = type("Args", (), {"days": 7, "direction": "notion"})()
            cmd_sync(manager, args_obj)
        else:
            print("未知命令，请重新输入。\n")


def main():
    parser = argparse.ArgumentParser(
        description="个人规划管理系统 - Google Calendar + Notion 同步工具"
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # 交互模式（默认）
    subparsers.add_parser("interactive", help="进入交互模式")

    # 认证
    subparsers.add_parser("auth", help="连接 Google Calendar 和 Notion")

    # 状态
    subparsers.add_parser("status", help="查看连接状态")

    # 同步
    sync_parser = subparsers.add_parser("sync", help="同步事件")
    sync_parser.add_argument("-d", "--days", type=int, default=7, help="同步未来几天的事件 (默认: 7)")
    sync_parser.add_argument("--direction", choices=["both", "google", "notion"], default="both",
                             help="同步方向 (默认: both)")

    # 查看事件
    subparsers.add_parser("today", help="查看今日安排")
    subparsers.add_parser("week", help="查看本周安排")

    # 生成计划
    plan_parser = subparsers.add_parser("plan", help="生成计划")
    plan_parser.add_argument("type", choices=["daily", "weekly"], help="计划类型")
    plan_parser.add_argument("--date", help="指定日期 (YYYY-MM-DD)")

    args = parser.parse_args()

    manager = SyncManager()

    if args.command is None or args.command == "interactive":
        cmd_interactive(manager)
    elif args.command == "auth":
        print_banner()
        cmd_auth(manager)
    elif args.command == "status":
        cmd_auth(manager)
        cmd_status(manager)
    elif args.command == "sync":
        cmd_auth(manager)
        cmd_sync(manager, args)
    elif args.command == "today":
        cmd_auth(manager)
        cmd_today(manager)
    elif args.command == "week":
        cmd_auth(manager)
        cmd_week(manager)
    elif args.command == "plan":
        cmd_auth(manager)
        cmd_plan(manager, args)


if __name__ == "__main__":
    main()
