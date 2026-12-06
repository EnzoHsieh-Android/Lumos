# r2 收貨紀錄(code-舊名圖譜沿用不另長)

## 派工與收貨

- 2026-12-06 派兩席全新代理(正確性-sonnet、架構對齊-sonnet),材料依 r2-dispatch.json:完整快照 r2-snapshot.patch(449 行,sha256 1cac2bec05d0f00b35a179c2f84790379fe61ea0ba4e107f5bab15b11d43d37a,範圍 c555d354e..d9cec43ef)、修補差異 r2-repair.patch(d049c9c5c→d9cec43ef,74 行)、來源 r2-repair-binding.json。派工詞禁讀 r1- 開頭的卷證。
- 派工前:`lumos loop fix-check code-舊名圖譜沿用不另長 --round r1` rc0「全部通過(170.2s)(修正前 d049c9c5 → 修正後 d9cec43e)」,工具只印終端、沒有結果檔;它點名的殺傷力配方 `lumos guard kill Systems/canary-audit --id 259cf76bb8ae` 重跑 killed。`lint-new --diff c555d354e..HEAD` rc0 clean。`dispatch-lens` 派工前暖過快取。
- 兩份報告從子代理逐字稿抽最後一則回覆存檔。架構對齊席第一版第 3 行總結句寫了「整份沒有 major」被 report-normalize 判成總結句提到高於檔級的等級字樣,退回該席原樣重交、只改那一句為「整份沒有比 minor 更重的發現」,未記帳前覆蓋存檔。
- 兩份 report-normalize 已正規化、quote-check 全數錨定;refcheck 的 file:line 全部對得上(missing 只有資料夾名樣式)。
- reflog 沒有席位造成的項目;兩席臨時目錄:正確性席自刪,架構對齊席由編排者刪。正確性席跑紅測試留下的 gctl-run 現場(含 legacyrepo 那份)由編排者確認沒有程序開著後刪除。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| e3 | 正確性 F1 | HIT:新測試 t_vault_slug_round_trip_rejects_bare_dash_knowledge 修前紅——`_slug_of_vault(docs/-knowledge)` 回空字串;init --force 與 update rc0、docs/ 多出 knowledge、紀律區塊寫成 docs/knowledge/;doctor 判一致 | 折入 |
| e4 | 架構對齊 F1 | HIT:同檔 `_ns_vault_rel`、`_drift_vault_rel`、`_arch_target_vault_rel` 帶用途前綴,`_vault_rel` 沒帶 | 放行,理由見下 |
| e5 | 架構對齊 F2(⚠ 交編排者) | HIT:`_vault_slug_of(bare=True)` 對 docs/knowledge 回 knowledge,`_slug_of_vault` 回空字串 | 折入(docstring 互指,判 minor 不升 major) |

## 先查世界

- PRIOR-ART:(e3,名字↔slug 轉換撞值)查「round-trip invariant encode decode reject unrepresentable value」。Narcissus(https://arxiv.org/pdf/1803.04870)指出非單射的格式不可能有正確的解碼器;Optimism 的 Encoding 不變式(https://go-mod-viewer.appspot.com/github.com/ethereum-optimism/optimism@v1.7.2/packages/contracts-bedrock/test/invariants/Encoding.t.sol)與 Haskell sv 函式庫(https://hackage-origin.haskell.org/package/sv-1.0/candidate/src/test/Data/Sv/RoundTripsDecodeEncode.hs)都用「轉過去再轉回來要相等」當測試。採用:docs/-knowledge 與 docs/knowledge 都會對到空字串,是同一種非單射;解碼端(`_slug_of_vault`)遇到拼不回原資料夾的名字回 None、呼叫端擋下,不默默對到舊名;測試加三種合法佈局的來回相等。不採:把空字串哨兵換成別的值(另一個字串一樣可能撞,None 會讓所有把 slug 當字串用的下游都要多判)。工具裡另一處(提交寫法的計劃路徑規則,`segs[1].endswith("-knowledge") and len(segs[1]) > len("-knowledge")`)本來就不把 docs/-knowledge 當圖譜資料夾,這次的判法跟它一致。
- PRIOR-ART:(e5,同名相近的兩支轉換)沿用 r1 查過的「None 表示沒有、空字串表示已知是空」;兩支輸入域不同(git 樹路徑字串 vs 檔案系統資料夾)、回傳意思不同(資料夾全名 vs 拼路徑用的 slug),在 `_slug_of_vault` 的說明寫明跟 `_vault_slug_of` 的差別,讓接手的人不用猜。

## 修補

- e3 出處清單:`_slug_of_vault` 的三個呼叫端——cmd_init(既有圖譜取 slug)、cmd_update(取 slug)、doctor Check D(取 slug 比對紀律區塊);`_vault_rel` 的說明裡「空字串不會跟真的 slug 撞」那句;Systems/lumos-cli-lifecycle 那行 WHY 的〔代價〕;Issue〈進度〉。三個呼叫端各有反向案例(新測試三段斷言 init、update、doctor),正向案例是三種合法佈局來回相等(新測試)加舊名照跑(t_wire_suggestion_keeps_legacy_docs_knowledge_vault)。
- e3 修法:`_slug_of_vault` 對名字剛好是 -knowledge 回 None;共用訊息常數 `_VAULT_SLUG_UNKNOWN`;cmd_init 與 cmd_update 遇到 None 印「擋下:…改名成 docs/<名>-knowledge 再跑一次」回 2,擋在寫任何檔之前;doctor Check D 遇到 None 用 warn 報推不出、不比對。`_vault_rel` 說明那句改寫。
- e5 修法:`_slug_of_vault` 說明加一段跟 `_vault_slug_of` 的差別。
- 驗證:新測試修前紅、修後綠。改壞統計(每處在複本上改壞、跑 `-k vault_slug_round_trip`,跑前清 __pycache__):拿掉 -knowledge 回 None → 紅;拿掉 init 擋下 → 紅;拿掉 update 擋下 → 紅;doctor 不判 None → 紅;init 擋下改回 0 → 紅。5 殺 0 存活。相關子集(legacy_docs_knowledge、wire_suggestion、check_d、init、update、reinject、slug)見 r3 收貨紀錄。
- 保留候選:舊名、新名、docs/knowledge-knowledge 三種佈局 init/update/doctor 行為不變(新測試的來回相等+既有舊名整合測試);`--name` 顯式給值不經 `_slug_of_vault`,不受影響。

## 放行理由

- e4:`_vault_rel` 跟三個帶前綴的函式不是同一族——那三支吃 repo 根加提交、從 git 樹找出圖譜資料夾;這支只做 slug→相對路徑的字串轉換,是 `_slug_of_vault` 的反向。命名對稱(`_vault_rel`/`_slug_of_vault`)比照 `_vault_in`、`_slugify_vault` 的無前綴風格;擺在唯一用到範本替換的 `_expected_claude_body` 旁邊。改名會動到 init、update、doctor、scaffold 與筆記多處,只換名字不改行為,不值得在這輪動。

## 修補因果

- e3:有證據的修復回歸(相對主線基線)——正確性席跑 c555d354e 版 `init --force` 保留 docs/-knowledge、d9cec43ef 版另建 docs/knowledge;這是第一個功能提交(d049c9c5c)引入的,不是 r1 修補(d9cec43ef 只改 update 開頭那行)造成。所以相對 r1 修補的 regression-set 為 none。
- e4、e5:對象都在第一個功能提交就存在,不是 r1 修補造成。
