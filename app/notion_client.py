"""Notion API 集成模块"""

from datetime import datetime, timedelta
from notion_client import Client

from config import Config


class NotionPlannerClient:
    """Notion API 客户端，用于个人规划管理"""

    def __init__(self):
        self.client = None
        self.database_id = Config.NOTION_DATABASE_ID

    def authenticate(self):
        """使用 Integration Token 连接 Notion"""
        if not Config.NOTION_TOKEN:
            raise ValueError(
                "未设置 NOTION_TOKEN，请在 .env 文件中配置 Notion Integration Token。"
            )
        self.client = Client(auth=Config.NOTION_TOKEN)
        return True

    def is_authenticated(self):
        """检查是否已连接"""
        return self.client is not None

    def setup_database(self, parent_page_id):
        """在指定页面下创建日历同步数据库

        Args:
            parent_page_id: 父页面ID

        Returns:
            创建的数据库对象
        """
        if not self.client:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        database = self.client.databases.create(
            parent={"type": "page_id", "page_id": parent_page_id},
            title=[{"type": "text", "text": {"content": "📅 日历规划管理"}}],
            properties={
                "标题": {"title": {}},
                "日期": {"date": {}},
                "状态": {
                    "select": {
                        "options": [
                            {"name": "待办", "color": "red"},
                            {"name": "进行中", "color": "yellow"},
                            {"name": "已完成", "color": "green"},
                            {"name": "已取消", "color": "gray"},
                        ]
                    }
                },
                "类型": {
                    "select": {
                        "options": [
                            {"name": "日历事件", "color": "blue"},
                            {"name": "每日计划", "color": "orange"},
                            {"name": "每周计划", "color": "purple"},
                            {"name": "任务", "color": "green"},
                        ]
                    }
                },
                "描述": {"rich_text": {}},
                "Google事件ID": {"rich_text": {}},
                "来源": {
                    "select": {
                        "options": [
                            {"name": "Google Calendar", "color": "blue"},
                            {"name": "Notion", "color": "default"},
                            {"name": "手动创建", "color": "green"},
                        ]
                    }
                },
                "优先级": {
                    "select": {
                        "options": [
                            {"name": "高", "color": "red"},
                            {"name": "中", "color": "yellow"},
                            {"name": "低", "color": "gray"},
                        ]
                    }
                },
            },
        )

        self.database_id = database["id"]
        return database

    def add_event(self, title, start, end=None, description="", event_type="日历事件",
                  source="Google Calendar", google_event_id="", status="待办"):
        """向 Notion 数据库添加事件

        Args:
            title: 事件标题
            start: 开始时间 (ISO 格式字符串)
            end: 结束时间 (ISO 格式字符串，可选)
            description: 描述
            event_type: 类型
            source: 来源
            google_event_id: Google 事件 ID
            status: 状态

        Returns:
            创建的页面对象
        """
        if not self.client:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        date_property = {"start": start}
        if end:
            date_property["end"] = end

        properties = {
            "标题": {"title": [{"text": {"content": title}}]},
            "日期": {"date": date_property},
            "状态": {"select": {"name": status}},
            "类型": {"select": {"name": event_type}},
            "描述": {"rich_text": [{"text": {"content": description}}]},
            "来源": {"select": {"name": source}},
        }

        if google_event_id:
            properties["Google事件ID"] = {
                "rich_text": [{"text": {"content": google_event_id}}]
            }

        return self.client.pages.create(
            parent={"database_id": self.database_id},
            properties=properties,
        )

    def query_events(self, filter_params=None):
        """查询 Notion 数据库中的事件

        Args:
            filter_params: Notion 过滤条件

        Returns:
            事件列表
        """
        if not self.client:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        kwargs = {"database_id": self.database_id}
        if filter_params:
            kwargs["filter"] = filter_params

        results = self.client.databases.query(**kwargs)
        return results.get("results", [])

    def get_events_by_google_id(self, google_event_id):
        """通过 Google 事件 ID 查找 Notion 中的对应事件"""
        return self.query_events(
            filter_params={
                "property": "Google事件ID",
                "rich_text": {"equals": google_event_id},
            }
        )

    def get_events_by_date(self, date_str):
        """获取指定日期的事件

        Args:
            date_str: 日期字符串，格式为 YYYY-MM-DD
        """
        return self.query_events(
            filter_params={
                "property": "日期",
                "date": {"equals": date_str},
            }
        )

    def get_events_by_type(self, event_type):
        """按类型获取事件"""
        return self.query_events(
            filter_params={
                "property": "类型",
                "select": {"equals": event_type},
            }
        )

    def update_event(self, page_id, properties):
        """更新 Notion 页面属性

        Args:
            page_id: 页面ID
            properties: 要更新的属性字典
        """
        if not self.client:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        return self.client.pages.update(page_id=page_id, properties=properties)

    def update_event_status(self, page_id, status):
        """更新事件状态"""
        return self.update_event(page_id, {
            "状态": {"select": {"name": status}}
        })

    def create_daily_plan(self, date_str, events):
        """创建每日计划页面

        Args:
            date_str: 日期字符串 YYYY-MM-DD
            events: 当天的事件列表（已解析格式）

        Returns:
            创建的页面对象
        """
        if not self.client:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        # 构建每日计划内容
        schedule_lines = []
        for event in events:
            time_str = event.get("start", "全天")
            if "T" in time_str:
                time_str = time_str.split("T")[1][:5]
            schedule_lines.append(f"• {time_str} - {event['title']}")

        schedule_text = "\n".join(schedule_lines) if schedule_lines else "暂无安排"

        # 创建每日计划条目
        return self.add_event(
            title=f"📋 每日计划 - {date_str}",
            start=date_str,
            description=f"今日安排:\n{schedule_text}",
            event_type="每日计划",
            source="Notion",
            status="待办",
        )

    def create_weekly_plan(self, week_start, events_by_day):
        """创建每周计划页面

        Args:
            week_start: 周一日期字符串 YYYY-MM-DD
            events_by_day: 按天分组的事件字典 {日期: [事件列表]}

        Returns:
            创建的页面对象
        """
        if not self.client:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        week_end_date = datetime.strptime(week_start, "%Y-%m-%d") + timedelta(days=6)
        week_end = week_end_date.strftime("%Y-%m-%d")

        # 构建周计划内容
        day_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        summary_lines = []

        for i in range(7):
            day_date = (datetime.strptime(week_start, "%Y-%m-%d") + timedelta(days=i)).strftime("%Y-%m-%d")
            day_events = events_by_day.get(day_date, [])
            event_count = len(day_events)
            summary_lines.append(f"{day_names[i]} ({day_date}): {event_count} 项安排")
            for event in day_events:
                time_str = event.get("start", "全天")
                if "T" in time_str:
                    time_str = time_str.split("T")[1][:5]
                summary_lines.append(f"  • {time_str} - {event['title']}")

        summary_text = "\n".join(summary_lines)

        return self.add_event(
            title=f"📊 每周计划 - {week_start} ~ {week_end}",
            start=week_start,
            end=week_end,
            description=f"本周概览:\n{summary_text}",
            event_type="每周计划",
            source="Notion",
            status="待办",
        )

    @staticmethod
    def parse_notion_event(page):
        """解析 Notion 页面为标准事件格式"""
        props = page.get("properties", {})

        title_prop = props.get("标题", {}).get("title", [])
        title = title_prop[0]["text"]["content"] if title_prop else "（无标题）"

        date_prop = props.get("日期", {}).get("date", {}) or {}
        start = date_prop.get("start", "")
        end = date_prop.get("end", "")

        desc_prop = props.get("描述", {}).get("rich_text", [])
        description = desc_prop[0]["text"]["content"] if desc_prop else ""

        status_prop = props.get("状态", {}).get("select", {}) or {}
        status = status_prop.get("name", "待办")

        type_prop = props.get("类型", {}).get("select", {}) or {}
        event_type = type_prop.get("name", "")

        google_id_prop = props.get("Google事件ID", {}).get("rich_text", [])
        google_event_id = google_id_prop[0]["text"]["content"] if google_id_prop else ""

        source_prop = props.get("来源", {}).get("select", {}) or {}
        source = source_prop.get("name", "")

        return {
            "id": page["id"],
            "title": title,
            "start": start,
            "end": end,
            "description": description,
            "status": status,
            "type": event_type,
            "google_event_id": google_event_id,
            "source": source,
        }
