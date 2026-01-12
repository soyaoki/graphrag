# GraphRAG Application (FastAPI + htmx + Neo4j + Gemini)

Neo4j（グラフデータベース）とGoogle Gemini（LLM）を組み合わせた、モダンで高機能なGraphRAGアプリケーションです。
FastAPIとhtmxを使用したレスポンシブなUI、`uv`を中心とした高速な開発環境を提供します。

## 主な機能

- **データ登録 (Ingest)**: テキストを入力すると、Geminiがエンティティを抽出しナレッジグラフを構築します。同時にベクトル埋め込み（Embeddings）も生成・保存します。
- **ハイブリッド検索 (Hybrid Search)**: グラフ構造（エンティティ）とベクトル検索（意味的類似度）を組み合わせ、網羅的かつ高精度な情報検索を行います。
- **チャット (Chat)**: ハイブリッド検索の結果をコンテキストとして、Geminiが質問に回答します (GraphRAG + VectorRAG)。
- **グラフ可視化 (Graph)**: `vis.js` を使用して、構築されたナレッジグラフをインタラクティブに可視化します。
- **精度評価 (Eval)**: 定義した質問セットに対して一括でRAGを実行し、回答品質を評価できます。

## 技術スタック

- **Backend**: Python 3.13, FastAPI, Uvicorn
- **Database**: Neo4j (Docker)
- **Frontend**: Jinja2 Templates, htmx, TailwindCSS, vis.js
- **LLM**: Google Gemini (via `google-genai`)
- **Dev Tools**:
    - **uv**: パッケージ管理・プロジェクト管理
    - **Ruff**: 高速リンター・フォーマッター
    - **ty**: 静的型チェック
    - **marimo**: 次世代Pythonノートブック

## 前提条件

- [uv](https://github.com/astral-sh/uv) (推奨) または pip
- Docker および Docker Compose
- Google Cloud Gemini API Key

## セットアップ手順

### 1. リポジトリの準備
```bash
git clone <repository_url>
cd graphrag
```

### 2. 環境変数の設定
`.env.sample` をコピーして `.env` を作成し、Gemini APIキーを設定してください。
```bash
cp .env.sample .env
# .env を編集して GEMINI_API_KEY を入力
```
※ `GEMINI_MODEL` で使用するモデルを変更可能です（デフォルト: `gemini-3-flash-preview`）。

### 3. Neo4jの起動
```bash
make up
```
これけでDockerコンテナが起動し、Neo4jが利用可能になります。

### 4. 依存関係のインストール
`uv` を使用して高速にインストールします。
```bash
make install
```

### 5. アプリケーションの起動
```bash
make run
```
ブラウザで [http://localhost:8000](http://localhost:8000) にアクセスしてください。

## 使い方

画面上部のメニューから機能を選択できます。

1. **データ登録**: 任意のテキストを入力してナレッジグラフを構築します。
2. **検索**: キーワードでグラフ内の情報を検索します。ハルシネーションなしで事実確認をしたい場合に便利です。
3. **チャット**: 自然言語で質問します。グラフの情報を元にAIが回答します。
4. **グラフ**: 現在のデータ構造を視覚化します。ノードをドラッグして動かすことができます。
5. **評価**: 質問リストを作成し、まとめて回答を生成させて精度を確認できます。

## 開発・メンテナンス

効率的な開発のために以下のコマンドを用意しています。

| コマンド | 説明 |
| --- | --- |
| `make up` | Neo4jコンテナを起動 |
| `make down` | Neo4jコンテナを停止 |
| `make clean` | **注意**: Neo4jのデータを完全に削除してリセットします |
| `make lint` | `ruff` によるコードチェック |
| `make format` | `ruff` によるコードフォーマット |
| `make type-check` | `ty` による静的型チェック |
| `make notebook` | `marimo` ノートブックエディタを起動 |
| `make run` | 開発サーバーを起動 (ホットリロード有効) |

## ディレクトリ構成

- `app/`
    - `main.py`: エントリーポイント、ルーティング
    - `rag.py`: RAGロジック（エンティティ抽出、検索、生成）
    - `db.py`: Neo4j接続周り
    - `eval_logic.py`: 評価機能ロジック
    - `templates/`: HTMLテンプレート (Jinja2)
- `data/`: 評価データセットの保存先
- `neo4j/`: データベースの永続化データ (Dockerボリューム)
