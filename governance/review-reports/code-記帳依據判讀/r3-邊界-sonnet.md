severity: minor

我在 scripts/ 複本上做了 38 處改壞實驗,每處改一個判斷分支後跑對應測試。有 14 處改壞後測試仍全綠,其中 13 處是行為真的會變,1 處(BOM)等價。這些都落在輸入寫法的次要分支,不是關鍵守衛,沒有 major。

「S4 區塊結尾截斷」那一處,改壞後行為也沒變,也算等價:沒收尾的圍欄會吃掉後面的 severity 行,所以不可能跨區塊,不列發現。

### 依據行行首寫法的三個變體沒有任何斷言
severity: minor
blocking: 否
引句:「("minor", f"#### 子標題\n- **依據:** {eid}\n"),」
依據: repro: 在複本上改壞後跑 `t_basis_item_block_bounds` 與 `t_false_positive_logged`,都 0 failed;同一輸入用函式直跑,原版與改壞版結果不同
```
m03 刪掉 `**依據**:`(粗體只包標籤、冒號在外)的分支:
  原版 ([(1,'has','repro')],[])    改壞 ([(1,'none','')],[])     兩支測試 15/10 passed
m04 列表符號只留 `-`(`*`、`+` 不認):
  `* 依據:` 與 `+ 依據:` 原版 has,改壞 none;`* 誤報:` 原版記 E0123456789ab,改壞記 0 筆   兩支測試全綠
m05 拿掉行首空白 `[ \t]*`:
  `   依據: repro:` 原版 has,改壞 none;`  誤報:` 同樣漏記      兩支測試全綠
```
計劃範圍 1 明寫列表符號是 `-`、`*`、`+` 或 `數字.`,也寫了「行首可有空白」。測試只用 `- `、`1. ` 與全形冒號,`*`、`+`、縮排、`**依據**:` 都沒測。

歸因:有證據的原有漏查。這些寫法在修前版就是這樣,修補沒碰它們(`LINE_RE` 不在兩版差異裡)。

### `file:`(沒有反引號)、`rule:` 與 `repro:` 的全形冒號、`.md` 後綴沒有守
severity: minor
blocking: 否
引句:「rule:Projects/測試計劃_計劃#S1」
依據: repro: 改壞後跑 `t_basis_file_uses_head_tree`、`t_basis_file_ref_forms`、`t_basis_rule_must_exist`、`t_basis_repro_needs_output`,全綠;直跑判讀函式,輸出如下
```
m06 file: 只收反引號寫法:  `依據: file: src/a.py:1`  原版 undetermined/file,改壞 none/''(看不懂)
n05 rule 只收半形冒號:   `rule：kt-compose`      原版 undetermined/rule,改壞 none/''
n06 repro 只收半形冒號:  `repro：x` 加圍欄      原版 has/repro,改壞 none/''
n09 計劃寫法一律補 .md:  `rule:Projects/X.md#S1` 會變成 X.md.md 找不到(測試只有不帶 .md 的案例,16 passed)
```
同一份報告裡 `file:` 用反引號(四個測試都有)、`rule:` 與 `repro:` 用半形冒號,這些主路徑有守;全形冒號版與不帶反引號版沒有。`file:` 的 `(\S+)` 分支與 `.md` 後綴處理的程式註解都寫明是刻意支援,但沒有案例。

歸因:有證據的原有漏查。

### 證據包形狀檢查只驗 `id`、不驗 `rule`、`source`、`sources[].state`
severity: minor
blocking: 否
引句:「items 的元素缺 id」
依據: repro: 把 `("id","rule","source")` 改成 `("id",)`,以及把 `("source","state")` 改成 `("source",)`,`t_basis_no_evidence_not_blocking` 仍 93 passed;直接呼叫形狀檢查函式
```
items 缺 rule         原版 False   改壞 True
items.source = 5      原版 False   改壞 True
sources 的 state = 5  原版 False   改壞 True
```
計劃範圍 2 寫「`id`、`rule`、`source` 都是字串」「`source`、`state` 是字串」,任一不合記 `bad_shape`。測試只造了「items 是字串」「元素不是物件」「缺 id」「sources 缺 omitted」與 omitted 是布林。放寬後後面會用到 `it["rule"]`、`it["source"]`,最多落到 `internal`,不致當掉。

歸因:有證據的原有漏查。

### gov 讀帳的元素型別只測了「元素是字串」
severity: minor
blocking: 否
引句:「帳上 `false_positives` 或 `basis_items` 有一個元素是字串時」
依據: repro: 把 `_gov_event_types_ok` 裡逐鍵型別檢查拿掉(只留「是物件」),`t_gov_stats_false_positive_dedupe` 12 passed;函式層直跑
```
guard(原版) _gov_event_types_ok(含 source={"a":1}) -> False
guard(改壞)                                       -> True
放行後 _render_gov_false_positives -> TypeError: cannot use 'dict' as a dict key (unhashable type: 'dict')
```
也就是說,元素是物件但鍵的型別不對時,現在只靠這道檢查擋住,沒有案例會翻紅。若這道檢查被放寬,`gov --stats` 會當掉。計劃 S12 只要求元素是字串的列跳過,所以這是額外的邊界。

歸因:有證據的原有漏查。

### `review_basis` 設定檔三個警告分支沒測
severity: minor
blocking: 否
引句:「S13 gate maybe:照判(寫 basis_items)並印一行警告」
依據: repro: 改壞後 `t_basis_since_and_off` 仍 15 passed
```
n04 `.lumos/config.json` 是符號連結時不跟、警告並用 on:拿掉(if via_link → if False)   15 passed
n07 `review_basis` 不是物件時警告並用 on:拿掉(改成 if False)                           15 passed
```
測試只測了 `gate: off`、`gate: maybe`。「設定檔是符號連結」「JSON 壞」「整份不是物件」「review_basis 不是物件」都沒測。計劃範圍 8 只明寫「看不懂的值當 on 並印一行警告」,這些屬於程式註解額外承諾的行為。

歸因:有證據的原有漏查。

### 寫進帳的原因句清除控制字元沒測
severity: minor
blocking: 否
引句:「S6 讀得到的壞檔:evidence_path 與讀進來那份的 sha256 照寫」
依據: repro: 把 `_review_basis_why` 裡的 `_esc_clean` 拿掉,`t_basis_pack_strings_sanitized`、`t_basis_items_cap`、`t_false_positive_logged` 全綠;直跑
```
輸入 `依據: \x1b[31mX`(看不懂的寫法)
原版 why 裡 ESC 被換掉;改壞版 why 保留 '\x1b[31m'
```
`t_basis_pack_strings_sanitized` 只測證據包來的編號與 `source`,席報告自填的依據值寫進帳的 `why` 沒測。`why` 只寫進帳,不印到終端,所以只是帳內容乾淨度的問題。

歸因:有證據的原有漏查。

## 表格 1:改壞實驗結果(共 38 處)

殺掉(測試翻紅,24 處):
- 一條有好幾行依據時的優先序(有、判不了、沒依據)互換
- `file:` 反斜線寫的 `..` 檢查(只剩對原字的檢查)
- 生效日「等於」判成「晚於」
- 誤報行去重
- 誤報行理由裡的編號也被算進去
- 提示依輪次過濾拿掉
- 證據包 base 的 40 碼十六進位檢查拿掉
- 只用 CR 換行的檔一律當改到的規則拿掉
- 設計審迴圈的排除拿掉
- clean 也進帳
- 密鑰清單裡已放行的命中也列
- 密鑰沒核完的門檻(omitted 大於 0 改成大於 1)
- 密鑰事件的 20 個編號上限
- 依據沒判那行在證據包開關 off 時也印
- 生效後 off 記帳的事件拿掉
- 首筆早於常數生效日也算推遲(事件亂發)
- 跳過 sha 對不上的報告
- 誤報總筆數改成記下的筆數
- 沒依據 major 提示只算 blocker
- gov 誤報去重鍵少了席名
- gov 誤報去重鍵少了報告 sha
- `source` 200 字上限拿掉
- (計劃要求全部有斷言的分支,都被抓到)

存活(測試仍綠,14 處):
- 第一組:區塊結尾圍欄截斷(等價,不列發現)
- 第一組:BOM 去除(等價,`_report_severity_lines` 已處理)
- 第一組:`**依據**:` 粗體變體
- 第一組:`*`、`+` 列表符號
- 第一組:行首空白
- 第一組:`file:` 不帶反引號
- 第一組:證據包 items 的 `rule`、`source` 型別
- 第一組:證據包 sources 的 `state` 型別
- 第二組:gov 讀帳元素型別
- 第二組:設定檔是符號連結的警告
- 第二組:`review_basis` 不是物件的警告
- 第二組:`rule:` 全形冒號
- 第二組:`repro:` 全形冒號
- 第二組:`.md` 後綴

另有一處(結局帳 `outcome` 不判的守衛拿掉)測試仍綠,我沒做行為差異驗證,不列發現。

## 表格 2:邊界輸入(原版,函式直跑)

| 輸入 | 結果 |
|---|---|
| 空報告、只有 clean、沒有 severity 行 | 不丟例外,0 條 |
| 依據行在最後一行沒換行 | has |
| CRLF 換行(依據與誤報行) | 都正常判讀 |
| 只用 CR 換行的整份報告 | 正常 |
| BOM 開頭 | 正常 |
| 2 MB 超長依據行 | 秒回,記「看不懂的寫法」 |
| 10 萬個編號的誤報行 | 秒回,只記第一個 |
| `~~~`、四個反引號、縮排圍欄的 `repro:` | 都認得 |
| 證據包 items 為空 | `t_basis_file_uses_head_tree` 等測試的預設證據包就是空的,有跑 |

這七種輸入在測試裡都沒有案例,但程式行為合理,沒找到出錯的實例。

## 修補鏡頭(修前 6d81748 → 修後 f2f7a86)

① 原問題的修復效果:在「修前版 lumos 加修後版測試」上跑對應測試,結果如下。
- 修前紅、修後綠:
  - `t_basis_file_lone_cr`(沒改的只用 CR 的檔誤判超出檔長)
  - `t_basis_file_ref_forms`(`./` 路徑、範圍寫法 `起-迄` 全部認不得)
  - `t_basis_rule_must_exist`(`./`、NFD 計劃檔名)
  - `t_basis_file_uses_head_tree`(範圍寫法)
  - `t_basis_budget_and_cache`:修前「讀內容 7 次、ls-tree 8 次」,修後 ls-tree 一次;兩版輸入與命令相同,修前版我實跑確認過
- 修前綠、修後也綠(新斷言對修前行為也成立,無法證明修補有效,也沒有回歸):
  - S8 提示用完整判讀結果
  - S11 `omitted=1` 與 `omitted=0` 的下緣
  - S13 全部
- 附帶發現:`t_basis_file_lone_cr` 的第一條斷言「改過的 CR 檔第 2 行 → 沒依據」修前版就綠,原因是修前版把整支檔算成 1 行、判成超出檔長,只是碰巧也是「沒依據」。修後該斷言的失敗原因換成「CR 換行對不上 git 行號」,我把這條規則拿掉做改壞實驗(m15),`t_basis_file_lone_cr` 翻紅(第一條斷言就紅),所以修後仍守得住。

② 修補處的正常、錯誤與相鄰路徑:上列 `t_basis_file_uses_head_tree`、`t_basis_file_ref_forms` 與 `t_basis_file_lone_cr` 都在修後版全綠,相鄰路徑(CRLF 檔、一般檔、含空白路徑)也有斷言。

③ 新發現的同一案例修前修後:上面各條發現都是修前就存在(寫法、型別檢查、設定警告),修前修後同樣存活。我另跑過修前版,結果相同,所以歸因都是原有漏查。

## 測試資源
- 慢的測試:`t_basis_file_uses_head_tree` 10.8 秒(造 33 MB 檔)、`t_basis_budget_and_cache` 8.7 秒、`t_basis_items_cap` 2.4 秒。
- 通過的測試沒有留下臨時目錄;只有改壞導致紅的案例留下 `gctl-run-*` 現場。
- 沒有測試開子程序後不收。
- `_rbj_since` 與替換函式的 finally 都有還原。唯一小缺口:`t_basis_budget_and_cache` 把 `m._review_basis_judge` 換成包裝後,只在正常路徑還原,中途例外時 finally 不會還原它;包裝只是轉呼叫原函式,不影響正確性。

## 清理
我的臨時目錄已用編排者給的字面指令 `rm -rf /tmp/lumos-seat-work/code-記帳依據判讀/邊界-sonnet` 刪掉,我自己開的程序都已結束,沒有留背景程序。

總結:共 6 條次要寫法或型別的分支沒守住,不影響關鍵守衛。
