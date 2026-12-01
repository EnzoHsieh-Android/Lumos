severity: major

邊界可執行席，條目代號 E。鎖檔 `…faec.json.warming` 不存在，沒有要處理的鎖。實驗都在複本 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/邊界-sonnet/` 做，已刪乾淨，沒有背景程序。

**E1**
severity: major
blocking: 是
file: `scripts/lumos:22984`（`_dispatch_seat_elems`）與 `scripts/lumos:23010`（`_roster_dispatch_entries`）

場景：派工單是扁平物件，而且沒有 `auditor`、也沒有 `seats` 陣列。典型是只寫 `{"base_commit","materials","seat"}` 的舊卷證。舊版把這種檔判為格式不對、跳過不算。新版走「其他物件整份算一席」，每個檔都變成一個沒名字的幽靈席，進 unknown 桶。`loop status --roster` 的實派席數被灌高，還印出誤導的「看不出 None 是哪一家」。

repo 現有 15 份這種派工單，分布在 code-carrier-quote-preflight、code-seat-input-validation、code-五批合主線後CI紅燈、code-test-quality-native-push。

重現：

```
python3.14 scripts/lumos loop status code-seat-input-validation --roster
```

- 舊版 `a6074273`：`r1: 實派 2 席(同門[codex] 2/外家 0/unknown 0)`，另有兩行「派工快照…跳過不算」。
- 新版 `d1c054db`：`r1: 實派 4 席(同門[codex] 2/外家 0/unknown 2)`，另有「看不出 None 是哪一家的審查員」。

在 `/tmp` 造 `{"round":"r1","note":"x"}`，呼叫 `_roster_dispatch_entries`，回傳 `([None, 'a-sonnet'], 1)`。這份是派工的附註檔，也被算成一席。

只影響觀測輸出，不影響 rc。但實派席數是錯的，幽靈席還可能蓋掉應派不足的對帳。計劃只說明了 `seats` 優先，沒說明這類沒有 `auditor` 的扁平檔。

引句:「+    if isinstance(obj, dict):」
引句:「+        return [obj], None」

建議讓 roster 端對「沒有 `auditor` 字串的扁平物件」維持跳過，或只讓 seat-check 走扁平。

**E2**
severity: minor
blocking: 否
file: `scripts/lumos:39840`（`_seat_check_materials`）

場景：material 路徑含 U+DC80 到 U+DCFF 的孤立代理字元，例如 JSON 裡寫 `"\udc80x"`。`os.fsencode` 靠 surrogateescape 放行，所以新加的「編得成檔案系統路徑」檢查擋不住。之後輸出 `unreported` 那行（`print` 與 `--json`）丟出 `UnicodeEncodeError`，rc 1 加 traceback，違反「輸入壞損 rc2 fail loud」。舊版有同樣的崩潰，但這次新驗證本來就是要擋這一類，卻有缺口。

重現：

```
printf '{"round":"r1","seats":[{"seat":"a","materials":["\\udc80x"]}]}' > d.json
lumos seat-check r1-a.md --dispatch d.json --seat a
```

結果是 `UnicodeEncodeError: 'utf-8' codec can't encode character '\udc80'`。

引句:「+            os.fsencode(mp)」

**E3**
severity: minor
blocking: 否
file: `scripts/lumos:55861`（`_tg_config_range_skip`）

場景：同一行 `@Config(` 之後出現別的 `minSdk =`，會被當成跳過候選。例如 `@Config(application = Foo::class) @Test fun d() { val minSdk = 3 …}`。這是計劃〈天花板〉第 3 點已承認的多報，我實測確認屬實。

跨多行寫的 `@Config(\n minSdk = 21,\n)` 不列，漏報，同樣是計劃已承認的上限。

引句:「+    return bool(m and _TG_CONFIG_RANGE_RE.search(line, m.end()))」

**查過、沒問題的項目**

- `seat-check`：
  - 空字串席名、全空白席名、重名席、`seats` 為 null、為物件、為字串都正確回 rc 2 或照規格處理。
  - 非 dict 元素、頂層陣列沒有 round、material 為字串或空字串元素，行為都符合規格。
  - 席名含代理字元或 ESC 時，錯誤訊息經 `_kill_esc` 消毒，不崩潰。
- `test-guard`、`choice-points`、`lint-waive`：
  - 空樹用大小寫、7 碼到 40 碼寫法都收得下。
  - 41 碼、6 碼、三個點、缺端、多個 `..`、終點是空樹，都 rc 2 且訊息正確。
  - `lint-waive --diff` 與非選擇點指紋併用，會被擋下。
- `_small_change_check` 與 `_sc_judge`：
  - 空樹全長、`A...B`、`A..`、單一版本、工作目錄終點都正確。
  - `vendored.json` 的各種壞法都不崩潰，一律當沒有原封不動的工具檔，照舊點名。這些壞法包括：列表、`null`、壞 JSON、`files` 值非字串、空檔、二進位。
  - 檔名含空白與中文時，原封不動的工具檔照樣被濾掉。
  - 只刪工具 hook、hook 改一個字、改名成自己的檔，都仍被點名或記入自己的檔。
- ⚠ 觀察，不報 finding：在同一個提交裡新增自訂 `scripts/hooks/pre-commit`，同時改寫 `vendored.json` 讓指紋對上，裁判檔就不點名（回 `[]`）。這等於偽造指紋，屬工具鏈威脅模型「不防 AI 刻意偽造」的範圍。

**固定席圖譜鏡頭：** 我沒有讀 `fx2-lens-r1.txt`，這一項我沒有判。

最嚴重 severity:major;blocking 共 1 條
