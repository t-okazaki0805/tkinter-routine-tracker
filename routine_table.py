#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
周期予定ハイライト付きルーティンチェック表アプリケーション
"""
import calendar
from dataclasses import dataclass, field
from datetime import date
import json
from pathlib import Path
import sys
import tkinter as tk
from typing import Any, Dict, List, Optional, Set

from table_config import (
    APP_TITLE,
    CHECKBOX_SIZE,
    COLOR_BOX_BORDER,
    COLOR_BOX_CHECKED_FILL,
    COLOR_BOX_CHECKMARK,
    COLOR_BOX_DUE_BORDER,
    COLOR_DUE_BG,
    COLOR_FUTURE_BG,
    COLOR_GRID_BORDER,
    COLOR_HEADER_BG,
    COLOR_HEADER_TODAY_BG,
    COLOR_PAST_BG,
    COLOR_TEXT,
    DATA_ROW_HEIGHT,
    DAY_COL_WIDTH,
    GRID_CELL_OPTIONS,
    HEADER_ROW_HEIGHT,
    TASK_COL_WIDTH,
    TASKS,
    VIEWPORT_DAYS,
    WEEKDAYS_JA,
)


def _resolve_data_file_path() -> Path:
    """実行形態に応じたデータ保存先パスを返す（.app 化時は Application Support 配下）"""
    if getattr(sys, "frozen", False):
        return (
            Path.home()
            / "Library"
            / "Application Support"
            / "RoutineTable"
            / "routine_data.json"
        )
    return Path(__file__).resolve().parent / "routine_data.json"


DATA_FILE_PATH = _resolve_data_file_path()


@dataclass
class TaskConfig:
    """各タスクの定義と予定曜日・チェック状態"""

    name: str
    # 予定曜日（0=月, 1=火, 2=水, 3=木, 4=金, 5=土, 6=日）
    scheduled_weekdays: Set[int] = field(default_factory=set)
    checked_dates: Set[date] = field(default_factory=set)
    task_id: str = ""

    def is_scheduled_on(self, target_date: date, today: date) -> bool:
        """指定日が今日以降の予定曜日（赤ハイライト対象）かどうかを判定する。"""
        if target_date < today:
            return False
        return target_date.weekday() in self.scheduled_weekdays


class CheckboxCell(tk.Canvas):
    """スプレッドシート風のチェックボックスセル"""

    def __init__(
        self,
        parent: tk.Widget,
        width: int,
        height: int,
        on_toggle,
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._width = width
        self._height = height
        self._on_toggle = on_toggle
        self.bind("<Button-1>", lambda _event: self._on_toggle())

    def render(self, checked: bool, is_past: bool, is_due: bool) -> None:
        """セルの状態に応じて背景色とチェックボックスを描画する"""
        self.delete("all")

        if is_past:
            bg_color = COLOR_PAST_BG
        elif is_due:
            bg_color = COLOR_DUE_BG
        else:
            bg_color = COLOR_FUTURE_BG

        self.configure(bg=bg_color)

        cx = self._width // 2
        cy = self._height // 2
        half = CHECKBOX_SIZE // 2
        x0, y0, x1, y1 = cx - half, cy - half, cx + half, cy + half

        if checked:
            self._draw_checked_box(x0, y0, x1, y1, cx, cy, is_due)
        else:
            self._draw_unchecked_box(x0, y0, x1, y1, bg_color, is_due)

    def _draw_checked_box(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        cx: int,
        cy: int,
        is_due: bool,
    ) -> None:
        """チェック済みのボックスとチェックマークを描画する"""
        checked_color = COLOR_BOX_DUE_BORDER if is_due else COLOR_BOX_CHECKED_FILL
        self.create_rectangle(
            x0,
            y0,
            x1,
            y1,
            fill=checked_color,
            outline=checked_color,
            width=1.5,
        )
        # チェックマーク描画
        self.create_line(
            x0 + 3,
            cy,
            cx - 1,
            y1 - 4,
            x1 - 3,
            y0 + 4,
            fill=COLOR_BOX_CHECKMARK,
            width=2,
            capstyle=tk.ROUND,
            joinstyle=tk.ROUND,
        )

    def _draw_unchecked_box(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        bg_color: str,
        is_due: bool,
    ) -> None:
        """未チェックのボックス枠線を描画する"""
        outline_color = COLOR_BOX_DUE_BORDER if is_due else COLOR_BOX_BORDER
        self.create_rectangle(
            x0,
            y0,
            x1,
            y1,
            fill=bg_color,
            outline=outline_color,
            width=1.5,
        )


class RoutineTableApp:
    """ルーティン管理テーブルアプリケーション"""

    def __init__(
        self,
        root_window: tk.Tk,
        tasks: List[TaskConfig],
        today: Optional[date] = None,
        data_file: Optional[Path] = DATA_FILE_PATH,
    ) -> None:
        self.window = root_window
        self.window.title(APP_TITLE)
        self.window.configure(bg=COLOR_HEADER_BG)

        self.today = today or date.today()
        _, days_in_month = calendar.monthrange(self.today.year, self.today.month)
        self.dates: List[date] = [
            date(self.today.year, self.today.month, day)
            for day in range(1, days_in_month + 1)
        ]
        self.tasks = tasks
        self.data_file = data_file
        self._cells: Dict[tuple[int, int], CheckboxCell] = {}
        self._task_name_vars: List[tk.StringVar] = []
        self._save_after_id: Optional[str] = None

        self._build_table()
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_table(self) -> None:
        """表全体のウィジェットを構築・配置する（左列固定＋日付エリア横スクロール）"""
        container = tk.Frame(self.window, bg=COLOR_HEADER_BG)
        container.pack(fill="both", expand=True, padx=12, pady=12)
        container.grid_columnconfigure(1, weight=1)

        # 左側固定エリア（タスク名列）
        left_frame = tk.Frame(container, bg=COLOR_GRID_BORDER, bd=1)
        left_frame.grid(row=0, column=0, sticky="ns")

        for row_idx in range(2):
            corner_spacer = tk.Frame(
                left_frame,
                bg=COLOR_HEADER_BG,
                width=TASK_COL_WIDTH,
                height=HEADER_ROW_HEIGHT,
            )
            corner_spacer.grid(row=row_idx, column=0, **GRID_CELL_OPTIONS)

        # 右側スクロールエリア（日付ヘッダー＋チェックボックス）
        viewport_width = min(len(self.dates), VIEWPORT_DAYS) * DAY_COL_WIDTH
        right_canvas = tk.Canvas(
            container,
            bg=COLOR_HEADER_BG,
            highlightthickness=0,
            bd=0,
            width=viewport_width,
        )
        right_canvas.grid(row=0, column=1, sticky="nsew")

        h_scrollbar = tk.Scrollbar(
            container, orient="horizontal", command=right_canvas.xview
        )
        h_scrollbar.grid(row=1, column=1, sticky="ew", pady=(4, 0))
        right_canvas.configure(xscrollcommand=h_scrollbar.set)

        right_frame = tk.Frame(right_canvas, bg=COLOR_GRID_BORDER, bd=1)
        right_canvas.create_window((0, 0), window=right_frame, anchor="nw")

        self._build_date_headers(right_frame)
        self._build_task_rows(left_frame, right_frame)
        self._configure_grid_sizes(left_frame, right_frame)
        self._configure_scroll(right_frame, right_canvas, viewport_width)

    def _build_date_headers(self, right_frame: tk.Frame) -> None:
        """日付・曜日ヘッダーを構築する"""
        for col_idx, target_date in enumerate(self.dates):
            if target_date < self.today:
                header_bg = COLOR_PAST_BG
            elif target_date == self.today:
                header_bg = COLOR_HEADER_TODAY_BG
            else:
                header_bg = COLOR_HEADER_BG

            date_label = tk.Label(
                right_frame,
                text=f"{target_date.month}/{target_date.day}",
                bg=header_bg,
                fg=COLOR_TEXT,
                font=("Helvetica", 11, "bold"),
            )
            date_label.grid(row=0, column=col_idx, **GRID_CELL_OPTIONS)

            weekday_label = tk.Label(
                right_frame,
                text=WEEKDAYS_JA[target_date.weekday()],
                bg=header_bg,
                fg=COLOR_TEXT,
                font=("Helvetica", 11),
            )
            weekday_label.grid(row=1, column=col_idx, **GRID_CELL_OPTIONS)

    def _build_task_rows(
        self, left_frame: tk.Frame, right_frame: tk.Frame
    ) -> None:
        """タスク名行とチェックボックスセルを構築する"""
        for task_idx, task in enumerate(self.tasks):
            row_idx = task_idx + 2
            self._create_task_name_entry(left_frame, row_idx, task)

            for col_idx, target_date in enumerate(self.dates):
                cell = CheckboxCell(
                    right_frame,
                    width=DAY_COL_WIDTH,
                    height=DATA_ROW_HEIGHT,
                    on_toggle=lambda t_idx=task_idx, d=target_date: self._toggle_cell(
                        t_idx, d
                    ),
                )
                cell.grid(row=row_idx, column=col_idx, **GRID_CELL_OPTIONS)
                self._cells[(task_idx, col_idx)] = cell

            self._refresh_task_row(task_idx)

    def _create_task_name_entry(
        self, left_frame: tk.Frame, row_idx: int, task: TaskConfig
    ) -> None:
        """左列にタスク名編集用のテキストボックスセルを作成する"""
        name_cell = tk.Frame(
            left_frame,
            bg=COLOR_HEADER_BG,
            width=TASK_COL_WIDTH,
            height=DATA_ROW_HEIGHT,
        )
        name_cell.pack_propagate(False)
        name_cell.grid(row=row_idx, column=0, **GRID_CELL_OPTIONS)

        name_var = tk.StringVar(value=task.name)
        name_var.trace_add(
            "write",
            lambda *_args, t=task, v=name_var: self._on_task_name_change(t, v),
        )
        self._task_name_vars.append(name_var)

        task_entry = tk.Entry(
            name_cell,
            textvariable=name_var,
            bg=COLOR_HEADER_BG,
            fg=COLOR_TEXT,
            insertbackground=COLOR_TEXT,
            bd=0,
            highlightthickness=0,
            relief=tk.FLAT,
            font=("Helvetica", 12),
        )
        task_entry.pack(fill="both", expand=True, padx=(6, 4))
        task_entry.bind("<Return>", lambda _event: left_frame.focus_set())
        task_entry.bind("<Escape>", lambda _event: left_frame.focus_set())

    def _configure_grid_sizes(
        self, left_frame: tk.Frame, right_frame: tk.Frame
    ) -> None:
        """左右テーブルの列・行サイズを固定する"""
        left_frame.grid_columnconfigure(0, minsize=TASK_COL_WIDTH)
        for col_idx in range(len(self.dates)):
            right_frame.grid_columnconfigure(col_idx, minsize=DAY_COL_WIDTH)

        for frame in (left_frame, right_frame):
            frame.grid_rowconfigure(0, minsize=HEADER_ROW_HEIGHT)
            frame.grid_rowconfigure(1, minsize=HEADER_ROW_HEIGHT)
            for task_idx in range(len(self.tasks)):
                frame.grid_rowconfigure(task_idx + 2, minsize=DATA_ROW_HEIGHT)

    def _configure_scroll(
        self,
        right_frame: tk.Frame,
        right_canvas: tk.Canvas,
        viewport_width: int,
    ) -> None:
        """スクロール領域・初期スクロール位置・横スクロールイベントを設定する"""
        right_frame.update_idletasks()
        total_width = right_frame.winfo_reqwidth()
        total_height = right_frame.winfo_reqheight()
        right_canvas.configure(
            height=total_height,
            scrollregion=(0, 0, total_width, total_height),
        )
        self._scroll_to_today(right_canvas, total_width, viewport_width)

        # マウスホイール／Shift+ホイールで横スクロール
        def _on_horizontal_scroll(event: tk.Event) -> None:
            if event.delta == 0:
                return
            step = -1 if event.delta > 0 else 1
            right_canvas.xview_scroll(step, "units")

        right_canvas.bind_all("<Shift-MouseWheel>", _on_horizontal_scroll)

    def _scroll_to_today(
        self, canvas: tk.Canvas, total_width: int, viewport_width: int
    ) -> None:
        """今日の日付が画面中央付近に来るように横スクロール位置を調整する"""
        if total_width <= viewport_width:
            return
        today_index = next(
            (i for i, d in enumerate(self.dates) if d == self.today), 0
        )
        today_center_x = (today_index + 0.5) * DAY_COL_WIDTH
        target_left_x = max(0.0, today_center_x - viewport_width / 2)
        max_left_x = total_width - viewport_width
        clamped_left_x = min(target_left_x, max_left_x)
        canvas.xview_moveto(clamped_left_x / total_width)

    def _toggle_cell(self, task_idx: int, target_date: date) -> None:
        """チェック状態を切り替え、再描画して自動保存する"""
        task = self.tasks[task_idx]
        if target_date in task.checked_dates:
            task.checked_dates.remove(target_date)
        else:
            task.checked_dates.add(target_date)
        self._refresh_task_row(task_idx)
        self._save()

    def _on_task_name_change(self, task: TaskConfig, var: tk.StringVar) -> None:
        """タスク名変更を反映し、デバウンス付きで自動保存する"""
        task.name = var.get()
        if self._save_after_id is not None:
            self.window.after_cancel(self._save_after_id)
        self._save_after_id = self.window.after(300, self._save)

    def _save(self) -> None:
        """現在のタスク状態を JSON ファイルへ保存する"""
        self._save_after_id = None
        if self.data_file is not None:
            save_tasks(self.tasks, self.data_file)

    def _on_close(self) -> None:
        """ウィンドウ終了時に未保存の変更を保存してから閉じる"""
        if self._save_after_id is not None:
            self.window.after_cancel(self._save_after_id)
        self._save()
        self.window.destroy()

    def _refresh_task_row(self, task_idx: int) -> None:
        """指定タスク行の全セルを再描画する"""
        task = self.tasks[task_idx]
        for col_idx, target_date in enumerate(self.dates):
            cell = self._cells[(task_idx, col_idx)]
            checked = target_date in task.checked_dates
            is_past = target_date < self.today
            is_due = task.is_scheduled_on(target_date, self.today)
            cell.render(checked=checked, is_past=is_past, is_due=is_due)


def create_default_tasks() -> List[TaskConfig]:
    """設定ファイル（table_config.py）の TASKS から初期タスク一覧を生成する"""
    return [
        TaskConfig(
            task_id=str(item["id"]),
            name=str(item["name"]),
            scheduled_weekdays=set(item.get("weekdays", set())),
        )
        for item in TASKS
    ]


def save_tasks(tasks: List[TaskConfig], file_path: Path = DATA_FILE_PATH) -> None:
    """各タスクの表示名とチェック履歴を JSON ファイルへ保存する"""
    payload = {
        "task_states": {
            (task.task_id or task.name): {
                "name": task.name,
                "checked_dates": sorted(d.isoformat() for d in task.checked_dates),
            }
            for task in tasks
        }
    }
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _apply_task_states(
    tasks: List[TaskConfig], states: Dict[str, Dict[str, Any]]
) -> None:
    """task_states 形式の保存データをタスク一覧へ反映する"""
    for task in tasks:
        key = task.task_id or task.name
        if key not in states:
            continue
        state = states[key]
        task.name = str(state.get("name", task.name))
        task.checked_dates = {
            date.fromisoformat(d) for d in state.get("checked_dates", [])
        }


def load_tasks(file_path: Path = DATA_FILE_PATH) -> List[TaskConfig]:
    """コード側のタスク定義をマスターとし、JSON から表示名とチェック履歴を読み込む"""
    tasks = create_default_tasks()
    if not file_path.exists():
        save_tasks(tasks, file_path)
        return tasks

    data = json.loads(file_path.read_text(encoding="utf-8"))
    _apply_task_states(tasks, data.get("task_states", {}))
    return tasks


def run_application() -> None:
    """アプリケーションを起動する"""
    today = date.today()
    root = tk.Tk()
    tasks = load_tasks()
    RoutineTableApp(root, tasks=tasks, today=today, data_file=DATA_FILE_PATH)
    root.mainloop()


if __name__ == "__main__":
    run_application()
