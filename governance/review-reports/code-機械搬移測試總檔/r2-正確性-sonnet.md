severity: minor

## F1 事故的路徑觸發條件沒有跟著認分檔
severity: minor
blocking: 否
依據: repro: `python3.14 -I -`,在 repo 根載入 `scripts/lumos`。記憶體圖譜放一篇 `pitfall_when: glob:scripts/test_lumos.py` 的事故筆記,對入口和分檔各呼叫 `_match_incident_triggers(f, "", env)`
```
scripts/test_lumos.py [{'node': 'Issues/X.md', 'matched_by': 'glob:scripts/test_lumos.py'}]
scripts/lumos_tests/test_001_about_code.py []
```
引句:「筆記的 about_code 與正文只寫入口,分檔是從它拆出去的,」

`_match_incident_triggers`(`scripts/lumos:93163`)仍只拿 `file_rel` 比 glob,沒有走 `_suite_home_keys`。寫了 `glob:scripts/test_lumos.py` 的事故,改分檔時不會被推出來,也不會占固定席。

目前圖譜裡沒有任何筆記用這種 glob,只有 `glob:scripts/hooks/pre-push`,所以現在沒有實際漏掉的事故。`content:` 觸發看內容,不受影響。

歸因:有證據的原有漏查。修前 939efa148 與修後 e16a76a67 跑同一段,分檔都是不命中。

## F2 舊制 about 加分那一處沒有測試守著
severity: minor
blocking: 否
依據: repro: 在 `git clone --shared` 的副本(e16a76a67)把 `_impact_mark_about` 的 `targets` 改回只用分檔自己,再跑 `python3.14 scripts/test_lumos.py -k t_suite_part_homes_follow_entry`
```
reverse rc 1 ['6 passed, 1 failed']
pool rc 1 ['6 passed, 1 failed']
confirmed rc 1 ['6 passed, 1 failed']
mark_about rc 0 ['7 passed, 0 failed']
reread_scan rc 1 ['6 passed, 1 failed']
reread_about rc 1 ['6 passed, 1 failed']
```
引句:「targets = set(_suite_home_keys(rel_file))」

六處逐一改壞,只有這一處測試照綠。它只在 `LUMOS_IMPACT_HOME=0` 時走得到。

修補本身有效:用磁碟圖譜、有效的 `about_code_stamp` 直接呼叫,分檔的 `about_hit` 修前是 False,修後是 True,入口兩版都是 True。

歸因:未判定。這是修補新增行的覆蓋缺口,不是行為回歸。

## 三問回答

**① 原問題的修復有沒有行為證據**
- 修後 `t_suite_part_homes_follow_entry` 7 過 0 敗。上面的改壞實驗顯示,反向查詢、家的彙整、確認過的家、回頭重讀的掃描與 about 各自拿掉都會紅。
- 實際圖譜上,入口與 `test_011_risk_paths.py` 反向查詢都是 138 篇,確認過的家都是 5 篇。
- 兩者的 `impact --file --ranked` 多出一篇事故固定席,來自分檔內容命中 `content:` 觸發。
- 修前沒有跑那支新測試(修前沒有它),所以「修前紅」只有 about 加分那一處有直接對照。
- 規格閘、合約節點、舊句檢查這三處只靠修後測試通過,我沒有逐一改壞。

**② 正常、錯誤與相鄰路徑**
- **非分檔的反向查詢:** 修前修後比了 8 支檔,結果全同。樣本很小。
- **記住掃描結果後讀到舊答案:** `_impact_reverse_lookup` 只有兩個呼叫端(`lumos:49730` 與 `lumos:93318`),兩邊都唯讀,中間不改筆記。沒找到讀舊答案的路。
- **別的檔被誤當分檔:** 只認 `scripts/lumos_tests/` 前綴。名字相近的 `lumos_tests_old/` 由測試擋住。
- **其他拿改到的檔查筆記的地方:**
  - 小改動落點檢查 `_sc_diffusion` 先用 `_is_code_file` 濾掉測試檔,入口與分檔一樣不算。
  - 選擇點與條款那幾支只服務 C#、Kotlin,分檔是 Python,走不到。
  - 圖譜裡沒有任何 `when-*` 回頭條件綁在測試總檔上。
  - repo 裡沒有 `governance/residual-index.json`。
- **速度:** 搬移提交那段範圍(143 檔)的 `impact --diff` 我量到 5 分 38 秒,約每檔 2.2 秒。修前沒有量,剩下的時間花在哪裡沒有剖析。修補範圍那段是 16 秒。

**③ 新發現在修前、修後的結果**
見 F1、F2 各自的歸因。

## 搬移比對(自寫比對器,沒讀 suite_split.py)
比的是 e16a76a67 的 `scripts/test_lumos.py`,對 67e00320c 的入口加 142 個分檔(分檔檔頭到分隔線為止剝掉,142 份檔頭除檔名外一致)。

| 項目 | 結果 |
|---|---|
| 頂層單位(舊 / 入口 / 分檔) | 10502 / 158 / 10344;只在舊版 0、只在新版 0 |
| 非空白行的多重集合 | 兩邊差 0 |
| 順序 | 入口、分檔各自都是舊檔的子序列 |
| 分檔單位在舊檔裡依序逐字找到 | 失敗 0 |
| 行首 `def t_` | 舊 5269,分檔合計 5269,入口 0 |

單位之間的空行數沒有比。

## 未驗範圍
- 沒跑整套測試,也沒跑分檔的載入與執行。
- 派工詞提到的作者表態沒有附在我收到的內容裡,所以沒有逐條核對。就修補本身看,沒有新增外部呼叫;`code_refs` 只在單一 `Env` 生命期內存每篇筆記的兩個集合。
- 不能據此保證沒有其他回歸。

## 角色鏡頭
- **be-api-compat:** `impact` 的輸出欄位沒有改。`_impact_reverse_lookup` 現在也會比正規化後的路徑,所以 `./scripts/…` 這種寫法比以前多命中,只增不減。
- **be-authz:** 這次沒有端點。

## 固定席
- **測試分檔工具、bound-tests-gate:** 不破壞。修補讓改分檔時查得回入口的合約筆記;我沒有實跑合約測試閘本身。
- **lumos-cli-read(search 預設濾 superseded)、guard-kill(回傳碼優先序與 `--json` 單行)、lumos-cli-lifecycle(re-inject 保留標記外內容):** 不影響,修補沒有碰這三段程式。
- **測試假綠形態(翻紅釘要有現場成立的前置斷言):** 新測試同時斷言入口那側查得到非空結果,現場成立。F2 那一處沒有對應案例。
- **pitfalls-code-loop、loop-convergence-recording:** 不影響,分級與記帳邏輯沒有改。
- **超出上限只列名的那批:** 只確認修補沒有改它們牽涉的判定邏輯,沒有逐篇打開讀。其中回頭重讀指紋那篇:列了入口的筆記,v1 指紋現在會併入全部分檔,所以升級前記的 v1 紀錄會失效一次;v2 只看改過的檔。
- **殘留:** 派工內容沒有附「這次新增的殘留」段,repo 也沒有殘留索引。

臨時目錄已刪。原 repo 我沒有改動。
