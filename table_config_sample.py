#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ルーティンチェック表の設定ファイル
タスク一覧・予定曜日・配色・レイアウトサイズをここで一元管理します。
"""
from typing import Any, Dict, List

# アプリケーションタイトル
APP_TITLE = "ルーティンチェック表"

# 曜日表記（date.weekday() の 0=月 〜 6=日 に対応）
WEEKDAYS_JA: List[str] = ["月", "火", "水", "木", "金", "土", "日"]

# タスク一覧と予定曜日
# 曜日番号: 0=月, 1=火, 2=水, 3=木, 4=金, 5=土, 6=日
TASKS: List[Dict[str, Any]] = [
    {"id": "task_1", "name": "タスク1", "weekdays": set()},       # 予定曜日なし
    {"id": "task_2", "name": "タスク2", "weekdays": {0, 2, 4}},   # 月, 水, 金
    {"id": "task_3", "name": "タスク3", "weekdays": {1, 3}},      # 火, 木
    {"id": "task_4", "name": "タスク4", "weekdays": {5, 6}},      # 土, 日
]

# カラーパレット（スプレッドシート風）
COLOR_GRID_BORDER = "#c8c8c8"
COLOR_HEADER_BG = "#ffffff"
COLOR_HEADER_TODAY_BG = "#b7e1cd"
COLOR_PAST_BG = "#d9d9d9"
COLOR_FUTURE_BG = "#ffffff"
COLOR_DUE_BG = "#f4cccc"
COLOR_TEXT = "#222222"

COLOR_BOX_BORDER = "#666666"
COLOR_BOX_DUE_BORDER = "#cc0000"
COLOR_BOX_CHECKED_FILL = "#777777"
COLOR_BOX_CHECKMARK = "#ffffff"

# レイアウト定数
TASK_COL_WIDTH = 130
DAY_COL_WIDTH = 50
HEADER_ROW_HEIGHT = 28
DATA_ROW_HEIGHT = 32
CHECKBOX_SIZE = 16
VIEWPORT_DAYS = 15  # 初期表示する日数の目安（横スクロールで当月全体を表示）
GRID_CELL_OPTIONS: Dict[str, Any] = {
    "sticky": "nsew",
    "padx": (0, 1),
    "pady": (0, 1),
}
