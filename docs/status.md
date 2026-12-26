# 現在のフェーズ状況と変更履歴 — mindmap_drive

## 現在のステータス（2026-12-26 時点）

- **実装状況**: `docs/task.md` のコード側タスクは完了（5節「仕上げ」含む）。単体テスト45件、`npm run lint`・`npm test`・`npm run build` 通過確認済み。
- **現行ホスティング**: Cloudflare Pages（`https://mindmap-drive.pages.dev`）。`master` ブランチへの push で自動ビルド・本番デプロイされる。
  - GitHub Pages（`.github/workflows/deploy.yml` および `vite.config.ts` の `GITHUB_PAGES` 分岐）は 2026-09-20 に廃止済み。
- **残課題**: 真の狭幅（スマホ実機）ビューポートでの目視確認のみ（必須ではない）。
- **Google Cloud Console**: 専用プロジェクトの OAuth クライアントID発行済み。承認済み JavaScript 生成元にローカル開発オリジンと `https://mindmap-drive.pages.dev` を登録済み。

## 主な実装・変更履歴

### 初期実装〜キャンバス表示化

- 表示方式をアウトライン箇条書き表示から `@xyflow/react`（React Flow）+ `d3-hierarchy` 自動レイアウトのキャンバス表示へ変更（`docs/requirements.md` 3節・4.3節注記、`docs/architecture.md` 3.5節、`docs/task.md` 4.5節）。ドラッグ&ドロップでの再親子付け（`MindMap.moveNode`）に対応。ドメイン層の親子ツリー構造は変更していない。
- プレゼンテーション層（`src/presentation/`）: `useMindMapCatalog` / `useMindMapEditor`、`LoginButton`、`MapListPage`、`MapEditorPage` / `MindMapCanvasNode`、`AttachmentViewer`、`Toolbar`、`canvasLayout.ts` を実装。
- キーボード操作モデルを「選択（selected）」と「文字入力（editing）」の2モードに変更:
  - クリックで選択（地の文表示）。選択中・文字入力中とも `Enter` で兄弟ノード追加、`Tab` で子ノード追加。既存ノードのテキスト編集はダブルクリック、`Esc` で選択状態のまま文字入力のみ抜ける。
  - `Backspace` / `Delete` は選択中に即削除。折りたたみ/展開は選択中のみ `Ctrl+←` / `Ctrl+→`。画像添付は `Ctrl+I` とノードへのドラッグ&ドロップに対応。
  - ノード本体ドラッグ時のクリック判定は pointerdown/up の移動量で自前判定に変更。折りたたみマーカー（▾/▸）は拡大して右側に配置。未使用の接続ハンドルは非表示化。
- 結合テストで確認・修正した代表不具合: インデント/アウトデント直後のテキスト消失、Undo/Redo 直後のフォーカス喪失、React Flow の `.react-flow` 高さ0描画、ノードラッパーによるフォーカス奪取、新規ノード作成直後の自動フォーカス失敗（`requestAnimationFrame` 再試行で解消）。
- 画像添付（`Ctrl+I`）のアップロード・保存・サムネイル表示・Undo/Redo・再読み込み復元を確認済み。
- 手動結合確認（マップ作成→編集→画像添付→Undo/Redo→自動保存→再読み込み復元）を実施済み。
- 当初 GitHub Pages で公開設定していたが、下記の COOP ヘッダー制約により Cloudflare Pages へ移行した。

### 公開後の機能追加・修正（2026-09-19〜20）

- 選択中・文字入力中とも `Enter` で兄弟追加 / `Tab` で子追加に統一。文字入力中 `Shift+Enter` でカーソル位置分割（`MindMap.splitNode`）、`Ctrl+クリック` / `Shift+クリック` で兄弟複数選択 + `Enter` でマージ統合（`MindMap.mergeNodes`）、全展開 / 全折りたたみ（`MindMap.expandAll` / `collapseAll`）を追加。
- `↑` / `↓` の移動先を DFS 順から同じ親の兄弟間のみに変更。選択・文字入力開始時に画面中央へ自動パンする機能を追加。
- 日本語 IME 変換中に `commitIfChanged` が発火する不具合を修正（`event.isComposing` 中はコミット・ショートカット処理をスキップ）。文字入力中の自動保存・Undo 記録をノード離脱時のみに変更。
- 画像添付に `Ctrl+V` クリップボード貼り付けを追加。レイアウト `separation` 調整で重なりを解消し、保存先を `images/<mapId>/` サブフォルダへ整理（フォルダ作成競合バグも修正）。
- Google アクセストークンを `sessionStorage` に保持し、同一タブ内の再読み込みで再ログイン不要に変更。
- `toggleCollapse` での再展開を直下の子ノードまでの表示に限定（孫以降は折りたたみを維持）。
- 全展開 / 全折りたたみのショートカットを `Ctrl+Shift+9`/`0` から `Ctrl+Shift+→`/`←` に変更（ブラウザのタブ切り替えとの衝突回避、`MapEditorPage.tsx` で単一ノード用ハンドラの誤発火をガード）。

### GitHub Pages から Cloudflare Pages への移行（2026-09-20）

- **症状**: GitHub Pages 上で Google ログイン同意画面のポップアップが閉じた後も `GoogleAuthRequiredError` で常に失敗（ローカル `http://localhost:5173` では正常）。
- **原因**: Google Identity Services のポップアップ完了検知が `Cross-Origin-Opener-Policy: same-origin-allow-popups` ヘッダー送信を要求する一方、GitHub Pages はカスタム HTTP レスポンスヘッダーを設定できなかった。
- **対応**: `public/_headers` に `Cross-Origin-Opener-Policy: same-origin-allow-popups` を追加し、Cloudflare Pages（`https://mindmap-drive.pages.dev`）へ移行。`.github/workflows/deploy.yml` と `vite.config.ts` の `GITHUB_PAGES` base パス分岐を削除。詳細は `README.md`「デプロイ(Cloudflare Pages)」節を参照。

> このファイルはフェーズや主要変更が進むたびに更新すること。
