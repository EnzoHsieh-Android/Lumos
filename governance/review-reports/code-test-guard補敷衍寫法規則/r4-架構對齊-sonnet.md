severity: clean

## 對照紀錄(不是發現)

**1. 剝註解保留字串的取法:同一支函式、同一種做法,沒有第二種。**
- 既有做法:`_tg_functions` 先算一次 `keep = _tg_strip(text, keep_strings=True)`,切成 `klines`,再用 `seg_k` 派生 `sig` 和 `isig` 兩個簽名欄位。`_tg_strip` 本身就是 `_strip_c_comments(..., blank_strings=not keep_strings, keep_length=True)` 的薄包裝,位置與原文一一對應。
  - file: `scripts/lumos:56072`(`keep = _tg_strip(text, keep_strings=True)`)
  - file: `scripts/lumos:56091`(`seg_k = "\n".join(klines[decl:e])`)
  - file: `scripts/lumos:55922`(`_tg_strip` 定義)
  - 同一支檔裡 `_tg_strip(text, keep_strings=True)` 另有 `scripts/lumos:56475` 與 `scripts/lumos:56558` 兩處呼叫。
- 這輪的寫法:
  引句:「kf = dict(f, raw=_tg_strip(f["raw"], keep_strings=True))」
  這呼叫的是同一支 `_tg_strip`、同一個旗標,沒有另寫掃描,也沒有跨層直呼。
- `dict(f, 欄位=…)` 這種複製並換欄位的寫法,專案裡本來就有。
  - file: `scripts/lumos:63250`(`dict(f, prev_ack=pa)`)
  - file: `scripts/lumos:65633`(`dict(f, path=…, text=…, why=…)`)
  - 所以不算新慣用法。
- 下游讀 `f["raw"]` 的函式(`scripts/lumos:56948`、`scripts/lumos:57056` 的 `sb, rb = f["mbody"], f["raw"]`)不用改,位置也能對上。
  引句:「spans = [(_tg_ws_keep_strings(kf["raw"][a:b]), a, b) for _t, a, b in spans]」
  這裡沿用既有的 `_tg_ws_keep_strings` 正規化空白,與 `scripts/lumos:56151`、`scripts/lumos:56164` 的 `(正規化文字, 起, 迄)` 三元組同形。

**2. 小註記,不列發現(只是取捨,不是第二種做法)。**
- `_tg_functions` 已經算過 `seg_k`(同一段函式本體剝註解、保留字串),但只拿去派生簽名,沒有放進回傳的 dict。
- 這輪在 `_tg_fn_findings` 對每支函式再剝一次,重複算了一份同樣的文字。
- 這兩份文字是同一種東西,取得方式兩條路,但都走 `_tg_strip(keep_strings=True)`。
- 我沒做實測,不確定重剝在大檔上的成本。
- 另外,`kf["raw"]` 在這個區域複本裡的意思,從「原文」變成「剝過註解的原文」。複本只活在這支函式內,沒有往外傳,所以不列。

**3. PITFALL 行的寫法與既有段落一致。**
- 既有的 PITFALL 行(file: `docs/lumos-toolchain-knowledge/Systems/test-guard.md:17`、`:32`)格式是 `PITFALL:症狀 [出處:] [根因:] [修法:] [test:]`。
- 新增的那行一樣:
  引句:「PITFALL:斷言與鏈之間夾註解(assertThat(r) // 註 換行 .isEqualTo(1))被誤報成斷言沒接判斷」
  必有鍵(出處、根因)和三選一的 `[test:]` 都齊。它放在 `summary: |-` 區塊尾端,縮排與前面的 WHY、PITFALL 行相同。

**4. SKILL.md 補的那句跟所在段落的做法一致。**
- 位置:「補防護工具先找既有」那一條之後接的新句子。
  引句:「修補裡新增的掃描或判斷(例如判最外層運算子、取值終點),同一輪就補一個大輸入案例」
- 句型與同條前面的句子一致:先講規則,再括號附代碼審輪次與 `cap-retro.json` 的卷證出處。例如同條的「(實驗回饋小修第二批代碼審三輪各從一個新欄位或新路徑被打穿,跑滿回顧在卷證 …)」。
- 這句講的是修補後要補大輸入案例,主題跟「先找既有函式重用」略有偏離,但屬於內容歸屬,不算寫法慣例不一致,所以只記在這裡。

最嚴重 severity:clean;blocking 共 0 條
