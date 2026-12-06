# r2 收貨紀錄(code-Kotlin專案init提示規則包)

## 派工與收貨

- 2026-12-06 派兩席全新代理(正確性-sonnet 帶 LUMOS-ROLE-CARDS: on;架構對齊-sonnet)。審材:r2-snapshot-review.patch(完整改動 46bc14c54..3069b9b93,排除審查卷證與兩本純追加的帳)、修補差異 r2-repair-review.patch(修前 74c965b50 → 修後 3069b9b93)與 r2-repair-binding.json;派工詞禁讀上輪卷證。記帳用的整份快照是 r2-snapshot.patch。
- 派工前 `lumos loop fix-check code-Kotlin專案init提示規則包 --round r1` 全部通過(結果存 r1-fix-check.txt);它點名的殺傷力配方 Systems/canary-audit 259cf76bb8ae 重跑 killed。
- 兩份報告從子代理逐字稿取出存檔;report-normalize 都已正規;quote-check 對 r2-snapshot.patch 全數錨定;refcheck 架構對齊席 1 處佐證寫成帶版本的 `路徑@提交:行號` 找不到檔(只是佐證格式,引句已錨定)。
- `git reflog -3` 只有編排者自己的提交與 amend,席位沒動 git;兩席臨時目錄已自刪(目錄空)。

## 條目

| id | 來源 | 嚴重度 | 摘要 |
|---|---|---|---|
| d1 | 正確性 F1 | minor | Kotlin 加 eslint 並存時兩份範本都說存成 .lumos/lint.json,eslint 那份沒教合併,照順序各存一次後者蓋掉 kt |
| b1 | 架構對齊 F1 | minor | `_kt_lint_unwired(root, lf=None)` 把「給 root 自己讀」與「呼叫端傳已讀資料」兩種取法混在一支函式 |
| b2 | 架構對齊 F2 | minor | 新測試用每次重載的 `_load_lumos_module()`,同組 eslint 測試用快取的 `_load_lumos_inproc()` |

## 重現表

| id | 重現 | 判定 |
|---|---|---|
| d1 | 編排者在臨時骨架(根目錄 eslint.config.js 加 src/A.kt、沒有 lint.json)跑 doctor:Kotlin 那則寫「已經有的話把 kt 這一鍵併進去」,eslint 那則只寫「把下面這份存成 .lumos/lint.json」;修前同骨架只印 eslint 一則 | HIT |
| b1 | 讀 3069b9b93 的 `_kt_lint_unwired` 簽名與兩個呼叫端 | HIT |
| b2 | 讀 `t_doctor_lint_templates_pass_lint_check` 第一行 | HIT |

## 先查世界

- PRIOR-ART(d1):多份設定片段並存時的業界做法是「指令可重跑、重跑會再指出缺的那塊」而不是要求一次合併正確——eslint 自己的 `npm init @eslint/config` 會偵測已有設定再問要不要覆蓋(https://eslint.org/docs/latest/use/getting-started );detekt 的 `--generate-config` 也是產新檔讓人自己合併(https://detekt.dev/docs/gettingstarted/cli )。本工具的健檢就是可重跑的檢查:eslint 那份蓋掉 kt 後,下一次 doctor 走「有宣告但沒 kt」再印 Kotlin 那則與範本,而 Kotlin 那則本身已寫明併進去。採用:放行,不改 eslint 那則的既有文字(那句是 2026-10-15 起就有的既有提醒,不是這次寫的)。
- PRIOR-ART(b1):Python 慣用「選填參數讓呼叫端傳已算好的值、沒傳就自己算」(例:標準庫 `json.dump` 的 `cls=None`、`functools.lru_cache` 之外的手動快取參數寫法),不引入新機制;資料型別仍是既有 `_lint_load_and_validate` 的回傳。放行。
- PRIOR-ART(b2):兩個載入器都是 repo 既有 helper;純函式呼叫兩者行為相同,同檔鄰近的 `t_lintcheck_validate` 也是自己載一份獨立模組。放行。

## 放行理由

- d1:會自癒(蓋掉 kt 後下一次健檢會再印 Kotlin 那則與範本),不損壞資料;Kotlin 那則已教合併;eslint 那句是既有提醒文字,本次不改。
- b1:沒有新機制,資料型別同既有 helper;席位自己判 minor。健檢端要吃 F 段已讀的那份(上一輪架構對齊席的要求),init 端沒有已讀的那份,選填參數是兩邊都滿足的最小寫法。
- b2:兩個載入器都是既有 helper,只差在快取;這支測試只呼叫純函式,結果不受影響。

## 修補因果

- d1:席位歸因「修復回歸」——修前同組合只印 eslint 一則,修後兩則並存才有蓋掉的可能;編排者重現同意。列入 regression-set。
- b1:選填參數是上一輪修補(回應上輪架構對齊)新增的,同列 regression-set。
- b2:新測試是上一輪修補新增的,同列 regression-set。
- 三條都是 minor、放行,不再修,不需要下一輪。
