# code-證據包產生與派工注入 r3 收貨紀錄

- 範圍:a0ea8df37bcb2278d96b0feaf6551bd9c4e256cd..1509b6b5507c97f9a8218425c13cdf6cb15606b2(凍結 r3-snapshot.patch,sha256 270fd92510ffc273dab6cabd0afaaf658cec338618ff270c2b68668299161320,2751 行;排除同 r2)。r2 折入後主線又前進到 a0ea8df(PR #301,只有文件),在凍結前合進來,分岔點因此移到 a0ea8df;合併只有治理帳衝突,以兩邊並存解(祖先 128269 行 + 我方 45 + 主線 5 = 128319,每行都是合法 JSON),anchor verify 15 個檔都跟基準線一致。
- 拆包:r3-pkg-src.patch(1227 行)、r3-pkg-docs.patch(491 行)、r3-pkg-tests.patch(1033 行)、資安席拿整份;三包檔案清單合起來跟凍結 patch 一致(12 支)。
- 修補鏡頭:r3-repair.patch(531d1bb→f7dc8fa,r2 折入那一個提交);真正改的只有文件與 scripts/lumos 一行註解,其餘是 r2 卷證與帳本(binding 列 archive_only 20 份)。r2 折入全是 spec 類,依手冊不寫修正紀錄、不跑修正關卡,binding 寫明。
- 派工前機械查:lint-new 同範圍 rc0、狀態 clean;pitfalls 只留 1 筆 pitfalls-builtin(scripts/lumos `os.open`),七席都判誤報。
- 圖譜鏡頭:同 r2 的工具缺口,手跑 `LUMOS_LENS_WARMING=1 … dispatch-lens --json` 存 r3-lens.txt(5297 字、固定席 8 篇),派工詞寫明必讀;七席都逐條答了。
- 收貨四道:七份 report-normalize 都已正規化;quote-check 有引句的四席全錨,乾淨三席沒有引句;refcheck 只有 `governance/residual-index.json` 不存在(席位只是說它沒變動);seat-check 只有觀測。
- 臨時目錄:/tmp/lumos-seat-work/code-證據包產生與派工注入 底下各席子目錄都已刪、lsof 無程序。
- 席位越界:資源席自承實驗中用了 `pkill -x sleep`,可能殺到同機其他程序的 sleep;同輪其他席的報告沒有實驗被打斷的跡象。下一輪派工詞加一句不准用 pkill/killall 這類按名字殺程序的指令。
- 資安席第一次交回的總結句寫「也沒有要報的 minor」,記帳時被判成總結句藏了比 clean 高的等級而擋;退回該席只改那一句(改成「也沒有其他要報的問題」)重交,diff 核過只差那一行,未記帳前覆寫。
- 邊界席交回後又在背景刪臨時目錄,第二次通知只確認刪除完成、結論不變;報告取第一次完整那份。

## 先查世界

- PRIOR-ART:測試抓不到改壞(f31–f35,同族 r2 的 f27–f30)——Google〈Practical Mutation Testing at Scale〉每行挑一個變異當測試目標;PIT 的 RemoveConditionals、Stryker 的 ConditionalExpression/LogicalOperator 都是把判斷整個換掉看測試紅不紅。採用:每個被點名的判斷分支各補一個案例,補完在隔離複本逐一改壞確認翻紅(11 個變異全紅,見重現表下方),不只補席位點的那一行;去重欄位六欄每一欄都補一組只差那一欄的案例。來源 https://arxiv.org/pdf/2102.11378 、https://pitest.org/quickstart/mutators/ 、https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/
  方向:對 — 這一組連兩輪出現(r2 minor、r3 major)是同一個形狀:判斷分支沒有逐支的反向案例;業界做法就是差異式變異測試逐分支補,不需要換形狀;本輪改用逐分支變異驗證而不是只補點名處。來源同上兩個網址(Google 論文、PIT 變異子清單)。
- f36、f37(文件接線):照掛鉤程式實際行為寫明,查無需外部做法。
- f38–f40(放行):理由見下,不另查。

## 歸因(修補因果核對)

- 上一輪修補 531d1bb→f7dc8fa 只改文件與一行註解;架構對齊席以三版 `ast.dump` 比對 scripts/lumos 全等,邊界席以 `_evidence_pack_items` 探針在修前修後同一輸入結果相同。
- f31–f40 都在修補前的程式與測試裡就存在(席位逐條附兩版比對),沒有由上一輪修補造成的發現,`--regression-set none`。

## 重現表

| id | 來源 | 重現 | 結果 |
|---|---|---|---|
| f31 | 邊界 #1 | 隔離複本把 `_EVIDENCE_ID_FIELDS` 拿掉 "commit" 跑 `-k t_evidence_pack_stable_ids` → 8 passed, 0 failed | HIT |
| f32 | 邊界 #2 | 隔離複本把 `_evidence_pack_config` 的 via_link 只留 `p.is_symlink()` 跑 `-k t_lens_evidence_pack_gate_off` → 11 passed, 0 failed | HIT |
| f33 | 邊界 #3 | 讀 `t_lens_evidence_pack_sanitized`:只在 detail 放框線,來源、狀態、編號、行號的出口沒有案例 | HIT |
| f34 | 邊界 #4 | 讀 `t_evidence_pack_range_edges`:空範圍只有 `<sha>..<sha>` 一種寫法 | HIT |
| f35 | 邊界 #5 | 讀 S14 測試:sha256 全用小寫 | HIT |
| f36 | 整合 #1 | 讀掛鉤 main:`find_marker` 與 `find_spec_marker` 都沒有就 return 0;`--repo` 取 `CLAUDE_PROJECT_DIR` | HIT |
| f37 | 整合 #2 | 讀計劃範圍 3「三個」與 `_evidence_pack_collect` 只收兩個來源 | HIT |
| f38 | 架構對齊 #1 | grep `_sha256_bytes` 定義存在,證據包讀寫兩處用 `_hl.sha256(...).hexdigest()` | HIT |
| f39 | 架構對齊 #2 | 讀 `_lens_evidence_fail_text` 直接查原因句表,沒有 `if code not in CODES` | HIT |
| f40 | 資源 #1 | 席位 750 輪隨機送訊號未重現;讀 `_lint_spawn_mask` 只擋 SIGTERM | 採信(程式碼上的空窗,實測未命中) |

變異驗證(補測試後,隔離複本 1509b6b 程式 + 新測試):拿掉 commit/rule/line 各 11 passed 1 failed;資料夾捷徑 12 passed 1 failed;狀態、說明、來源、編號、行號原樣各 8 passed 1 failed;空範圍比原字串 7 passed 2 failed;sha 不轉小寫 38 passed 1 failed;原程式 missing_note 39 passed 0 failed。`-k evidence` 子集 1009 passed, 0 failed。

## 發現與去向

- f31 major(邊界 #1):S1 補只差行號、規則、提交、來源四組,各要求兩筆編號不同 → 折入(code)
- f32 major(邊界 #2):S19 補 `.lumos` 資料夾是捷徑、指到 gate off → 當 on 一條警告 → 折入(code)
- f33 minor(邊界 #3):S16 補來源、狀態、說明、編號、行號五個出口各帶換行,行數不變 → 折入(code)
- f34 minor(邊界 #4):S3 補 `main..<同一提交完整編號>` 回 empty_range,另補提交不存在回 git_failed(r2 f29 同族)→ 折入(code)
- f35 minor(邊界 #5):S14 補大寫 sha256 照讀 → 折入(code)
- f36 minor(整合 #1):Systems/證據包〈怎麼用〉寫明要在開會談的專案目錄產、派工詞要同時有 `LUMOS-IMPACT:` 行 → 折入(spec)
- f37 minor(整合 #2):計劃範圍 3 改成「設計三個,第一個分支只接①與③」,②註明另開分支 → 折入(spec)
- f38 minor(架構對齊 #1):放行。理由:結構沒錯、只是少用共用函式,換成 `_sha256_bytes` 是純改寫,上限輪後再動程式會多一輪審查面;排進工單同一批。
- f39 minor(架構對齊 #2):放行。理由:兩表鍵集合相等已由 S14 測試守著,產線沒有登記檢查不會讓沒登記的代碼漏出(查表會直接丟 KeyError 被外層寬接收成 internal);改成跟鄰居同形是純改寫,排進工單同一批。
- f40 minor(資源 #1):放行。理由:fork 到 exec 間 1–3 毫秒的理論空窗,750 輪實測未命中;同一機制推送前閘與 lint-new 也一樣,不是證據包新增;留下的孤兒最多跑到它自己的逾時。
