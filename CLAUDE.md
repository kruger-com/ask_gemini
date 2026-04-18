# Claude Code 向け指示：ask_gemini システム

## Gemini レビュー依頼のタイミング

- 同一のエラーに対して **1回以上** の修正を試みたが解消できない場合、`ask_gemini.py` を呼び出して第三者のコードレビューを要請すること。呼び出しにユーザーの許可は不要。

## 実行手順
一度だけ引数なしで実行する。２度目以降はプログラムから返される指示に従う。

```bash
python3 /Users/taito/workspace/ask_gemini/ask_gemini.py
```

## 注意事項

- `GEMINI_API_KEY` 環境変数が未設定の場合はエラーになる（~/.zshrc で設定が必要）
- 依存パッケージ: `pip install google-genai`
