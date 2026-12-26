# mindmap_drive — AGENTS.md

## プロジェクト概要

自分専用のマインドマップ（アウトライン型）Webアプリ。PC・スマホのブラウザから動作し、データは Google Drive 上に 1マップ = 1 JSONファイル（OAuth、`drive.file` スコープ）として保存する。

- 想定ユーザー: 本人のみ（マルチユーザー・共同編集は対象外）
- 操作スタイル: `@xyflow/react` + `d3-hierarchy` のキャンバス表示（ドラッグ&ドロップ再親子付け対応）+ キーボード中心の高速入力
- リポジトリ: `https://github.com/rouninnomi/mindmap_drive`（Public）

## 技術方針・4層 DDD レイヤー構成

フロントエンドオンリー（React 19 + TypeScript + Vite、専用バックエンドなし）。依存の向きは常に **外側 → 内側** とする。

```text
src/
  domain/          # エンティティ・値オブジェクト・リポジトリIF（React・Google Drive・ブラウザAPIに一切非依存）
  application/     # ユースケース・Undo/Redo・自動保存（React・Google Drive・ブラウザAPIに一切非依存）
  infrastructure/  # Google Drive API アダプタ、OAuth、リポジトリ実装
  presentation/    # React コンポーネント・hooks・レイアウト計算
```

- 実装順: `domain` → `application` → `infrastructure` → `presentation`
- 命名規則: ドキュメントは日本語、コード中の識別子・コメントは英語命名を基本とする

## 開発・検証コマンドと完了基準

| コマンド | 用途 |
| :--- | :--- |
| `npm run dev` | 開発サーバー起動（`http://localhost:5173`） |
| `npm run lint` | Lint 実行（`oxlint`） |
| `npm test` | 単体テスト実行（`vitest run`） |
| `npm run build` | 型チェック（`tsc -b`）+ 本番ビルド（`vite build`） |
| `npm run preview` | ビルド成果物のプレビュー |

- **完了基準**: コード変更時は `npm run lint`、`npm test`、`npm run build` の3つすべてが通過していること。

## ドキュメント一覧

- `docs/requirements.md` — 要件定義書
- `docs/domain-model.md` — ドメインモデル（集約・エンティティ・VO・リポジトリIF・ユビキタス言語）
- `docs/architecture.md` — アーキテクチャ設計
- `docs/task.md` — 実装タスク一覧
- `docs/status.md` — 現在のフェーズ状況と変更履歴

## デプロイ・安全制約

- **ホスティング**: Cloudflare Pages（`https://mindmap-drive.pages.dev`）。GitHub Pages は廃止済み。
- **`master` 自動デプロイ注意**: `master` ブランチへの push が本番自動デプロイをトリガーする。作業はローカルブランチで行い、`master` へ直接 push しないこと。
- **COOP ヘッダー維持**: `public/_headers` の `Cross-Origin-Opener-Policy: same-origin-allow-popups` は GIS ポップアップ認証に必須のため削除・緩和しないこと。
- **秘密情報・Public 制約**: `.env`・認証情報をコミットしないこと。本リポジトリは Public のため、個人情報・非公開事業計画・ローカル固有パスを記載しないこと。
