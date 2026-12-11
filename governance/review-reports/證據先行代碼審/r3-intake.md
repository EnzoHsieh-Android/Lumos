# 第三輪收貨紀錄(證據先行代碼審)

- 2026-12-11,六席(正確性、邊界、整合、資源併發、回滾、架構對齊,全 sonnet),major 34 條、minor 19 條;設計審跑滿 standard 上限三輪仍有 major。
- 使用者裁(2026-12-11 AskUserQuestion):「拆成三份小計劃 (Recommended)」。本迴圈以 `loop rewrite` 收尾,第三輪各席只記留痕、不記載體與處置清單;每條發現改由下面三份子計劃吸收,子計劃各自開設計審。
- 子計劃:
  - A = [[Projects/證據包產生與派工注入_計劃]](rewrite 的 successor)
  - B = [[Projects/記帳依據判讀與誤報紀錄_計劃]]
  - C = [[Projects/每席token統計_計劃]]
- 總綱 [[Projects/證據先行代碼審_計劃]] 保留決策 d1–d7,改成只指路。

## 先查世界

- PRIOR-ART: 跑滿上限後拆成小計劃各自審——同類做法是 Google 的小型變更審查實證(小變更審得快、審得深):https://google.github.io/eng-practices/review/developer/small-cls.html ;本 repo 先例是選擇點存活回指拆成三段各自審([[Projects/選擇點存活回指條款_計劃]])。採用。
- 方向:對 — 三輪 major 集中在「同一份計劃同時改產生端、派工端、記帳端、統計端」的接縫,拆開後每份只碰一端;來源同上兩個。

## 發現與去向

| 發現 | 嚴重度 | 一句 | 去向 |
|---|---|---|---|
| 正確性-F1 | major | 只看改動掃描用 --worktree 模式做不到 | A 範圍 3:改範圍版 `_lint_new_verdict(repo,"base..head")` |
| 正確性-F2 | major | LUMOS-EVIDENCE 要靠派工掛鉤,沒列掛鉤改動 | A 範圍 4:掛鉤認標記轉旗標,lands_in 加 codex-harness |
| 正確性-F3 | major | 快取命中時圖譜段被截、必答題丟 | A 範圍 5:證據包段獨立上限,不動圖譜段與快取 |
| 正確性-F4 | major | file: 依據記帳時沒範圍來源 | A 範圍 1(檔頭記 base/head)+ B 範圍 2(用 head 樹判) |
| 正確性-F5 | major | 資安切片會把密鑰原文寫進卷證 | A 範圍 1、6:不附程式片段,密鑰只收遮罩欄位 |
| 正確性-F6 | minor | pitfalls --json 沒帶 --no-lint | A 範圍 3 |
| 正確性-F7 | minor | S1 與 S4 對重跑要求互相頂 | A 範圍 1、2:不放產生時間、硬連結建檔不覆蓋 |
| 正確性-F8 | minor | 證據包壞檔時記帳行為沒定義 | B 範圍 2:記判不了、不擋記帳 |
| 回滾-F1 | major | 重跑逐位元相同與已存在拒絕矛盾 | A 範圍 1、2 |
| 回滾-F2 | major | 開關關掉後跟凍結閉包的關係沒定義 | B 範圍 3:新欄位不進凍結閉包、不被任何閘讀 |
| 回滾-F3 | major | 派工鏈沒列掛鉤、上限結構不合 | A 範圍 4、5 |
| 回滾-F4 | minor | file:/rule: 判讀輸入來源沒定義 | B 範圍 2 |
| 回滾-F5 | minor | basis_items 沒判法版本 | B 範圍 3:`basis_rev` |
| 邊界-F1 | major | --worktree 看不到範圍、掃描命令進不了白名單 | A 範圍 3 |
| 邊界-F2 | major | 快取圖譜段已截到上限、必答題已併入 | A 範圍 5 |
| 邊界-F3 | major | canary record 沒範圍來源、證據包沒記 base/head | A 範圍 1 + B 範圍 2 |
| 邊界-F4 | minor | 產生時間讓重跑被 --out 擋 | A 範圍 1 |
| 邊界-F5 | minor | 掛鉤端介面與失敗原因代碼沒定義 | A 範圍 4:`_LENS_FAIL_CODES` |
| 邊界-F6 | minor | 誤報筆數沒去重 | B 範圍 7 |
| 邊界-F7 | minor | 密鑰「有去向」標準前後不一 | B 範圍 6:統一成出現在 `誤報:` 或 `依據:` 行 |
| 整合-1 | major | --worktree 模式做不到 | A 範圍 3 |
| 整合-2 | major | 掛鉤沒列 | A 範圍 4 |
| 整合-3 | major | 快取只存圖譜段與上限縮小互斥 | A 範圍 5 |
| 整合-4 | major | gov --stats 窗口與欄位對映做不到 S19 | C 範圍 1、2 |
| 整合-5 | minor | secret-scan 每次寫帳、印人話 | A 範圍 6:`--json` 不寫帳 |
| 整合-6 | minor | 產生時間與 --out 衝突 | A 範圍 1 |
| 整合-7 | minor | file: 依據沒範圍來源 | B 範圍 2 |
| 整合-8 | minor | 折入數少三成會被機制本身推低 | C:只量 token 與折入數並印樣本數;撤除條件的判讀留給總綱,由人看樣本數判 |
| 資源併發-F1 | major | --worktree 收尾用不上、--diff 的 SIGTERM 只蓋一半 | A 範圍 3:範圍版登記 lintbase 目錄與子程序群組、兩段式 |
| 資源併發-F2 | major | 快取命中時必答題被截 | A 範圍 5 |
| 資源併發-F3 | major | 掛鉤沒接線、圖譜段失敗時證據包一起丟 | A 範圍 4:失敗分支照附 |
| 資源併發-F4 | major | secret-scan 每跑一次寫帳 | A 範圍 6 |
| 資源併發-F5 | minor | --out 衝突檢查時點與重建語意 | A 範圍 2 |
| 資源併發-F6 | minor | 證據包與帳欄沒上限 | A 範圍 2(1MB)+ B 範圍 3、5(200/500 筆) |
| 資源併發-F7 | minor | gov 投影缺欄、無 sha 列誤併 | B 範圍 7 + C 範圍 1、4 |
| 架構對齊-1 | minor | 標記行漏寫掛鉤一半 | A 範圍 4 |
| 架構對齊-2 | minor | --worktree 用途不對 | A 範圍 3 |
| 架構對齊-3 | minor | 新開關形狀跟既有區塊不同 | A 範圍 7、B 範圍 8:`<區塊>.gate` on/off |
| 架構對齊-4 | minor | 動到的檔的家沒進 lands_in | A、B、C 的 lands_in 各自列齊 |

## 子計劃規格閘(2026-12-11)

- A:依據來源 8 列、範圍覆蓋 7/7、條款 19、預期值表 19 列;風險高。
- B:依據來源 7 列、範圍覆蓋 8/8、條款 13、預期值表 13 列;風險高。
- C:依據來源 4 列、範圍覆蓋 5/5、條款 5、預期值表 5 列;風險高。
