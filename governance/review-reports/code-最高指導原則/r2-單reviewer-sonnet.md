severity: major

## F1 對照表的「規格閘」寫「沒有單次放行」,實際上選擇點可以逐行放行
severity: major
blocking: yes
依據: file: `scripts/lumos:116424`、`scripts/lumos:116523`、`scripts/lumos:57209`、`scripts/lumos:20332`(函式 `_spec_gate_push_check`)
引句:「| 規格閘 | 計劃的條款寫法、條款綁的測試的紅綠、風險高的有沒有簽預期值 | 沒有單次放行,修到過為止;」
歸因:有證據的修復回歸。`git show f4896eb9b:…/Systems/最高指導原則.md` 裡沒有機械表的「規格閘」列(只在 AI 判斷表第 78 行),這格是這次修補新寫的。
推送前的規格閘(`spec-gate --push-check`)另跑一圈「選擇點」檢查,擋下後可以用 `lumos lint-waive choice:<檔>:<行> --note …` 或 `choice-clause:` 放行,AI 可做並留帳,放行過的行在判定時不再擋。這也跟同表「改壞程式後沒被抓到的處置 → AI 附一句理由」互相矛盾;建議改成「條款那幾項修到過為止;選擇點可附理由逐行放行,留帳」。(只讀了程式,未實跑。)

## F2 幾格漏寫不用理由的整道略過,合約測試那格還寫成「略過要附理由」
severity: major
blocking: yes
依據: file: `scripts/lumos:104725`–`104731`、`scripts/lumos:55409`、`scripts/hooks/pre-push`(秘密掃描、介面契約差異兩段的逃生訊息)
引句:「| 改到的合約所綁的測試 | 真的跑出來的紅綠 | 風險高的改動紅了會擋,略過要附理由,留帳;」
歸因:有證據的原有漏查。`git show f4896eb9b:…` 第 57–59 行已有同樣寫法,修補沿用。
具體繞法:`LUMOS_SKIP_BOUND_TESTS=1 git push` 不需任何理由就跳過合約測試閘,理由欄自動填 `env LUMOS_SKIP_BOUND_TESTS=1`。同樣地,`LUMOS_SKIP_SECRET_SCAN=1`、`LUMOS_SKIP_CONTRACT_DIFF=1`、`LUMOS_SKIP_LINT_NEW=1`、`LUMOS_SKIP_ANDROID_E2E=1` 都能整道關掉,對應的格子只寫「逐筆/逐條附理由」;建議各格補「或整道單次略過(不用理由)」。

## F3 `//` 註解的抄本只在假檔名上測過,真正用 `//` 的 `.ts` 檔不掃
severity: major
blocking: yes
依據: repro: 在審查複本的 `mods/claude/lumos-guard/hooks/register.ts` 尾端加兩行 `//` 註解(原話斷成兩半),再跑 `python3.14 scripts/test_lumos.py -k guiding_principle_single`
```
2.7s  t_guiding_principle_single_home
15 passed, 0 failed
```
引句:「_GP_TEXT = {"", ".md", ".py", ".sh", ".ps1", ".yml", ".yaml", ".txt", ".html"}」
歸因:有證據的原有漏查,修補不完整。修前的掃描清單(`scripts` 只收 md/py/lumos,不含 `mods`)同樣抓不到(讀 `f4896eb9b` 版得出,修前未實跑)。修後把 `mods` 加進掃描、也加了 `//` 的測項,但副檔名仍不含 `.ts`。
`mods/claude/*/hooks/*.ts` 是會對 AI 注入文字的掛鉤,把原話抄進去,測試照綠;`.js`、`.json` 也一樣。建議 `_GP_TEXT` 加 `.ts`、`.js`、`.json`(`scripts/vendor` 的壓縮檔可排除),並用一個 `.ts` 路徑走 `_gp_files` 測。

## F4 原則篇整支被刪時,四支測試變成略過而不是紅
severity: minor
blocking: no
依據: repro: 在複本 `rm` 掉原則篇後跑 `-k guiding_principle`
```
0 passed, 0 failed, 4 skipped(來源 repo 專用)
```
引句:「    _need_src(_GP_HOME, _GP_OLD_HOME)」
歸因:有證據的修復回歸(影響有限)。修前版沒有 `_need_src`,刪掉家那一篇時 S1 的 `has ^ {home}` 會紅。
S1 的說明寫要抓「家裡那一份被刪掉」,現在只剩不帶 `-k` 的全套靠跳過數上限判紅(`scripts/test_lumos.py:1494`,讀碼,未跑全套),子集跑不會點名。建議改用消費專案沒有、而原則篇以外的標記檔做略過條件(例如只 `_need_src("skills/lumos-project-notes")`)。

## F5 被註解掉的守則與對照表仍算數
severity: minor
blocking: no
依據: repro: 直接載入修後版函式餵輸入
```
comment-wrapped block: []
code-fence block: []
rows html-commented table before missing= []
rows html-commented table after missing= []
```
引句:「    if text.count(_GP_BLOCK) != 1:」
歸因:有證據的原有漏查(對照表那半修前後結果相同;守則那半的比對是子字串)。
把三條守則整段包進 `<!-- -->` 或圍欄,S4 回「沒問題」;把對照表整張包進註解,S2 照樣算有列。建議比對前先剝掉 HTML 註解與圍欄。

## F6 雲端有重查的幾列沒寫
severity: minor
blocking: no
依據: file: `.github/workflows/ci.yml`(gates 工作的 secret scan、證據大小、Anchor verify 三步)
引句:「| 秘密掃描、介面契約差異、介面契約比對 | 掃描與比對工具的輸出 | AI 逐筆附理由,留帳 |」
歸因:有證據的原有漏查(秘密掃描那格);證據大小那格是修補改寫時仍沒寫。
秘密掃描、證據大小、裁判簽名在雲端都會再查,別列寫了「雲端再查一次」、這三列沒寫,讀者會以為本機略過就沒人查。建議補上,並註明介面契約比對雲端不跑。

---

## 三問與案例結果

| 案例 | repair | preserve |
|---|---|---|
| 三條守則 | 刪半句、少一行、搬到 `##` 後、放兩次:測試檔內的反向案例在 `-k guiding_principle` 跑綠(48 passed)。整段包註解仍放行(F5) | 現行範本與兩份入口檔照綠 |
| 原話只有一份 | 引用 `>`:修前抓不到,修後抓到。JSDoc `*`:修前抓不到,修後抓到。`+` 清單、HTML 註解夾斷:前後都抓不到(少見,不另立)。`.ts` 裡的 `//`:仍抓不到(F3) | 只寫連結不誤報 |
| 對照表守衛 | 空列、缺證據格、`—`:修前放行,修後擋下。缺放行欄、只列在候選表:檔內案例綠 | 寫齊的列不誤報。格內寫 `\|` 修後會被判沒列(偏嚴且訊息會誤導,不另立) |
| 別的專案 | 缺檔時四支記略過(實跑確認) | 本倉庫四支都有跑。副作用見 F4 |
| 對照表內容 | 未全部一致(F1、F2、F6) | — |
| 審查說明 | 留下的那份有設計審例外,四處指路有講要看什麼 | 跟 `4dbaab915` 比:進不進 `candidates`、`note` 只收代碼審、沒有漏標清單、根除順序都還在,沒看到矛盾 |

## 對照表逐列核對

**機械判的**

| 列 | 結果 |
|---|---|
| 秘密掃描/介面契約 | 不完整(F2、F6) |
| C# 規則包…新增告警 | 不完整,漏 `LUMOS_SKIP_LINT_NEW`(F2) |
| 單一測試怎麼跑 | 對 |
| 改到的合約所綁的測試 | 錯,env 略過不需理由(F2) |
| 規格閘 | 錯(F1) |
| 雲端檢查 | 對(主線保護依專案說明,未查 GitHub 設定) |
| 圖譜健檢 | 對(pre-push 無略過變數,ci.yml 有 `doctor --ci`) |
| 筆記形狀 | 對 |
| 每支檔有家 | 對(ci.yml 沒有 home check) |
| 提交前檢查 | 對(ci.yml 無此查;post-commit 記帳) |
| 存量漂移 | 對 |
| Room | 對(可略過並留帳;CI 不接) |
| 裁判檔防竄改、裁判簽名 | 放行方式對;雲端重查沒寫(F6) |
| 簽名檔沒提交 | 對 |
| 工具檔完整 | 未查(只看到它是總表項目) |
| 證據大小 | 放行方式對;雲端重查沒寫(F6) |
| 敏感路徑 | 未查 |
| 風險高低與審查等級 | 未查 |
| 改到的判斷有沒有測試守 | 放行指向下一張表,對;支援語言未逐一查 |
| 目標架構 | 未查 |
| 部署後驗收 | 未查 |
| 手機端到端 | 可附理由放行那半對;漏整道略過(F2) |
| 資安護欄 | 部分:掛鉤訊息寫由人簽例外;簽章驗證未查 |

**要 AI 判斷**

| 列 | 結果 |
|---|---|
| 代碼審判定 | 放行與雲端重查對;「引用由工具核對」未逐一查 |
| 設計審處置閘 | 未查 |
| 回頭重讀 | 對 |
| 修完審查發現 | 「只提醒不擋」對(指令 help 明寫) |
| 改壞後沒抓到的處置 | 對(放行理由另有標籤與字數要求) |

## 固定席筆記
這份修補只改測試、圖譜筆記、技能說明與帳本,沒動 `scripts/lumos` 與掛鉤。所列合約(search、re-inject、guard kill、code-loop check、設計審第五步)的行為不受影響。測試假綠形態那條合約跟 F3 同類:`//` 的反向案例只餵假路徑,沒證明真檔走得到。

## 未驗範圍
- 沒跑整套測試,只跑了 `-k guiding_principle` 系列。
- 上表標「未查」的列。
- F1、F2 只讀程式,沒實際走一次放行或略過。
- r1 的報告依指示沒讀,所以上一輪重大問題是否修好,只能照 `r2-cases.md` 的 repair 欄判。

實驗目錄 `/tmp/lumos-seat-work/code-最高指導原則/單reviewer-sonnet` 已刪。

一行總結:最高等級 major(F1、F2、F3);F1 是這次修補帶進來的錯格。
