#!/usr/bin/env python3
"""アイキャッチメーカーを開き、JSONの値を入力して、ツール自身の書き出し処理でJPGを保存する。

使い方:  python3 -I render.py input.json out.jpg

- 同じフォルダの eyecatch-maker.html を開く（描画のコードはHTMLのものをそのまま使う）。
- 書き出しは、HTMLの「保存」ボタンを押して得たファイルをそのまま out.jpg にする。
- 200KBを超えたら警告する（終了コードは変えない）。
- 環境変数 EYECATCH_OFFLINE=1 で、Google Fontsへの接続を止めた状態で書き出す（確認用）。
"""
import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
HTML = HERE / "eyecatch-maker.html"
LIMIT = 200 * 1024

# 日本語のキー名（引き継ぎ文の「アイキャッチ入力項目」）も受け付ける
ALIASES = {
    "ジャンル": "genre", "色": "pal", "ラベル": "label", "大見出し": "head",
    "割引・項目の行": "rows", "強調する数字": "num", "小見出し": "sub",
    "イラスト": "icons", "割引バッジ": "badge", "背景画像": "bg", "ロゴ画像": "logo",
    "サイト名": "site", "保存形式": "target",
}
GENRES = {"windows": "windows", "amazon": "amazon", "apple": "apple",
          "google": "google", "その他": "other", "other": "other"}
EMPTY = {"なし", "無し", "-", "ー"}
TEXT_FIELDS = ["label", "head", "rows", "num", "sub", "badge"]


def load_input(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    d = {}
    for k, v in raw.items():
        d[ALIASES.get(k, k)] = v
    for k in TEXT_FIELDS:
        v = d.get(k, "")
        if isinstance(v, list):
            v = "\n".join(str(x) for x in v)
        v = "" if v is None else str(v)
        d[k] = "" if v.strip() in EMPTY else v
    return d


def resolve_file(base, p):
    if not p:
        return None
    f = Path(p)
    if not f.is_absolute():
        f = Path(base) / f
    if not f.exists():
        sys.exit(f"ファイルが見つかりません: {f}")
    return str(f)


def font_missing(page):
    """M PLUS 1 / Noto Sans JP が使えない（代替フォントになる）かを調べる。"""
    return page.evaluate(
        """() => {
          const c = document.createElement('canvas').getContext('2d');
          const s = 'Mwi日本語アイキャッチ123';
          const w = (f) => { c.font = '900 72px ' + f; return c.measureText(s).width; };
          const miss = [];
          for (const name of ['M PLUS 1', 'Noto Sans JP']) {
            const a = w('"' + name + '", monospace'), b = w('monospace');
            const a2 = w('"' + name + '", serif'), b2 = w('serif');
            if (a === b && a2 === b2) miss.push(name);
          }
          return miss;
        }"""
    )


def main():
    if len(sys.argv) != 3:
        sys.exit("使い方: python3 -I render.py input.json out.jpg")
    in_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    if not HTML.exists():
        sys.exit(f"HTMLが見つかりません: {HTML}")
    d = load_input(in_path)
    base = in_path.resolve().parent

    genre = str(d.get("genre", "other")).strip()
    genre = GENRES.get(genre.lower(), GENRES.get(genre))
    if not genre:
        sys.exit("genre は windows / amazon / apple / google / other のどれかにしてください")

    offline = os.environ.get("EYECATCH_OFFLINE") == "1"

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1400, "height": 1000}, accept_downloads=True)
        page = ctx.new_page()

        # Google Fontsは、つながらない環境でも待たされないように短い時間で見切る
        def gfonts(route):
            if offline:
                return route.abort()
            try:
                route.fulfill(response=route.fetch(timeout=4000))
            except Exception:
                route.abort()

        page.route(re.compile(r"https://fonts\.(googleapis|gstatic)\.com/.*"), gfonts)
        page.goto(HTML.as_uri(), wait_until="domcontentloaded")
        page.wait_for_function("typeof render === 'function' && document.getElementById('cv')")

        # ジャンル
        page.click(f'#genres button[data-g="{genre}"]')

        # 色（値でも、表示名の先頭でも指定できる）
        pal = str(d.get("pal", "自動")).strip() or "自動"
        if pal in EMPTY:
            pal = "自動"
        page.evaluate(
            """(v) => {
              const s = document.getElementById('pal');
              const o = [...s.options].find(o => o.value === v || o.text.startsWith(v));
              if (!o) throw new Error('色が見つかりません: ' + v);
              s.value = o.value; s.dispatchEvent(new Event('change'));
            }""",
            pal,
        )

        # イラスト：未指定・「自動」なら自動のまま。リスト・「なし」なら手動で選ぶ
        icons = d.get("icons", "自動")
        if isinstance(icons, str):
            icons = [] if icons.strip() in EMPTY else (
                "auto" if icons.strip() in ("自動", "auto", "") else re.split(r"[、,，]\s*", icons.strip()))
        if icons != "auto" and genre != "amazon":
            page.evaluate(
                """(want) => {
                  const auto = document.getElementById('autoIcon');
                  if (auto.checked) auto.click();
                  const btns = [...document.querySelectorAll('#icons button')];
                  const find = (w) => btns.find(b => b.dataset.k === w || b.textContent.trim() === w);
                  const keys = want.map(w => { const b = find(w); if (!b) throw new Error('イラストが見つかりません: ' + w); return b.dataset.k; });
                  btns.filter(b => b.classList.contains('on') && !keys.includes(b.dataset.k)).forEach(b => b.click());
                  keys.forEach(k => { const b = btns.find(b => b.dataset.k === k); if (!b.classList.contains('on')) b.click(); });
                }""",
                icons,
            )

        # テキスト欄（指定がない項目は空欄にする。HTMLの初期値を残さない）
        # （割引バッジなどはジャンルによって非表示になるため、画面操作ではなく値を直接入れる）
        page.evaluate(
            """(a) => {
              const [texts, ribbon, site] = a;
              for (const [id, v] of Object.entries(texts)) {
                const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input'));
              }
              for (const [id, v] of [['ribbonOn', ribbon], ['site', site]]) {
                const e = document.getElementById(id); e.checked = v; e.dispatchEvent(new Event('input'));
              }
            }""",
            [{k: d[k] for k in TEXT_FIELDS}, bool(d.get("ribbon", False)), bool(d.get("site", True))],
        )
        if "overlay" in d:
            page.evaluate(
                "(v) => { const r = document.getElementById('ov'); r.value = v; r.dispatchEvent(new Event('input')); }",
                int(d["overlay"]),
            )
        target = str(d.get("target", "jpg")).lower()
        if target not in ("auto", "jpg", "png"):
            sys.exit("target は auto / jpg / png のどれかにしてください")
        page.select_option("#target", target)

        bg = resolve_file(base, d.get("bg"))
        if bg:
            page.set_input_files("#bgfile", bg)
            page.wait_for_function("bgImg !== null")
        logo = resolve_file(base, d.get("logo"))
        if logo:
            page.set_input_files("#logofile", logo)
            page.wait_for_function("logoImg !== null")

        # フォントの読み込みを待つ（HTML自身の ensureFonts と同じ指定）
        page.evaluate(
            """async () => {
              const ids = ['head', 'rows', 'sub', 'label', 'num', 'badge'];
              const t = '0123456789%OFF最大' + ids.map(i => document.getElementById(i).value).join('');
              try {
                await Promise.all([900, 700, 500].map(w => document.fonts.load(`${w} 40px "Noto Sans JP"`, t))
                  .concat([document.fonts.load('900 40px "M PLUS 1"', t)]));
              } catch (e) {}
              await document.fonts.ready;
            }"""
        )
        missing = font_missing(page)
        if missing:
            print("警告: 次のフォントが使えず、代替フォントで描画されます: " + "、".join(missing)
                  + "（READMEの「フォント」を参照）", file=sys.stderr)

        # 最後にもう一度描画し、書き出し（200KB以内の計算）が終わるのを待つ
        page.evaluate("render()")
        page.wait_for_function("document.getElementById('size').textContent !== '計算中…'")

        with page.expect_download() as info:
            page.click("#dl")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        info.value.save_as(str(out_path))
        browser.close()

    data = out_path.read_bytes()
    size = len(data)
    kind = "JPG" if data[:3] == b"\xff\xd8\xff" else "PNG" if data[:4] == b"\x89PNG" else "不明"
    print(f"{out_path}  {kind}  {size / 1024:.0f}KB")
    ext = out_path.suffix.lower()
    if (ext in (".jpg", ".jpeg") and kind != "JPG") or (ext == ".png" and kind != "PNG"):
        print(f"警告: 拡張子 {ext} と中身（{kind}）が合っていません", file=sys.stderr)
    if size > LIMIT:
        print(f"警告: {size / 1024:.0f}KB で、200KBを超えています", file=sys.stderr)


if __name__ == "__main__":
    main()
