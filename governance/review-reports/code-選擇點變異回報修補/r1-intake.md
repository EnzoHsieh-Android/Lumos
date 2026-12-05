preflight-4: ran

# code-選擇點變異回報修補 第 1 輪收貨(2026-12-05,high,9 席)

材料:r1-snapshot.patch(7e73b4fda..0596675213,2944 行)。超過 1800 行,拆兩包:程式包 r1-snapshot-code.patch(1609 行:規則包、主程式、測試總檔、型錄、四篇 Issue、另一份計劃、三篇 Systems)給正確性、邊界、資源、通才、架構對齊、對答案六席;文件包 r1-snapshot-docs.patch(1687 行:治理帳、兩份計劃、Systems、設計審卷證)給整合席;資安與圖譜補答席讀整份。九席全部交回後才一次寫進卷證(從逐字稿存)。

## 派審前

- `pitfalls --diff` 文字輸出判 high,原因是新增告警 RUF046(`int(math.ceil(...))`);`--json` 判 standard。照派工指示走 high。RUF046 修掉後(059667521)`pitfalls` 判 standard、`lint-new` rc0 clean。
- 表態:棧別檢核題 0 題觸發,不用表態。
- 首輪自己變異:36 條改壞,原始輸出見 r1-repro.txt。存活 7 條:L2、L11(`timeout_s` 與秒數判 `>0` 換 `>=0`,上限至少 1 秒,等價)、L31、L36(`_choice_pick_iter` 的 ROR 判斷與 `pref != cands[0]`,上游 `_choice_first_cand` 已濾成 ROR、排第一的重排是空操作,等價)、L7(ceil 換 floor,整數下限分不出)、L22 到 L24(各模式讀表拿掉 `--branch` 沒有測試紅)。L7 與 L22 到 L24 補斷言(提交 059667521:下限 4.2 秒要進位成 5;四個模式帶齊讀的選項不擋),重跑四條都殺掉。
- 派工鏡頭:`dispatch-lens` 每次重算約 47 秒,快取沒命中,掛鉤 45 秒逾時沒附固定席(多席回報「派工尾端沒有附固定席節點」)。照手冊手跑 `lumos dispatch-lens`,把固定席原樣貼進派工詞,另派「圖譜-sonnet」一席補答。

## 機械收貨

- 9 份都已正規化。資源、通才、邊界、對答案、圖譜五席的總結句寫成「max severity: …」,圖譜席的 severity 寫成列表項。這五席退回原席只改格式重交,存的是重交版。
- quote-check:架構對齊、通才、圖譜全數錨定。整合席初交 #2 引句錨不到(它自己註明改用 file 佐證),退回原席只換成文件包裡逐字有的引句重交,重交版全數錨定;存的是重交版。正確性、邊界、資源、資安、對答案五席沒有 finding,也沒有引句。
- refcheck:各席 file 佐證都對得上。圖譜席提到的 `governance/residual-index.json` 是 missing,它在報告裡就是說這次沒動、也不存在這支檔,不是佐證。
- seat-check:只有 unreported 觀測,不擋。

## 重現表(席位宣稱 → 編排者機械重現)

| id | 宣稱 | 重現命令 | 結果 |
|---|---|---|---|
| I1 | 改動選擇點計劃 S9 列改字,預期值表簽核失效,推送閘會擋 | 在 059667521 的複本跑 `lumos spec-gate --push-check 7e73b4fda..HEAD` | HIT:印「[預期值表] Projects/改動選擇點都要有需求守住_計劃.md:預期值表(指紋 e819624831a4)還沒簽」、rc 1(r1-repro.txt) |
| I2 | 同一份計劃第 103 行〈用詞〉與第 210 行 S9 條款仍寫「測試掛住」 | `grep -n 測試掛住 docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md` | HIT:103、210 兩行命中 |
| I3 | 選擇點變異加速第四段計劃 FACT 第 43 行、選擇點變異加速計劃第 185、233 行仍寫「測試掛住」 | `grep -n 測試掛住` 兩份計劃 | HIT:43;185、214、233 命中(214 是表格描述「沒判測試掛住」,指狀態不是字樣) |
| K1 | 同 I3 的第四段計劃第 43 行 FACT | 同上 | HIT |
| G1 | 優先候選的身分算兩次 | 讀 `_choice_pick_iter` 新增段 | HIT(效能;資源席量過正常輸入幾乎沒差) |
| G2 | `_crb_pin_first_check` 沒比換上邊界候選後的 new_sha 與 also | 讀 helper | HIT(覆蓋面) |
| A1 | `choice_tables` 的 `first` 鍵事後補上 | 讀 check.py | HIT(寫法) |
| A2 | 逾時 reason 多「輸出摘錄:」標籤,與其他原因格式不同 | 讀 `_choice_kill_reason` | HIT(計劃〈做法〉2 明定) |

## 發現與處置

| id | 席 | 一句 | 等級 | 處置 |
|---|---|---|---|---|
| I1 | 整合 | 改動選擇點計劃預期值表 S9 列改字,簽核指紋失效,推送閘會擋 | major | 折入(process):不是程式缺陷,計劃〈落點〉本來就寫「照擋下訊息重簽」。修法是推送前由使用者跑 `lumos signoff 改動選擇點都要有需求守住_計劃 --expected`(本分支自己的計劃 Projects/選擇點變異回報修補_計劃 也要簽)。編排者不准代簽,留給使用者;推送閘會擋到簽為止 |
| I2 | 整合 | 同計劃第 103、210 行舊字樣 | minor | 折入(doc):103 改成現行字樣並註明 2026-12-05 前是「測試掛住」;210 條款改「壞版測試跑超過時限」。預期值表列沒動,指紋不因這兩行改變 |
| I3 | 整合 | 其他兩份計劃還說現行 reason 是「測試掛住」 | minor | 折入(doc):第四段計劃 FACT 第 43 行改字樣並把 confirmed 改成 2026-12-05;加速計劃第 185 行(S17 人工驗收)與第 233 行改成「壞版測試跑超過時限」並註明舊字樣。第 214 行預期值表列不動(描述狀態不是字樣,動了會讓那份計劃的簽核失效) |
| K1 | 圖譜 | 同 I3 的第四段計劃第 43 行 | minor | 折入:同 I3 |
| A1 | 架構對齊 | `first` 鍵沒在字典字面值一起宣告 | minor | 放行:結構與回傳形狀照鄰居 `_choice_retired_problems`,只是宣告位置;不修 |
| A2 | 架構對齊 | 逾時 reason 摘錄格式跟其他原因不同 | minor | 放行:計劃〈做法〉2 明定(已過設計審),統計鍵只看冒號前段;不修 |
| G1 | 通才 | 優先候選的身分算兩次 | minor | 放行:只在 C-1 到 C-4 的行且優先候選不在第一位時多算一次。資源席量過,兩千行檔 0.17 秒變 0.22 秒,單檔兩萬行才有感;不修 |
| G2 | 通才 | 釘值補驗沒比 new_sha 與 also | minor | 放行:編輯文字由 t_choice_pick_ror_boundary_first 逐列驗,ROR 列 also 恆為 None,講不出被放行的具體改壞;不修 |

本輪 major 1 條(I1,process)。沒有程式修補,只改文件。辯方不派:I1 已機械重現 HIT。

## 先列出處清單

- 「測試掛住」作為現行 reason 字樣的出處(grep 全 repo docs/、skills/、scripts/lumos):改動選擇點計劃 103、210(改);第四段計劃 43(改);加速計劃 185、233(改),214(表格描述,不改);第三段、第二段計劃、第四批計劃、Verification/2026-11-26、guard-kill、Issue 那幾處是歷史敘述或舊帳說明(講「當時」),不改;scripts/lumos 只剩註解提到舊帳鍵。
- 預期值表簽核:本分支改到預期值表的計劃只有改動選擇點計劃(S9 列)與本分支自己的計劃(新表),兩份都要使用者推前簽。

## 先查世界

PRIOR-ART:簽核綁內容、內容改了就失效——GitHub 保護分支「Dismiss stale pull request approvals when new commits are pushed」:審過的 diff 一變,核可就作廢,要重新核可(https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches 、https://github.blog/changelog/2023-06-06-security-enhancements-to-required-approvals-on-pull-requests/)。我們的預期值表指紋是同一形狀,採用:不繞過,交人重簽。
PRIOR-ART:改名後同步散落說法——docs-drift-guard 這類做法:改名要對全 repo 大小寫敏感搜舊字樣(README、docs、help 字串),列出改了哪些、留著的為什麼留(https://raw.githubusercontent.com/mohamedzhioua/proofguard/main/skills/docs-drift-guard/SKILL.md 、https://www.mintlify.com/library/how-to-stop-documentation-drift)。採用:上面〈先列出處清單〉就是照這個做。不採 CI 擋舊字樣:舊字樣在歷史敘述與舊帳說明裡合法存在。

## 三個特別檢驗點

1. 釘值測試改法有沒有放寬:正確性、通才、對答案三席獨立判「沒有實質放寬」——不帶優先表那一道仍逐項等於原釘值;帶優先表那一道只准 C-1 到 C-4 的行換成同列邊界候選且狀態 mutant,至少一行要真的換。唯一沒驗的是換上去那幾行的 new_sha 與 also(G2,放行)。
2. 另一份計劃〈用詞〉與 S9 條款舊字樣:整合席判 minor(不擋閘、會誤導),但同一份計劃 S9 列改字讓預期值表簽核失效是 major(I1)。103、210 已改;簽核交使用者。
3. t_kill_log_fail_excerpt:編排者與邊界席各自重現,主線與本分支在 TMPDIR=/private/tmp/… 下都是 14 過 2 敗、在 /tmp/… 下都全綠。原因是假 Gradle 輸出裡寫死 `/tmp/…` 字面路徑,遮罩用的是 `/private/tmp` 真實路徑,對不上。跟本案無關。

## 歸因

第 1 輪,沒有上一輪修補,regression_set 不適用。
