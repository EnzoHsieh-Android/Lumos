severity: major

## F1 「代碼審判定」的單次略過寫「可」,但那個開關只跳過「要有審查留痕」這一步
severity: major
blocking: yes
依據: file: `scripts/lumos:119112`
引句:「"LUMOS_SKIP_REREAD_CHECK": ("回頭重讀",), "LUMOS_SKIP_CODE_LOOP": ("代碼審判定",),」
歸因:有證據的修復回歸。「單次略過」欄是這次修補新增的;`git show 766ab4775:<原則篇>` 的同一列只寫「AI 可附理由決定不審…」。
- 原則篇第 50 行定義「可」是有開關能在這一次推送關掉整道,第 89 行「代碼審判定」填「可」。
- 實際上 `_codeloop_marker_skipped` 的說明寫明「只跳『代碼審留痕要求』這一步」,唯一呼叫端是 `_codeloop_review_block`。新增告警(118615)、合約測試(118795、118818)、題目表態(118852)、端到端驗收(118943)、資安護欄(118972)照樣擋。
- `_GP_SKIPS` 把錯的對應寫死了,誠實改成「不可」反而會紅,訊息是「該寫可」。建議該格改成「不可」(另註明只能單獨跳過留痕要求),登記表把這個變數改成不關掉整道,或讓欄位支援「部分」。

## F2 「工具檔完整」列成一道關卡,實際沒有任何一步會因它擋下
severity: major
blocking: yes
依據: file: `scripts/lumos:48495`
引句:「| 工具檔完整 | 工具檔跟安裝紀錄比 | 不可 | 沒有,重新更新工具 | 不會 |」
歸因:有證據的原有漏查,與這次修補無關(766ab4775 的表已寫「沒有單次放行;重新更新工具」)。
- 在 `scripts/lumos`、兩支掛鉤與 `scripts/new_project.py` 裡 grep `_toolkit_problems`,只有定義(48495)、傳給新專案總表(48551)和 `new_project.py:526` 的 `_toolkit_state`。這支只回報總表狀態 `degraded`,推送前、提交前、雲端都不呼叫它。
- 照表讀的人會以為工具檔被改過就推不出去。它和同表的「敏感路徑」不一樣,沒有寫「它本身不擋」。
- 建議改成「不適用 | 它本身不擋,只在專案檢查總表點名 | 不適用」。

## F3 找抄本掃不到 `.claude/` 底下掛鉤以外的文字檔
severity: minor
blocking: no
依據: repro: 在複本的 `.claude/output-styles/colleague-plain.md` 末尾加一行原話,跑 `python3.14 scripts/test_lumos.py -k guiding_principle`
```
77 passed, 0 failed
```
引句:「for base in ("docs", "skills", "scripts", "slim", "mods", "configs", ".github", ".claude/hooks", ".claude-plugin", "."):」
歸因:未判定。沒有拿修前的掃描函式跑同一輸入。
- 這支檔是進版控、AI 每次會讀到的指示檔;`.lumos/` 也不在清單。
- 這違反 S1「別處的文字檔再抄一份都要紅」。建議改用 `git ls-files` 列檔再排除紀錄類。

## F4 守則整段包進 `~~~` 圍欄或縮排圍欄,測試照綠
severity: minor
blocking: no
依據: repro: 載入兩版 `_gp_block_problems` 餵同一批字串
```
~~~                old: []  new: []
indented fence     old: []  new: []
unclosed comment   old: []  new: []
html comment       old: []  new: ['整段原文有 0 份,要恰好一份']
``` fence          old: []  new: ['整段原文有 0 份,要恰好一份']
```
引句:「return re.sub(r"(?s)<!--.*?-->|^```.*?^```", "", text, flags=re.M)」
歸因:有證據的原有漏查。修前修後都是 `[]`,這次只修好了一部分。
- 案例寫「整段包進註解或圍欄要紅」,目前只認反引號頂格圍欄和有收尾的註解。
- 建議圍欄樣式加上 `~~~` 與最多三格縮排,沒收尾的 `<!--` 直接吃到檔尾。

## F5 格子加粗就被判錯,訊息還叫人寫它已經寫的字
severity: minor
blocking: no
依據: repro: 把「秘密掃描」的 `可` 改成 `**可**` 後跑 `_gp_wrong_cells`
```
['秘密掃描:單次略過 該寫可']
['秘密掃描:雲端再查 該寫會']   (把「會」改成 **會** 時)
```
引句:「if row["單次略過"].startswith("可") != (g in can):」
歸因:有證據的修復回歸(修前沒有這個函式)。
- 正確內容只換了排版就紅。反過來 `**不可**` 會因為不是「可」開頭而剛好通過。
- 建議比對前去掉 `*`、反引號。

## F6 雲端那欄的比對漏掉兩種合理改壞
severity: minor
blocking: no
依據: repro: 在複本 `ci.yml` 的秘密掃描步驟前面加 `LUMOS_SKIP_SECRET_SCAN=1 `,另加一步 `run: python3 scripts/lumos home check`,再跑同一組測試
```
77 passed, 0 failed
```
引句:「ran = set(re.findall(r"python scripts/lumos ([a-z][a-z-]*)", ci))」
歸因:有證據的修復回歸(新增的比對本身有洞;修前沒有任何比對)。
- 表仍寫「秘密掃描 雲端 會」「每支檔有家 不會」,兩格都錯而測試綠。
- 建議樣式收 `python[\d.]*`;`ci.yml` 出現 `LUMOS_SKIP_` 時,只准登記過理由的那一個(`BOUND_TESTS`)。

## F7 「改到的判斷有沒有測試守」只寫在規格閘擋,漏了代碼審通過前那次
severity: minor
blocking: no
依據: file: `scripts/lumos:103144`
引句:「| 改到的判斷有沒有測試守 | 把程式改壞再跑測試 | 不適用 |」
歸因:有證據的原有漏查,與這次修補無關。
- `code-loop pass` 會用 `_choice_push_round(..., site="pass")` 預判,擋下會記 `pass_blocked`。
- 表上寫「在規格閘裡擋」不完整,建議補「代碼審記通過前也會先擋」。

## 三問

**repair 案例(修前 766ab4775 → 修後 9eee1d6fc)**

| 組 | 結果 | 行為證據 |
|---|---|---|
| 對照表 | 部分修好 | 把「修完審查發現」改成「不可」,修後紅並講「該寫可」;修前沒有這個比對。F1、F5、F6 是殘留。沒跑「多一個略過變數沒登記」的改壞。 |
| 找抄本 | 列出的三類修好 | 修後的掃描測試綠,涵蓋外掛程式檔、設定檔、無副檔名檔。修前版本沒跑對照。F3 是殘留。 |
| 略過條件 | 修好 | 刪掉原則篇:`45 passed, 2 failed`(S1 紅、S2 例外)。修前沒跑。 |
| 守則 | 部分修好 | HTML 註解與反引號圍欄:修前 `[]`,修後紅。見 F4。 |

**preserve 案例**

| 組 | 結果 |
|---|---|
| 對照表 | 每道關卡仍有一列,`_gp_wrong_cells` 對現表回 `[]`。加粗會誤報(F5)。 |
| 找抄本 | 帳本、`.jsonl`、二進位、連結、只寫指路都不誤報,測試綠。 |
| 略過條件 | 移走 `skills/`:4 支記成略過,掃描測試照過。 |
| 守則 | 現有三份檔綠(`77 passed`)。 |

**新發現同一案例的修前修後**:F1 是修前沒有此欄、修後寫錯;F2 修前修後都錯;F4 兩版都是 `[]`;F5、F6 修前沒有對應比對;F3 修前未跑;F7 修前修後未跑對照,只核了現行程式。

## 對照表逐列核對

「對」指依程式或掛鉤、雲端設定核過。「證據」欄多數是概述,我只抓明顯矛盾。

| 列 | 結果與位置 |
|---|---|
| 秘密掃描 | 對:pre-push 939–953、ci.yml secret scan 步 |
| 介面契約差異/比對 | 對:pre-push 961–976,ci.yml 沒有 |
| C# 與 Kotlin 規則包 | 對:`LUMOS_SKIP_LINT_NEW`(lumos 55409、60979);本倉庫雲端沒裝這些工具 |
| 新增告警 | 對:ci.yml code-loop 步 |
| 單一測試怎麼跑 | 對:`new_project.py` ITEMS 第一列,本身不擋 |
| 改到的合約所綁的測試 | 對:lumos 104725、pre-push 777–779、ci.yml shards |
| 規格閘 | 對:無略過變數,ci.yml 沒有 spec-gate |
| 雲端檢查 | 倉庫內的 all-green 對;主線保護是 GitHub 設定,未查 |
| 圖譜健檢 | 對:pre-push 578–600、ci.yml doctor |
| 筆記形狀 | 對:lumos 80164、ci.yml;沒找到逐條放行指令 |
| 每支檔有家 | 對:pre-push 661–677、pre-commit Gate H,ci.yml 沒有 |
| 提交前檢查 | 對:pre-commit Gate 2/3;「跳過會記一筆」只核到掛鉤註解,未追 post-commit |
| 存量漂移 | 對:lumos 87826、ci.yml drift |
| Room 兩道 | 對:lumos 72156、pre-push 915,ci.yml 沒有 |
| 裁判檔/簽名 | 對:pre-push 490、ci.yml anchor verify |
| 簽名檔沒提交 | 對:pre-push 523–551(只在本機比「沒提交」) |
| 工具檔完整 | **不對**:F2 |
| 證據大小 | 對:pre-push 981、ci.yml evidence check |
| 敏感路徑 | 對:只升審查等級 |
| 風險高低/審查等級 | 對:`plan_risk` 只能往嚴標(lumos 14891、16694);未窮舉所有降級路徑 |
| 改到的判斷有沒有測試守 | 語言 Kotlin、C#、Swift 對(`_CHOICE_LANGS`);擋的位置不完整:F7 |
| 目標架構 | 對:只找到宣告、審查段與產生器,沒找到推送閘 |
| 部署後驗收 | 對:`cmd_deploy_waive`(lumos 56775);「正式環境要先問人」只是印出的要求,指名 `--pending` 時程式不驗有沒有問 |
| 手機端到端驗收 | 對:lumos 66128–66132,CI 裡不判 |
| 資安護欄 | 雲端會查、不受 `SKIP_CODE_LOOP` 影響,對;「只有人能用金鑰簽例外」的簽章驗證未查 |
| 代碼審判定 | **單次略過不對**:F1;雲端「會」對 |
| 設計審的處置閘 | 對:無略過變數,ci.yml 沒有;「工具核對每條處置」未逐碼查 |
| 回頭重讀 | 對:lumos 83157、ci.yml 只提醒那步 |
| 修完審查發現 | 對:只提醒不擋(lumos 121562),`LUMOS_SKIP_FIX_CHECK` 31084 |
| 改壞後沒被抓到的處置 | 無略過開關、雲端沒有,對;「寫進新條款要附人的原話」未查到對應程式 |

## 計劃與驗證紀錄

- S1–S4 與測試名、五支測試的說法一致。
- 簽章檔的 sha256 與測試檔相符。
- 「六支判斷函式改壞 148 處、136 處變紅」沒有重跑,也看不出是哪六支(檔裡有八支 `_gp_` 函式)。

## 未驗範圍

- 沒跑整套測試。
- 沒讀 r1、r2 開頭的卷證。
- 上表標「未查」或「未窮舉」的幾格沒有核完,派工要求不留未查,這幾處我沒做到。
- 「實作前是紅的」和〈量測〉的數字沒有重驗。

實驗只用 `/tmp/lumos-seat-work/code-最高指導原則/單reviewer-sonnet/` 裡的複本,已照指定指令刪掉;repo 沒改。

總結:最高等級 major,兩條(F1 是這次修補帶進來的;F2 是舊問題)。
