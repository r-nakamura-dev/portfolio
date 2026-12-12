# 在庫補充 API

在庫数が0の欠品の商品を把握でき、補充すると商品ごとの目標の数まで、在庫数が戻ります。

## できること

| メソッド | URL | 何をするか |
| :--- | :--- | :--- |
|GET|/inventory/products/|在庫の一覧|
|POST|/inventory/products/|新規商品の作成|
|GET|/inventory/products/out-of-stock/| 在庫数が0の欠品の商品の一覧|
|GET|/inventory/products/`<int:pk>`/|商品の詳細を個別に取得|
|PATCH|/inventory/products/`<int:pk>`/|商品の詳細を個別に更新|
|DELETE|/inventory/products/`<int:pk>`/|商品を個別に削除|
|POST|/inventory/restocks/|補充の作成|

## 決まりとその理由

|決まり | 理由 |
| :--- | :--- |
|決まりを破った値は 400、無い id は 404|HTTP の約束どおり|

### 商品の項目

| 項目 | 決まり | 理由 |
| :--- | :--- | :--- |
|name|空は不可|どの商品かわかるように|
|name|20文字まで|長すぎる名前の入力を止めるため|
|name|同名は不可|どの商品かわかるように|
|stock| 0以上 | 在庫数なのでマイナスにはならない |
|stock|target_stock を超えてよい|棚を数えた実際の数をそのまま入れるため|
|target_stock| 1以上 | 0 だと、補充しても在庫数が0のままで、欠品から戻らないため |

### API

| 決まり | 理由 |
| :--- | :--- |
|1件は id で指し、一覧と作成の返事に id を入れる|名前は変わるし、数字だけの名前とぶつかるため|
|欠品は数が0で、一覧は別の URL|条件が「数が0」の1つに決まっているため|
|更新は PATCH（送った項目だけ）|棚を数え直して数だけ直すとき、ほかの項目を送らずに済む|
|補充の記録がある商品は消せない（409）|CASCADE（商品と一緒に消す）だと、いつ何個補充したかの記録が消えるため|
|補充の数は送らず、「target_stock − 補充の前の数」で自動で入る|補充は「目標の数まで戻す」と決めたので、数は計算で決まる|
|数が target_stock 以上の商品は補充できない（400）|0個やマイナスの補充になるため|

## 表の設計

### 商品
| 列 | 型 | 意味 |
| :--- | :--- | :--- |
|id|BigAutoField|自動、判別の主キーとする|
|name|CharField|商品名|
|stock|IntegerField|現在の在庫数|
|target_stock|IntegerField|補充後の目標の数|
|created_at|DateTimeField|自動、データを追加した日時|
|updated_at|DateTimeField|自動、最後に更新した日時|

### 補充
| 列 | 型 | 意味 |
| :--- | :--- | :--- |
|id|BigAutoField|自動、判別の主キーとする|
|product|ForeignKey|どの商品の補充か|
|quantity|IntegerField|補充した数|
|created_at|DateTimeField|自動、補充を記録した日時|

## 使った技術

| カテゴリ | 技術・ツール | バージョン | 用途 |
| :--- | :--- | :---: | :--- |
| 言語 | Python | 3.13 | |
| フレームワーク | Django | 5.2 |モデル・URL・テスト|
| API | Django REST framework | 3.18 |一覧・作成・詳細・更新・削除の API（generic views）と、値の検査（serializer）|
| DB | SQLite | 3.50 |データの保存。Python に同梱されていて、Django の既定でもある|
| テスト | Django TestCase / DRF APITestCase | — |API とモデルのテスト|
| 開発環境 | Windows / venv / VS Code | — | |
| バージョン管理 | Git / GitHub | — |Issue・ブランチ・PR|

## 動かし方

Windows の PowerShell の手順
1. clone
```powershell
git clone https://github.com/r-nakamura-dev/portfolio.git
cd portfolio
```

2. venv を作って有効にする
```powershell
python -m venv venv
.\venv\Scripts\activate
```

3. requirements.txt から依存パッケージを入れる
```powershell
pip install -r requirements.txt
```

4. 環境変数を入れる
- PORTFOLIO_SECRET_KEY: 必須です。無いと settings を読み込めず、起動もテストもできません
```powershell
$env:PORTFOLIO_SECRET_KEY="<任意のランダムな文字列>"
```

- PORTFOLIO_DEBUG: ALLOWED_HOSTS が空なので、true にしないと runserver が止まります
```powershell
$env:PORTFOLIO_DEBUG="True"
```

5. DB を作る
```powershell
python manage.py migrate
```
6. runserver
```powershell
python manage.py runserver
```

7.  「できること」の1行目の URL を開く

> http://localhost:8000/inventory/products/


## テストの動かし方

### 前に済ませる手順

「動かし方」の1〜4を済ませてから、次の1行を打ちます

### 打つコマンド1行

```powershell
python manage.py test
```

### 通ったときの表示

```text
Found 42 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
..........................................
----------------------------------------------------------------------
Ran 42 tests in 0.076s

OK
Destroying test database for alias 'default'...
```
※実行時間は環境によって異なります

## 開発の進め方

Issue ごとに、次の順で進めています。

1. **Issue**: 作る機能ごとに Issue を立て、完了条件とタスクを書く
2. **ブランチ**: master からブランチを作る（`r-nakamura-dev/issue番号`）
3. **タスク**: Issue のタスクを1つずつ、次の順で進める
   1. **テスト**: テストを書き、適切なエラーで落ちるかを確認する
   2. **コード**: 書いたテストが通るようにする
   3. **確認**: 前に作った分も含めて、全部のテストが通るかを確認する
   4. **commit**: 本文の最後に `Refs #番号` をつけて commit する
   5. **壊して確かめる**: commit の後にコードを壊し、狙ったテストだけが落ちるかを確認して元に戻す
4. **PR と merge**: Issue のタスクが全部終わったら PR を出して merge し、次の Issue に進む
