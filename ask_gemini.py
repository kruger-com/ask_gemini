#!/usr/bin/env python3
import argparse
import json
import os
import sys
from pathlib import Path

STATE_FILE = "/tmp/ask_gemini_state.json"

SYSTEM_PROMPT = """\
あなたはシニアソフトウェアエンジニア兼コードレビュアーです。
以下に提示するソースコードと問題の要約、今までの思考の過程を精査し、エラーの根本原因と具体的な解決策を説明してください。

レビュー時の観点:
- エラーの直接原因と根本原因の区別
- 見落とされがちな副作用・依存関係の問題
- 実装者が試みた方法の問題点
- コード記述例、関数名などの具体例は不要
"""

FIRST_RUN_PROMPT = """\
ask_gemini.py を初回起動しました。状態ファイルを初期化しました。

次回の実行時は以下の引数を指定してください:

  python3 ask_gemini.py \\
    --summary "エラーの内容・試みた解決策・特定できない点の要約" \\
    --files src/main.py src/utils.py ...

引数の説明:
  --summary  : エラー状況と試行内容、今までの思考過程を1〜3段落程度にまとめた要約テキスト（必須）
  --files    : レビュー対象のソースコードファイルパス（スペース区切り、最大10個）

準備ができたら上記の形式で再度実行してください。\
"""

RETRY_PROMPT = """
---
【Claude Codeへの指示】
上記の Gemini レビュー結果をもとに実装を再検討・修正してください。
修正後もエラーが解消しない場合は、再度 ask_gemini.py を実行してください。

python3 ask_gemini.py \\
    --summary "エラーの内容・試みた解決策・特定できない点の要約" \\
    --files src/main.py src/utils.py ...(レビュー対象のソースコードファイルパス)
"""

FINAL_PROMPT = """
---
【Claude Codeへの指示】
上記の Gemini レビュー結果をもとに実装を最終確認・修正してください。
それでもエラーが解消しない場合は、自己判断での続行をやめ、人間（ユーザー）に状況を報告して判断を仰いでください。
これ以上の自動レビューは行いません。\
"""


def load_state() -> dict:
    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"count": 0}


def save_state(state: dict) -> None:
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Claude Code から Gemini にコードレビューを依頼するスクリプト"
    )
    parser.add_argument("--summary", type=str, help="エラー状況の要約テキスト")
    parser.add_argument(
        "--files", nargs="+", metavar="FILE", help="レビュー対象ファイルのパス（最大10個）"
    )
    args = parser.parse_args()

    # FR-1: 引数なし → FR-4（初回起動）
    if not args.summary and not args.files:
        # FR-4: 状態ファイルを初期化（存在してもリセット）
        save_state({"count": 0})

        # FR-5: カウント読み込み・インクリメント
        state = load_state()
        count = state["count"]
        state["count"] = count + 1
        save_state(state)

        # FR-6: count=0 → 引数フォーマット案内を返す
        print(FIRST_RUN_PROMPT)
        return

    try:
        # FR-2: ファイル検証・読み込み
        files_content = ""
        if args.files:
            for path_str in args.files[:10]:
                path = Path(path_str)
                if not path.exists():
                    print(
                        f"エラー: ファイルが見つかりません: {path_str}",
                        file=sys.stderr,
                    )
                    sys.exit(1)
                content = path.read_text(encoding="utf-8")
                files_content += f"\n\n--- {path_str} ---\n{content}"

        # プロンプト結合
        summary_text = args.summary or ""
        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"## 問題の要約\n{summary_text}"
            f"{files_content}"
        )

        # FR-3: Gemini API 通信
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            print(
                "エラー: 環境変数 GEMINI_API_KEY が設定されていません。"
                " ~/.zshrc 等で export GEMINI_API_KEY='your_key' を設定してください。",
                file=sys.stderr,
            )
            sys.exit(1)

        from google import genai

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        gemini_response = response.text

        # FR-5: カウント読み込み・インクリメント
        state = load_state()
        count = state["count"]
        state["count"] = count + 1
        save_state(state)

        # FR-6: カウント値に応じて出力を切り替え
        if count <= 2:
            print(gemini_response + RETRY_PROMPT)
        else:
            print(gemini_response + FINAL_PROMPT)

    except Exception as e:
        print(f"スクリプト実行中にエラーが発生しました: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
