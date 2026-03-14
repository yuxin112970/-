"""Google Calendar API 集成模块"""

import os
import json
from datetime import datetime, timedelta

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config import Config


class GoogleCalendarClient:
    """Google Calendar API 客户端"""

    def __init__(self):
        self.creds = None
        self.service = None

    def authenticate(self):
        """进行 OAuth2 认证，获取访问令牌"""
        if os.path.exists(Config.GOOGLE_TOKEN_FILE):
            self.creds = Credentials.from_authorized_user_file(
                Config.GOOGLE_TOKEN_FILE, Config.GOOGLE_SCOPES
            )

        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                if not os.path.exists(Config.GOOGLE_CREDENTIALS_FILE):
                    raise FileNotFoundError(
                        f"找不到 Google 凭证文件: {Config.GOOGLE_CREDENTIALS_FILE}\n"
                        "请从 Google Cloud Console 下载 OAuth 客户端凭证。"
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    Config.GOOGLE_CREDENTIALS_FILE, Config.GOOGLE_SCOPES
                )
                self.creds = flow.run_local_server(port=0)

            with open(Config.GOOGLE_TOKEN_FILE, "w") as token_file:
                token_file.write(self.creds.to_json())

        self.service = build("calendar", "v3", credentials=self.creds)
        return True

    def is_authenticated(self):
        """检查是否已认证"""
        return self.service is not None

    def get_events(self, days_ahead=7, calendar_id="primary"):
        """获取未来指定天数内的日历事件

        Args:
            days_ahead: 获取未来多少天的事件
            calendar_id: 日历ID，默认为主日历

        Returns:
            事件列表
        """
        if not self.service:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        now = datetime.utcnow()
        time_min = now.isoformat() + "Z"
        time_max = (now + timedelta(days=days_ahead)).isoformat() + "Z"

        result = (
            self.service.events()
            .list(
                calendarId=calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )

        return result.get("items", [])

    def get_today_events(self, calendar_id="primary"):
        """获取今天的所有事件"""
        if not self.service:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        now = datetime.utcnow()
        start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)

        result = (
            self.service.events()
            .list(
                calendarId=calendar_id,
                timeMin=start_of_day.isoformat() + "Z",
                timeMax=end_of_day.isoformat() + "Z",
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )

        return result.get("items", [])

    def get_week_events(self, calendar_id="primary"):
        """获取本周的所有事件"""
        if not self.service:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        now = datetime.utcnow()
        start_of_week = now - timedelta(days=now.weekday())
        start_of_week = start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_week = start_of_week + timedelta(days=7)

        result = (
            self.service.events()
            .list(
                calendarId=calendar_id,
                timeMin=start_of_week.isoformat() + "Z",
                timeMax=end_of_week.isoformat() + "Z",
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )

        return result.get("items", [])

    def create_event(self, summary, start_time, end_time, description="", calendar_id="primary"):
        """在 Google Calendar 中创建事件

        Args:
            summary: 事件标题
            start_time: 开始时间 (datetime)
            end_time: 结束时间 (datetime)
            description: 事件描述
            calendar_id: 日历ID

        Returns:
            创建的事件对象
        """
        if not self.service:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        event = {
            "summary": summary,
            "description": description,
            "start": {"dateTime": start_time.isoformat(), "timeZone": "Asia/Shanghai"},
            "end": {"dateTime": end_time.isoformat(), "timeZone": "Asia/Shanghai"},
        }

        return (
            self.service.events()
            .insert(calendarId=calendar_id, body=event)
            .execute()
        )

    def update_event(self, event_id, updates, calendar_id="primary"):
        """更新 Google Calendar 中的事件

        Args:
            event_id: 事件ID
            updates: 要更新的字段字典
            calendar_id: 日历ID

        Returns:
            更新后的事件对象
        """
        if not self.service:
            raise RuntimeError("请先调用 authenticate() 进行认证")

        event = (
            self.service.events()
            .get(calendarId=calendar_id, eventId=event_id)
            .execute()
        )

        event.update(updates)

        return (
            self.service.events()
            .update(calendarId=calendar_id, eventId=event_id, body=event)
            .execute()
        )

    @staticmethod
    def parse_event(event):
        """解析 Google Calendar 事件为标准格式

        Returns:
            dict: 包含 id, title, description, start, end, is_all_day 的字典
        """
        start = event.get("start", {})
        end = event.get("end", {})
        is_all_day = "date" in start

        if is_all_day:
            start_time = start.get("date", "")
            end_time = end.get("date", "")
        else:
            start_time = start.get("dateTime", "")
            end_time = end.get("dateTime", "")

        return {
            "id": event.get("id", ""),
            "title": event.get("summary", "（无标题）"),
            "description": event.get("description", ""),
            "start": start_time,
            "end": end_time,
            "is_all_day": is_all_day,
            "status": event.get("status", "confirmed"),
            "link": event.get("htmlLink", ""),
        }
