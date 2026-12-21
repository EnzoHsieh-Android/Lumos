severity: minor

**審查範圍**:只讀 `r2-snapshot.patch` 裡 `scripts/lumos` 的部分,對照既有鄰居。`test_lumos.py` 只用 grep 看了測試名稱,沒逐段比對測試夾具的用法。修補差異 `r2-repair.patch` 沒有另外讀。

**1. 分層與依賴方向:對齊**
- 新碼的位置和鄰居一樣:`_render_gov_ai_decisions` 放在選擇點段旁(`scripts/lumos:22656` 的 `_render_gov_choice` 之後)。
- 呼叫端是 `cmd_gov`(`scripts/lumos:23251` 附近),和 `_render_gov_seat_tokens`(`scripts/lumos:23096`)同層。
- 往下依賴的都是既有函式:`_gov_choice_counts`、`_sd_load`、`_sd_by_item`、`_sd_answers`、`_so_quotes`、`_repo_path_unsafe`、`_vault_repo_root`。
- 沒有新的跨層直呼。
- 讀回答用 `_sd_answers(_so_quotes(text)[1])`,同樣的寫法已有先例(`scripts/lumos:21744`)。
- 讀清單直接用 `_sd_load` 也有先例(`scripts/lumos:21526`、`21735`、`21744`)。
- `_gov_choice_counts` 新增的三個欄位 `waive_origin`、`ruled_keys`、`other_killed_keys`,是在既有的 `_gov_choice_count_killed` 和 waive 迴圈裡就地累加,沒有另開一套計數。

**2. 命名與錯誤處理:大致對齊,有兩處小差異**
- 函式命名 `_gov_ai_*`、`_render_gov_ai_*` 與 `_render_gov_choice_*` 一致。
- 帶節點縮限時只印一行,和 `_render_gov_seat_tokens` 一致。
- 整段防護用 `except Exception` 加「算不出來」,和 `_sd_points` 的附帶資訊段一致。
- 讀不到、讀不懂時的處理方式:
  - 清單讀不懂:`_sd_load` 回 `(None, 原因)`,這裡只計入份數。
  - 資料夾路徑不安全:這裡回 `{"unsafe": True}`(見 finding 1)。
- 舊帳沒有 `origin` 時讀成 `human`,和 `sit_waive`(`scripts/lumos:23644`)一致。
- 兩處差異列在下面 finding 1、2。

**3. 第二種做法:沒有 major 級的**
- 讀清單、讀回答、處理不安全路徑都重用既有函式,沒有自創同功能的工具。
- 例外防護沿用既有寫法,沒有新的一套。
- 唯一新的結構是「掃描清單資料夾、不從計劃出發」,見 finding 2。這是因為統計要的是「曾經收過清單的全部計劃」,既有的做法只有從進行中計劃出發,所以沒有可借用的現成函式。我判成 minor。

不對齊共 2 條,其中 major 0 條。

**Finding 1:回傳形狀和鄰居慣例不同**

`_gov_ai_lists` 回傳 `{"unsafe": True}` 這種哨兵字典,混在正常的統計字典裡,呼叫端要用 `lists.get("unsafe")` 先判斷。鄰居的做法是:
- `_sd_load`、`_sd_docs` 回 `(值, 原因)` 的二元組。
- `_sd_points` 回 `(out, notes)`。

這是不同的回傳慣例,但結構本身沒問題。

severity: minor
blocking: no
file: `scripts/lumos:22713`
引句:「        return {"unsafe": True}」
依據: file: `scripts/lumos:21550`(`_sd_load` 回 `(None, 原因)`)

**Finding 2:自己掃資料夾、檔名樣式寫死,沒用 `_SD_KIND_ZH`**

`_gov_ai_lists` 用 `re.fullmatch(r"(.+)\.(before|after)\.json", p.name)` 自己解析清單檔名。檔名格式 `<stem>.<kind>.json` 在 `_sd_load` 裡由 `_SD_KIND_ZH` 和 `name = f"{Path(rel).stem}.{kind}.json"` 定義(`scripts/lumos:21551`)。這裡把兩個 kind 寫死,等於在另一處複製了同一個格式。如果之後新增 kind,這一處不會跟著改。

另外,計劃路徑用 `f"{st}.md"` 重組,而不是從清單裡的 `plan` 欄位取。這是為了給 `_sd_load` 一個可以取 stem 的值,結構上可行。

severity: minor
blocking: no
file: `scripts/lumos:22720`
引句:「        m = re.fullmatch(r"(.+)\.(before|after)\.json", p.name)」
依據: file: `scripts/lumos:21568`(`_sd_docs` 用 `_SD_KIND_ZH` 列舉 kind)
