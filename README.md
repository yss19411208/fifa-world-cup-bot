# FIFA World Cup Discord Bot

Pythonで動く、無料構成のFIFA World Cup速報Discord botです。Discord bot token以外の有料サービスは使いません。

## 確認済みの前提

- このリポジトリ作成時点の対象大会は `2026 FIFA World Cup` です。ESPN scoreboard endpoint が `FIFA World Cup` / `season.year: 2026` / `slug: fifa.world` を返すことを確認済みです。
- データ取得元は ESPN の無料・キーなし scoreboard endpoint です。FIFA公式APIではなく、ESPNの公開JSON endpointに依存します。
- `details` には `Goal` / `Own Goal`、得点時刻、得点者、得点チームが入ることを完了済み試合で確認済みです。
- 完全なリアルタイムpushではなくポーリングです。遅延は `POLL_SECONDS` とESPN側の更新速度に依存します。

情報源:

- ESPN scoreboard endpoint: <https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.world/scoreboard>
- ESPN standings endpoint: <https://site.web.api.espn.com/apis/v2/sports/soccer/fifa.world/standings?season=2026>
- discord.py: <https://pypi.org/project/discord.py/>。PyPI上で `2.7.1`、Python `>=3.8`、MIT License と確認済みです。
- python-dotenv: <https://pypi.org/project/python-dotenv/>。PyPI上で `1.2.2`、Python `>=3.10` と確認済みです。
- aiohttp: <https://pypi.org/project/aiohttp/>。PyPI上で `3.14.1`、Python `>=3.10` と確認済みです。
- tzdata: <https://pypi.org/project/tzdata/>。PyPI上で `2026.2`、IANA time zone data fallback と確認済みです。Windowsなど、OS側にタイムゾーンDBがない環境で必要です。

## 機能

- キックオフ通知: `X vs Y`
- ゴール通知: スコア、得点者、得点チーム、分数
- オウンゴール、PKゴールの表示
- ハーフタイム、後半開始、試合終了などの状態通知
- 再起動後の重複通知防止
- `.env` による秘密情報と設定の管理
- 任意のチームだけ通知する `TEAM_FILTERS`
- `/standings`: 全グループ順位を表示
- `/next`: 次の試合を表示
- 通知・コマンド内の国名を日本語名と国旗絵文字で表示

## 前提環境

- Python 3.10以降
- Windows / Linux / macOSで動作する想定です。
- Windowsでは `Asia/Tokyo` などのIANAタイムゾーン名を扱うため、`tzdata` を依存関係に含めています。
- 自宅サーバーで常駐起動する場合は、systemd、タスクスケジューラ、Dockerなど好きな方法で `python main.py` を維持してください。

## セットアップ

手順1: 仮想環境を作成します。

理由: サーバー全体のPython環境を汚さず、依存関係のバージョン差異を避けるためです。

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Linuxの場合:

```bash
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

手順2: 依存関係をインストールします。

理由: Discord接続、`.env` 読み込み、非同期HTTP取得に必要です。

```powershell
python -m pip install -r requirements.txt
```

手順3: `.env` を作成します。

理由: Discord tokenや送信先channel IDをコードに書かないためです。

```powershell
Copy-Item .env.example .env
```

`.env` の最低限必要な値:

```env
DISCORD_TOKEN=実際のDiscord bot token
DISCORD_CHANNEL_ID=通知したいチャンネルID
```

注意点:

- Discord tokenは秘密情報です。`.env` は `.gitignore` に入れてあります。
- `DISCORD_CHANNEL_ID` は数値だけにしてください。
- `POLL_SECONDS` は10秒未満にできません。無料endpointへ過度なアクセスを避けるためです。
- Windowsのコンソールで国名や選手名の文字化け・出力エラーが出る場合は、起動前に `$env:PYTHONUTF8=1` を指定してください。

## コマンド

このbotはslash commandを使います。Discord公式ドキュメントでは、アプリをサーバーへ入れるときに `bot` scope と `applications.commands` scope を追加する流れが説明されています。コマンドが表示されない場合は、OAuth2 / Installation の招待URLで `applications.commands` が含まれているか確認して、botを再招待してください。

```text
/standings
```

全グループの順位を表示します。表示項目は順位、チーム名、勝点、試合数、勝-分-敗、得失点差、得点/失点です。

```text
/next
```

直近8試合を表示します。

```text
/next count:12
```

表示数を指定します。コード側で1から25の範囲に丸めます。

手順4: botを起動します。

```powershell
python main.py
```

## Discord側の注意点

- botをサーバーへ招待するとき、対象チャンネルで `Send Messages` と `View Channel` 権限が必要です。
- このbotはメッセージ内容を読む必要がないため、Message Content Intentは不要です。
- `DISCORD_CHANNEL_ID` に指定したチャンネルへ送信できない場合、起動後にエラーになります。

## 通知例

```text
【キックオフ】
Japan vs Sweden
前半 1' / Japan 0-0 Sweden
```

```text
【ゴール】
Japan 1-0 Sweden
42' Japan: Taro Yamada
状況: 前半 42'
```

```text
【ハーフタイム】
Japan 1-0 Sweden
状況: HT
```

## 無料構成の制約

- ESPN endpointは無料・キーなしですが、公式に安定性やレート制限が保証された有料APIではありません。
- ESPN側のデータ更新が遅れた場合、Discord通知も遅れます。
- ESPNのJSON構造が変わると修正が必要です。
- 情報源が確認できない項目は通知しません。得点者がレスポンスにない場合は `得点者不明` と表示します。
