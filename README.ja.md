<img align="right" src="skills/defense-ledger/assets/rabbit.jpg" width="150" alt="ノートパソコンを持つ Defense Ledger のウサギ">

# Defense Ledger — AI セキュリティスキル

[English](README.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [リリース](https://github.com/wing0828/defense-ledger/releases/latest) · [セキュリティ報告](SECURITY.md)

Claude Code、Codex、Grok Build、Antigravity で、セキュリティ対策の証跡を確認し、インシデント対応を演習できます。付属の Python ミドルウェアは Flask（WSGI）と FastAPI（ASGI）でリクエスト数を制限し、おとりのパスへのアクセスを遮断します。

## インストール

Node.js 22.20 以降を使い、プロジェクトのルートで [Skills CLI](https://github.com/vercel-labs/skills) を実行します。内容を確認してから、インストール先を選択してください。

```sh
npx skills add wing0828/defense-ledger --skill defense-ledger
```

一覧の確認だけなら `npx skills add wing0828/defense-ledger --list` を実行します。手動で導入する場合は [v1.4.0 の ZIP](https://github.com/wing0828/defense-ledger/releases/download/v1.4.0/defense-ledger-v1.4.0.zip) と [チェックサム](https://github.com/wing0828/defense-ledger/releases/tag/v1.4.0) を確認し、展開した `defense-ledger` フォルダーを丸ごと次の場所に置きます。

| ツール | プロジェクト内の配置先 | 呼び出し |
|---|---|---|
| Claude Code | `.claude/skills/` | `/defense-ledger` |
| Codex | `.agents/skills/` | `$defense-ledger` |
| Grok Build（ターミナル） | `.grok/skills/` | `/defense-ledger` |
| Grok Build（Agents Window）、Antigravity | `.agents/skills/` | `/defense-ledger` |

[ほかのツールと Web 版の手順](README.md#choose-your-ai-host)も参照できます。通常のチャットでは [SKILL.md](skills/defense-ledger/SKILL.md) と必要な資料だけを添付し、機密情報を除いた例で試してください。

```text
Defense Ledger を使って次の架空の事例を日本語でレビューしてください。
権限の削除依頼は完了済みですが、最新の有効権限一覧にはロールが残っています。
矛盾する証跡、未確認事項、担当者が再確認すべき点を分けてください。
外部への送信や実環境の変更は行わないでください。
```

## ローカルで検証する

macOS、Windows、Linux で Python 3.10 以降を使用します。インストールしたスキルのフォルダーで実行してください。Windows では `python3` を `python` に置き換えます。

```sh
python3 -I scripts/selfcheck.py --json
```

![おとりのパスは 404、通常のリクエストは 200、制限超過は 429。変更されたテスト用コピーを復元します。](docs/selfcheck.gif)

同じ接続元に通常のリクエストを 1 件だけ許可するテストです。おとりへのリクエストは枠を消費しません。`repairs=1` はテスト用コピーを 1 回復元した結果です。`ESCALATE` は模擬イベントを組み合わせた演習結果です。

## アプリケーションへの組み込み

**インストールだけでは通信を遮断しません。** [guard.py](skills/defense-ledger/scripts/guard.py) を確認し、プロジェクトに `defense_guard.py` としてコピーしてください。既存のアプリに合う方を選びます。

```python
from defense_guard import ASGIGuard, Guard

policy = dict(limit=30, window=10, decoy_paths=["/lab-token"], observe_only=True)
flask_app.wsgi_app = Guard(flask_app.wsgi_app, **policy)
application = ASGIGuard(api, **policy)
```

- 監視モードではすべてのリクエストがアプリに届きます。未使用のパスを指定し、プロキシが渡す接続元、正規のアクセス、誤検知を確認します。
- 遮断する場合は `observe_only=False` で新しいインスタンスを作成します。同一ホストで SQLite を共有するときはモードごとに専用のデータベースを用意します。
- ファイル監視は新しいフォルダーに作成したおとり専用です。復元には別の使い捨てコピーと、信頼できる経路から入手した SHA-256 を使います。追加の Ed25519 署名検証には `cryptography` が必要です。
- ローカルの読み取り権限は OS 側で管理します。Windows 4663 と macOS NOTIFY_OPEN の連携には、権限を付与した外部の収集ツールが必要です。

[運用と切り戻し](skills/defense-ledger/references/protection.md) · [おとりと署名検証](skills/defense-ledger/references/signals.md) · [対応演習](skills/defense-ledger/references/drill.md) · [調査した 77 件](docs/survey.md) · [MIT](LICENSE)
