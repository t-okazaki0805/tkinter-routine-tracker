# ルーティンチェック表アプリケーション

Tkinter を用いたスプレッドシート風のルーティン管理デスクトップアプリケーションです。当月1日〜末日までのタスク達成状況と予定曜日を色分け表示し、チェック状態やタスク名を JSON ファイルへ自動保存します。

## 機能

- **当月分のカレンダー表示と横スクロール**
  - 実行日の属する月の1日〜末日を自動生成して表示します。
  - 左端のタスク名列を固定したまま、日付エリアを水平スクロールバーや `Shift + マウスホイール` で横スクロールできます（起動時は今日が中央付近に来るよう自動調整されます）。
- **状態に応じた自動色分け**
  - **過去日**：ヘッダーおよびセル背景をグレー（`#d9d9d9`）で表示
  - **今日**：日付・曜日ヘッダーをミントグリーン（`#b7e1cd`）で表示
  - **今日以降の予定曜日**：薄い赤背景（`#f4cccc`）＋赤枠／赤チェック（`#cc0000`）で強調表示
- **タスク名の直接編集**
  - 左列のテキストボックスからタスク名を直接編集できます（`Enter` / `Esc` でフォーカス解除）。
- **JSON への自動保存**
  - チェックの切り替え時、タスク名変更の 300ms 後、およびウィンドウ終了時に `routine_data.json` へ自動保存します。
  - 設定ファイル（`table_config.py`）でタスク構成・予定曜日を一元管理しつつ、`task_id` をキーとして表示名とチェック履歴を保持します。

## 実行方法

1. 設定テンプレートをコピーして `table_config.py` を作成します（初回のみ）：

```bash
cp table_config_sample.py table_config.py
```

2. アプリケーションを起動します：

```bash
python3 routine_table.py
```

## 必要条件

- Python 3.x（外部パッケージ不要・標準ライブラリのみ）
- Tkinter（標準ライブラリに含まれています）

Linux 環境で Tkinter が別パッケージとして提供されている場合は、以下を実行してインストールしてください：

```bash
sudo apt-get install python3-tk
```

## カスタマイズ（タスク・予定曜日の変更）

`table_config.py` 内の `TASKS`、配色（`COLOR_*`）、レイアウトサイズ（`TASK_COL_WIDTH` 等）を編集することで、ロジックコードを触らずに設定を変更できます（曜日は `0=月, 1=火, 2=水, 3=木, 4=金, 5=土, 6=日`）。

- サンプル設定（`table_config_sample.py`）：
  - `タスク1`：予定曜日なし（`set()`）
  - `タスク2`：月・水・金（`{0, 2, 4}`）
  - `タスク3`：火・木（`{1, 3}`）
  - `タスク4`：土・日（`{5, 6}`）

## スタンドアロンアプリ化（macOS `.app`）

PyInstaller を使って、ダブルクリックで起動できる `.app` バンドル（`dist/ルーティンチェック表.app`）を作成できます。

```bash
pip3 install pyinstaller
python3 -m PyInstaller --clean --windowed --noconfirm --name "ルーティンチェック表" routine_table.py
```

## データ保存先の違い

通常起動（開発・テスト用）とスタンドアロン版（普段使い用）で、保存される JSON ファイルの場所が分かれています。

- **通常起動（`python3 routine_table.py`）**：このフォルダ内の `routine_data.json`
- **スタンドアロン版（`ルーティンチェック表.app`）**：`~/Library/Application Support/RoutineTable/routine_data.json`

## ファイル構成

- `table_config_sample.py` - 設定ファイルのテンプレート（初回セットアップ時に `table_config.py` へコピーして使用）
- `table_config.py` - タスク一覧・予定曜日・配色・レイアウトサイズの設定ファイル（`.gitignore` 対象）
- `routine_table.py` - ルーティンチェック表アプリケーション本体
  - `TaskConfig` - タスク定義・予定曜日判定
  - `CheckboxCell` - Canvas ベースのチェックボックスセル描画
  - `RoutineTableApp` - 画面構築・スクロール・自動保存制御
- `routine_data.json` - タスクごとの表示名・チェック履歴（`task_states` 形式）

## ライセンス

MITライセンス
