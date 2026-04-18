# ask_gemini — 自律型AI連携システム（Claude Code × Gemini）

## 1. 目的

Claude Code 単独での開発において、エラー解決のループや局所解への陥落を防ぐこと及びAPIコストの最適化のため、Gemini API をコードレビュアーとして介入させるシステム。

## 2. システム概観

Claude Code が実装と問題解決の主体となり、エラー解決に失敗した際に macOS のサブプロセスとして本スクリプトを呼び出す。本スクリプトは指定されたソースコードファイルと Claude の思考の要約を結合して Gemini API に送信し、Gemini のレビュー結果を標準出力（stdout）経由で Claude Code に返却する。返却された Gemini の見解をもとに Claude が再検討し、実装は引き続き Claude Code が続ける。

```
Claude Code ──(エラー解決失敗)──▶ ask_gemini.py ──▶ Gemini API
     ▲                                                     │
     └─────────────── レビュー結果（stdout）───────────────┘
```

## 3. セットアップ

### 依存パッケージ

```bash
pip install google-genai
```

### APIキーの設定

`~/.zshrc` 等に以下を追記する。

```bash
export GEMINI_API_KEY="your_api_key_here"
```

APIキーは [Google AI Studio](https://aistudio.google.com/app/apikey) で発行できる。

## 4. 使い方

### 初回実行

引数なしで実行する。状態ファイルが初期化され、次回以降の実行フォーマットが案内される。

```bash
python3 ask_gemini.py
```

### 通常実行

```bash
python3 ask_gemini.py --summary "エラーの原因が特定できないためレビューを依頼します" --files src/main.py src/utils.py
```

- `--summary`：エラーの状況、試みた解決策、特定できない点を1〜3段落でまとめた要約テキスト
- `--files`：レビュー対象のソースコードファイルパス（スペース区切り、最大10個）

正常時は以下のような形式で標準出力に返る。

```
## エラーの直接原因

（Gemini によるコードレビュー本文）

---
【Claude Codeへの指示】
上記の Gemini レビュー結果をもとに実装を再検討・修正してください。
修正後もエラーが解消しない場合は、再度 ask_gemini.py を実行してください。
```

## 5. 動作フロー

| 実行回数 | 状態カウント | 出力内容 |
|:---:|:---:|------|
| 1回目（引数なし） | 0 | 状態初期化 ＋ 次回実行の引数フォーマット案内 |
| 2〜3回目 | 1, 2 | Gemini レビュー結果 ＋ 再試行を促すプロンプト |
| 4回目 | 3 | Gemini レビュー結果 ＋ 人間への判断要請プロンプト |

実行回数は `/tmp/ask_gemini_state.json` で追跡される。

## 6. 注意事項

- 状態ファイルは `/tmp` に保存されるため、**システム再起動でリセットされる**。再起動後は1回目（引数なし）から再開となる
- 新しいエラーに取り組む際は、引数なしで実行して状態を明示的にリセットすること

## 7. 非機能要件

- **動作環境**：macOS
- **セキュリティ**：APIキーはスクリプト内にハードコードせず、環境変数 `GEMINI_API_KEY` から動的に読み込む
- **パフォーマンス**：外部CLIツールのサブプロセス呼び出しは避け、Python SDK（`google-genai`）による直接通信を実装
- **ステートレス性**：文脈の維持は Claude Code が生成する `--summary` に依存する
