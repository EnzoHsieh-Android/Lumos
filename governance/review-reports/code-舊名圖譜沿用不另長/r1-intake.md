# r1 收貨紀錄(code-舊名圖譜沿用不另長)

## 派工與收貨

- 2026-12-06 派兩席全新代理(正確性-sonnet、架構對齊-sonnet),材料依 r1-dispatch.json:凍結快照 r1-snapshot.patch(433 行,sha256 c3bb9653dd083ccb8e68c87343977cc2d725a59edaafe09426985b62610951ca),範圍 c555d354e..d049c9c5c。
- 派工前 `lumos lint-new --diff c555d354e..HEAD` rc0、狀態 clean;`pitfalls --dispositions-template --carry` 沒有要答的檢核題;`code-loop check` OK(受波及合約測試 59 支全綠)。
- 派工前一刻 `lumos dispatch-lens` 暖過快取(約 40 秒);正確性席回報派工詞沒附到固定席節點(鏡頭超時),改讀 diff 內三篇筆記判合約不受影響。架構對齊席照指定鄰居函式比對。
- 兩份報告從子代理逐字稿抽最後一則回覆存檔。正確性席第一版最後一行「最大嚴重度:minor」被 report-normalize 判成不合規的嚴重度宣告,退回該席原樣重交、只改那一行為「最後總結:minor」(內容不變),未記帳前覆蓋存檔。
- report-normalize 兩份都已正規化;quote-check 兩份全數錨定;refcheck 的 missing 都是報告裡提到的資料夾名樣式(docs/knowledge、docs/{slug}-knowledge 等),不是要查的檔;seat-check 只觀測不擋。
- `git -C /Users/enzo/harness/lumos-legacy-vault reflog -5` 沒有席位造成的項目;git status 只有治理帳與本卷證目錄。
- 席位臨時目錄:正確性席自己刪了;架構對齊席的空目錄由編排者刪除。

## 重現表

| id | 來源 | 重現 | 判定 |
|---|---|---|---|
| e1 | 正確性 F1 | HIT:在 t_wire_suggestion_keeps_legacy_docs_knowledge_vault 加斷言「update 開頭那行講出 docs/knowledge/、不印空的 slug=」,修前紅(輸出 `…/legacyrepo（slug=）`) | 折入 |
| e2 | 架構對齊 F1 | HIT:`_vault_rel` 以空字串代表舊名,鄰居 `_vault_slug_of` 以 None 代表「不是圖譜」 | 放行,理由見下 |

## 先查世界

- PRIOR-ART:(e1/e2 同組:空字串當合法值 vs None)查「empty string sentinel vs None Python」。常見說法:None 表示「沒有值/未知」,空字串表示「已知是空」;顯示時要在輸出邊界轉成人看得懂的字,不讓內部特殊值直接漏到訊息裡。採用:舊名佈局是一種確定存在的佈局(已知的值),不是「沒有圖譜」,所以內部維持空字串;在印給人看的地方改印圖譜路徑。來源:https://www.datacamp.com/tutorial/python-none 、https://www.python.org/pipermail/tutor/2020-April/116399.html 、https://discuss.python.org/t/pep-661-sentinel-values/9126 (PEP 661 討論指出用字串當哨兵可能撞真資料;這裡的空字串不會撞,因為 `_slugify_vault` 空的時候回 project、`--name ""` 當沒給)。

## 修補(e1)

- 出處清單:grep `slug=`、`{slug}` 全檔,印 slug 給人看的地方只有 cmd_update 開頭那行;`_scaffold_project` 的 MOC 標題已用 `slug or kg.name`;init 的兩處印字已改印 `_vault_rel(slug)`。
- 修法:cmd_update 開頭那行改印 `（圖譜 {_vault_rel(slug)}/）`,所有佈局都印圖譜路徑。
- 驗證:修前紅、修後綠(`python3.14 scripts/test_lumos.py -k legacy_docs_knowledge` 12 passed);`-k update` 子集另跑。
- 保留候選:新名佈局 update 開頭那行照樣印出路徑(`docs/<slug>-knowledge/`);既有 update 測試沒有比對 `slug=` 字樣(grep test_lumos.py 無)。

## 放行理由

- e2:空字串不是「沒有」,是「舊名這種佈局」的合法 slug;改用 None 會讓 `_reinject_all`、`_vendor_toolchain` 等把 slug 當字串用的十來個下游都要多判一次,而且 f-string 會印出 None。鄰居 `_vault_slug_of` 的 None 是「不是圖譜」的意思,語意不同。代價已寫進 Systems/lumos-cli-lifecycle 那行 WHY 的 `[代價:]`,並有 RETIRE-IF 在舊名零使用時整段拿掉。

## 修補因果

- 第一輪,無上一輪修補。
