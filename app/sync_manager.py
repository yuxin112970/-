"""同步管理模块 - 负责 Google Calendar 与 Notion 之间的双向同步和计划生成"""

import logging
from datetime import datetime, timedelta
from collections import defaultdict

from app.google_calendar import GoogleCalendarClient
from app.notion_client import NotionPlannerClient

logger = logging.getLogger(__name__)


class SyncManager:
    """管理 Google Calendar 和 Notion 之间的同步"""

    def __init__(self):
        self.gcal = GoogleCalendarClient()
        self.notion = NotionPlannerClient()
        self.last_sync_time = None

    def authenticate_all(self):
        """认证所有服务"""
        results = {}
        try:
            self.gcal.authenticate()
            results["google"] = True
        except Exception as e:
            logger.error(f"Google Calendar 认证失败: {e}")
            results["google"] = False

        try:
            self.notion.authenticate()
            results["notion"] = True
        except Exception as e:
            logger.error(f"Notion 认证失败: {e}")
            results["notion"] = False

        return results

    def sync_calendar_to_notion(self, days_ahead=7):
        """将 Google Calendar 事件同步到 Notion

        Args:
            days_ahead: 同步未来多少天的事件

        Returns:
            dict: 同步结果统计 {created, updated, skipped}
        """
        stats = {"created": 0, "updated": 0, "skipped": 0, "errors": 0}

        try:
            events = self.gcal.get_events(days_ahead=days_ahead)
        except Exception as e:
            logger.error(f"获取 Google Calendar 事件失败: {e}")
            return stats

        for event in events:
            parsed = GoogleCalendarClient.parse_event(event)
            try:
                # 检查 Notion 中是否已存在该事件
                existing = self.notion.get_events_by_google_id(parsed["id"])

                if existing:
                    # 更新已有事件
                    notion_page = existing[0]
                    notion_event = NotionPlannerClient.parse_notion_event(notion_page)

                    # 检查是否有变更
                    if (notion_event["title"] != parsed["title"] or
                            notion_event["start"] != parsed["start"]):
                        self.notion.update_event(notion_page["id"], {
                            "标题": {"title": [{"text": {"content": parsed["title"]}}]},
                            "日期": {"date": {
                                "start": parsed["start"],
                                "end": parsed["end"] if parsed["end"] else None,
                            }},
                            "描述": {"rich_text": [{"text": {"content": parsed["description"]}}]},
                        })
                        stats["updated"] += 1
                    else:
                        stats["skipped"] += 1
                else:
                    # 创建新事件
                    self.notion.add_event(
                        title=parsed["title"],
                        start=parsed["start"],
                        end=parsed["end"] if parsed["end"] else None,
                        description=parsed["description"],
                        event_type="日历事件",
                        source="Google Calendar",
                        google_event_id=parsed["id"],
                    )
                    stats["created"] += 1

            except Exception as e:
                logger.error(f"同步事件 '{parsed['title']}' 失败: {e}")
                stats["errors"] += 1

        self.last_sync_time = datetime.now()
        logger.info(
            f"同步完成: 创建 {stats['created']}, 更新 {stats['updated']}, "
            f"跳过 {stats['skipped']}, 错误 {stats['errors']}"
        )
        return stats

    def sync_notion_to_calendar(self):
        """将 Notion 中手动创建的事件同步回 Google Calendar

        Returns:
            dict: 同步结果统计
        """
        stats = {"created": 0, "skipped": 0, "errors": 0}

        try:
            notion_events = self.notion.get_events_by_type("任务")
        except Exception as e:
            logger.error(f"查询 Notion 事件失败: {e}")
            return stats

        for page in notion_events:
            parsed = NotionPlannerClient.parse_notion_event(page)

            # 跳过已有 Google 事件 ID 的（已同步过的）
            if parsed["google_event_id"]:
                stats["skipped"] += 1
                continue

            # 跳过没有日期的事件
            if not parsed["start"]:
                stats["skipped"] += 1
                continue

            try:
                start_time = datetime.fromisoformat(parsed["start"])
                # 如果只有日期没有时间，设置默认时间
                if len(parsed["start"]) == 10:
                    start_time = start_time.replace(hour=9, minute=0)
                end_time = start_time + timedelta(hours=1)

                if parsed["end"]:
                    end_time = datetime.fromisoformat(parsed["end"])

                gcal_event = self.gcal.create_event(
                    summary=parsed["title"],
                    start_time=start_time,
                    end_time=end_time,
                    description=parsed["description"],
                )

                # 回写 Google 事件 ID 到 Notion
                self.notion.update_event(page["id"], {
                    "Google事件ID": {
                        "rich_text": [{"text": {"content": gcal_event["id"]}}]
                    },
                    "来源": {"select": {"name": "Notion"}},
                })

                stats["created"] += 1

            except Exception as e:
                logger.error(f"同步 Notion 事件 '{parsed['title']}' 到 Google Calendar 失败: {e}")
                stats["errors"] += 1

        logger.info(
            f"Notion -> Google 同步完成: 创建 {stats['created']}, "
            f"跳过 {stats['skipped']}, 错误 {stats['errors']}"
        )
        return stats

    def bidirectional_sync(self, days_ahead=7):
        """双向同步

        Returns:
            dict: 包含两个方向的同步结果
        """
        result = {
            "google_to_notion": self.sync_calendar_to_notion(days_ahead),
            "notion_to_google": self.sync_notion_to_calendar(),
            "sync_time": datetime.now().isoformat(),
        }
        return result

    def generate_daily_plan(self, date_str=None):
        """生成每日计划

        Args:
            date_str: 日期字符串 YYYY-MM-DD，默认为今天

        Returns:
            创建的计划页面
        """
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")

        # 先同步最新的日历事件
        self.sync_calendar_to_notion(days_ahead=1)

        # 获取当天事件
        try:
            events = self.gcal.get_today_events()
            parsed_events = [GoogleCalendarClient.parse_event(e) for e in events]
        except Exception as e:
            logger.error(f"获取今日事件失败: {e}")
            parsed_events = []

        # 在 Notion 中创建每日计划
        try:
            plan = self.notion.create_daily_plan(date_str, parsed_events)
            logger.info(f"已创建每日计划: {date_str}")
            return plan
        except Exception as e:
            logger.error(f"创建每日计划失败: {e}")
            return None

    def generate_weekly_plan(self, week_start=None):
        """生成每周计划

        Args:
            week_start: 周一日期字符串 YYYY-MM-DD，默认为本周一

        Returns:
            创建的计划页面
        """
        if not week_start:
            today = datetime.now()
            monday = today - timedelta(days=today.weekday())
            week_start = monday.strftime("%Y-%m-%d")

        # 同步本周日历事件
        self.sync_calendar_to_notion(days_ahead=7)

        # 获取本周事件
        try:
            events = self.gcal.get_week_events()
            parsed_events = [GoogleCalendarClient.parse_event(e) for e in events]
        except Exception as e:
            logger.error(f"获取本周事件失败: {e}")
            parsed_events = []

        # 按天分组
        events_by_day = defaultdict(list)
        for event in parsed_events:
            day = event["start"][:10] if event["start"] else ""
            if day:
                events_by_day[day].append(event)

        # 在 Notion 中创建周计划
        try:
            plan = self.notion.create_weekly_plan(week_start, dict(events_by_day))
            logger.info(f"已创建每周计划: {week_start}")
            return plan
        except Exception as e:
            logger.error(f"创建每周计划失败: {e}")
            return None

    def get_status(self):
        """获取同步状态"""
        return {
            "google_authenticated": self.gcal.is_authenticated(),
            "notion_authenticated": self.notion.is_authenticated(),
            "last_sync_time": self.last_sync_time.isoformat() if self.last_sync_time else None,
        }
