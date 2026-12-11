# r2 收貨紀錄(證據先行代碼審,設計審第 2 輪)

## 收貨

- 六席(正確性、邊界、整合、資源併發、回滾、架構對齊,皆 sonnet)全數交回後才一次從逐字稿存檔(席報告收齊前沒動計劃與工作目錄)。
- 六份都已是正規化格式(`report-normalize` 不用改)。
- `quote-check --spec r2-snapshot.md`:六份全數錨定。
- `refcheck --repo .`:六份引的檔與行全部存在(missing 0、out_of_range 0)。
- `seat-check --dispatch r2-dispatch.json`:六份都沒提到 `r2-delta.patch`(只觀測不擋;各席都讀了全份快照,見各報告「已讀」段)。
- 第一輪整合席、資源併發席缺引句的問題這輪沒有再發生:每條都有 `引句:` 行。

## 發現編號

| 席 | id | 對應報告條 | 等級 |
|---|---|---|---|
| 正確性 | c1–c6 | F1–F6 | c1–c4、c6 major;c5 minor |
| 邊界 | b1–b10 | F1–F10 | b1–b4、b6、b7 major;其餘 minor |
| 整合 | i1–i8 | F1–F8 | i1–i4 major;其餘 minor |
| 資源併發 | k1–k6 | 1–6 | k1–k5 major;k6 minor |
| 回滾 | r1–r5 | F1–F5 | r1–r3 major;r4、r5 minor |
| 架構對齊 | a1–a5 | F1–F5 | a1 major;其餘 minor |

共 40 條,blocking 24 條(各席總結句:正確性 5、邊界 6、整合 4、資源併發 5、回滾 3、架構對齊 1)。

## 重現表

多席獨立一致的直接採信;單席的 major 由編排者機械查程式佐證。

| id | 查法 | 結果 | 採信 |
|---|---|---|---|
| c1、b2、r1、i1 | 四席獨立點到「沒依據 major 進 refuted-set 會被 `_mr_major_errs` 判不過」;`grep -n "沒有任何 id 指到" scripts/lumos` → 41589 行訊息「原報 major 一律只能折,要有一個折入的 id 指它」 | HIT | 採信 |
| c2、b1、i2、r3 | 四席獨立點到「依據是逐條、處置是逐 id,只靠選填的 finding_sources 對應」;報告引的 41536、41555 行 refcheck ok | HIT | 採信 |
| a1、k1、b8 | `sed -n 77951,77962p scripts/lumos`:docstring「因此不自動接手既有鎖……不得用來偷鎖」 | HIT | 採信 |
| b3 | `_lens_text_cap` 對整段套一次上限(77403 起);兩段各自上限加總會超過整段上限 | HIT | 採信 |
| k3 | `sed -n 47805,47812p scripts/lumos`:暫存檔只在 `_LINT_WT_REG` 不是 None(工作樹模式)才登記給 SIGTERM 處理器 | HIT | 採信 |
| k5、b6 | 計劃原文:密鑰切片「只遮命中那行、附前後各 5 行」;兩席獨立點到多行私鑰與鄰行外洩 | HIT(讀計劃即成立) | 採信 |
| i4 | `grep -n "def cmd_room_guard" -A2`:只回 rc 與文字,沒有結構化輸出 | HIT | 採信 |
| k2、b4、c6、b5 | 計劃原文:20 分鐘快取、派工各席各讀快取;多席獨立點到同輪各席可能看到不同證據 | HIT(讀計劃即成立) | 採信 |
| r2、b7、c3 | `_disposal_security_step` docstring「判定輪常是只派一席的 delta 輪」(41381 起,refcheck ok) | HIT | 採信 |
| k4 | 計劃同時寫「證據包讀新增告警閘的判定」與 S15「不另外執行」;`_lint_new_verdict` 沒有存檔判定(45993 註解) | HIT | 採信 |
| i3 | `.lumos/lint.json` 驗證器只收 `{副檔名: 命令[]}`(45441,refcheck ok),沒有資安標記欄 | HIT | 採信 |

其餘 minor 讀計劃原文即成立,不另重現。refuted:無。

## 先查世界

- PRIOR-ART:查「LLM code review findings must cite evidence grounding unsupported comments advisory」與「static analysis triage AI false positive advisory vs blocking CI gate」。業界做法:AI 判讀或證據不足的發現降成建議、保留在報告並標判讀,閘只擋確定性、可重現的結果(https://dev.to/aws-builders/let-an-ai-clear-out-your-false-positives-without-letting-it-hide-a-real-bug-1akl 、https://arxiv.org/html/2510.10290v1 證據接地的審查留言、https://www.augmentcode.com/guides/ai-code-review-accuracy 擋合併時要重精確度)。採用:依據判讀只留帳與提示、不改閘。
- 方向:要換 — 「處置閘新判法」這一族連兩輪出現(r1 折成 refuted-set 路線,r2 四席指出它跟既有核對互卡),而且這輪有 major。世界做法是判讀留紀錄、閘只認確定性結果;攤給使用者裁,使用者 2026-12-11 選「記帳判讀、閘不改」(d6)與「改成必答題、收貨時核」(d7)。來源同上兩個網址。
- PRIOR-ART:證據包一致性與時序(快取、鎖檔、派工各席讀不同份)——沿用本 repo 既有的 `spec-freeze --out` 加標記行做法:產物寫成卷證檔、派工詞貼一行指路,同輪各席讀同一份(Projects/派工鏡頭可指定目標repo_計劃)。採用;排除自建快取與鎖(既有 `_excl_lock_try` 明文不自動接手,自建接手會重開 ABA)。
- PRIOR-ART:密鑰切片外洩——gitleaks 本身以 `--redact` 遮比中字串,但不保證鄰行;改成密鑰命中不附任何切片(最保守、零新增曝露面)。

## 發現與去向

全部 40 條折入(`--finding-kind` 全為 spec)。

- 因 d6 拿掉處置閘新判法而解:c1、c2、c3、c4、b1、b2、i1、i2、r1、r2(判讀部分)、r3、r4、a4。
- 因 d7 拿掉資安去向閘與資安分類而解:b7、r2(資安部分)、i3。
- 改成卷證檔加標記行(拿掉快取與鎖):a1、k1、k2、k6、b4、b5、b8、c6;範圍 1、2,S4、S7、S8。
- 截斷算術:b3、a3 → 範圍 2 共用總上限、擴充 `_lens_emit_with_extra`,S10。
- 子程序收尾與讀/跑矛盾:k3、k4 → 範圍 6 證據包自己呼叫新增告警閘判定、用 --worktree 模式,S6、S22。
- 密鑰切片:k5、b6 → 密鑰命中不附切片,S20。
- 來源沒有結構化輸出:i4 → 第一版來源縮減,REVISIT。
- `file:` 依據行號:c5 → 改判 head 版樹,S14。
- 邊界輸入:b9 → S5。
- 統計口徑:b10、i5、r5、a2 → 範圍 5 去重、「—」、環境變數覆寫,S19;RETIRE-IF 改指標。
- 區塊範圍:i6 → 範圍 3,S16。
- 推送前彙總與 doctor 沒資料:i7 → 拿掉這兩個出口。
- 證據包仰賴編排者手跑:i8 → 改成跟 spec-freeze 同一步(既有流程已要求凍結材料),帳欄登記進 `_GOV_FIELD_TYPES`。
- lands_in 漏家:a5 → 補 reversibility-governance-ledger(gov --stats 的家);secret-scan 的家還不在主線,在範圍 6 寫明。

## 鏡像核對

折完派一個便宜代理(sonnet,唯讀)拿折入差異與六份席報告核對:逐條判已處理或因 d6、d7 消失,並查各節互相矛盾與殘留。回報待修 16 處,全部修進計劃:條款編號引用錯(對照檔 S18→S14)、密鑰兩條「不綁測試」改成「合進主線才寫」、凍結閉包只多驗檔沒被改、d1 與依據來源補 d6 的落法、d2 未決問題標已定案、r1 審計行標已被 r2 取代、minor 提示補 blocker 輪全折、密鑰小節與來源狀態列不被截斷、生效日涵蓋密鑰去向清單、沒帶 --evidence 印提醒(也補舊否決比對那條)、誤報一行可列多編號與小節 50 筆上限、誤報統計拆成 S24(scope 4)、開關關著時 gov --stats 印說明、lands_in 補 Systems/證據包。修完 lint 0 問題、規格閘範圍覆蓋與預期值表通過(24 條、24 列)。
