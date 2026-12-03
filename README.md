# enjoypclife-tools

enjoypclife.net の記事づくりで使う小さなツール置き場です。

## eyecatch（アイキャッチメーカー）

| ファイル | 内容 |
| --- | --- |
| `eyecatch/eyecatch-maker.html` | アイキャッチメーカー本体（1ファイル。ブラウザで開いて使える） |
| `eyecatch/render.py` | HTMLを開き、JSONの値を入れて、ツール自身の書き出し処理でJPGを保存する |
| `eyecatch/sample-input.json` | 入力例（Windows） |
| `eyecatch/sample-amazon.json` | 入力例（Amazon。割引バッジ付き） |

`render.py` は描画のコードを持たず、HTMLの処理をそのまま使います。デザインを変えるときは、HTMLだけを直せば足ります。

### 準備（1回だけ）

```bash
pip install playwright
python3 -m playwright install chromium
```

### 使い方

```bash
cd eyecatch
python3 -I render.py sample-input.json out.jpg
```

- 出力は1200×630のJPG（保存形式を `auto` / `png` にしたときはその形式）。
- 200KBを超えたときは、警告を出します（ファイルは保存します）。
- フォントが使えず代替フォントになるときも、警告を出します。

### 入力JSON

| キー | 内容 | 省略したとき |
| --- | --- | --- |
| `genre` | `windows` / `amazon` / `apple` / `google` / `other`（`その他`も可） | 必須 |
| `pal` | 色。`自動` / `blue` / `navy` / `red` / `green` / `purple` / `teal` / `pink` / `orange`、または表示名の先頭（`青` など） | 自動 |
| `label` | 左上のラベル（日付など） | 空欄 |
| `head` | 大見出し。`{ }` で囲むと色付き。改行は `\n` | 空欄 |
| `rows` | 割引・項目の行。「札｜内容」を `\n` で区切る（文字列でも配列でも可） | 空欄 |
| `badge` | 割引バッジ（Amazonのみ。例：`最大43%OFF`） | なし |
| `ribbon` | `true` でバッジの下に商品名リボン（Amazonのみ） | `false` |
| `num` | 強調する数字 | 空欄 |
| `sub` | 小見出し | 空欄 |
| `icons` | `自動`、または名前の配列（例：`["スマホ", "ノートPC"]`）、`なし` | 自動 |
| `bg` | 背景画像のパス（JSONからの相対パスでよい） | なし |
| `logo` | ロゴ画像のパス | なし |
| `overlay` | 背景画像のときの「文字側の暗さ」（0〜100） | 72 |
| `site` | サイト名（enjoypclife.net）を入れるか | `true` |
| `target` | `jpg` / `png` / `auto` | `jpg` |

`なし` と書いた項目は、空欄として扱います。日本語のキー名（`ジャンル`、`色`、`ラベル`、`大見出し`、`割引・項目の行`、`強調する数字`、`小見出し`、`イラスト`）でも書けます。

### フォント（Google Fontsに接続できない環境）

HTMLは Google Fonts から `M PLUS 1`（見出し）と `Noto Sans JP`（本文）を読み込みます。接続できない環境では、次の手順で同じフォントをOSに入れます。

```bash
mkdir -p ~/.local/share/fonts
cd ~/.local/share/fonts
curl -fLo 'MPLUS1[wght].ttf'      'https://raw.githubusercontent.com/google/fonts/main/ofl/mplus1/MPLUS1%5Bwght%5D.ttf'
curl -fLo 'NotoSansJP[wght].ttf'  'https://raw.githubusercontent.com/google/fonts/main/ofl/notosansjp/NotoSansJP%5Bwght%5D.ttf'
fc-cache -f
fc-list | grep -E 'M PLUS 1|Noto Sans JP'   # 2つとも出れば成功
```

- `render.py` は、Google Fontsに4秒以内につながらなければ、あきらめてOSのフォントで描画します。
- OSのフォントが見つからないときは、「代替フォントで描画されます」という警告を出します。
- 確認用に、環境変数 `EYECATCH_OFFLINE=1` を付けると、Google Fontsへの接続を止めた状態で書き出せます。

```bash
EYECATCH_OFFLINE=1 python3 -I render.py sample-input.json out-offline.jpg
```

### ほかのツールから使う（curlで取得）

```bash
mkdir -p eyecatch && cd eyecatch
for f in eyecatch-maker.html render.py sample-input.json; do
  curl -fLO "https://raw.githubusercontent.com/<ユーザー名>/enjoypclife-tools/main/eyecatch/$f"
done
python3 -I render.py sample-input.json out.jpg
```

## 注意

- このリポジトリは公開です。アソシエイトID、APIキー、個人のパスなどは入れないでください。
- ロゴ画像は、各社のロゴ利用ルールに従って使ってください。
