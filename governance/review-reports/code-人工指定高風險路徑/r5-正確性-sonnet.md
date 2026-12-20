severity: major

## c1 遠端分支頂端的清單超過 8 份時整類丟掉,多一條無關分支反而讓該升的改動變成不升
severity: major
blocking: 是 對應 major:實測會把該升 high 的付款改動放行,而且是「多一個遠端分支,分級反而降低」,破壞「補讀只會多升」的合約。
引句:「return ([], "too-many-mainlines") if len(out) > _RISK_PATHS_MAINLINE_MAX else (out, None)」
- **輸入**:臨時 git 專案,主線叫 trunk,本機沒有 trunk 分支。`origin/trunk` 在分支開出去之後才加了 `src/Payments/**` 的清單。分支 feat 從沒有清單的提交開出去,只改 `src/Payments/x.cs`,範圍是分岔點到 feat 頂端。
  - 另有 8 條沒合併的遠端分支(`origin/dev0`…`dev7`),各自的宣告檔內容不同(各列自己的路徑)。
- **實測結果**:
  - 不同清單共 9 份(trunk 加 8 條):`state: 'missing'`,`hits: []`,沒有 `_up`,所以分級是 standard,付款檔被放行。
  - 刪掉一條 `dev0`,剩 8 份:`state: 'ok'`,`hits: ['src/Payments/x.cs']`,分級是 high,理由講另併了遠端分支頂端的清單。
- **成因**:
  - `_risk_paths_remote_tips` 不同清單超過 8 份就整類回 `([], "too-many-mainlines")`,真正的 trunk 清單也一起丟掉。
  - 接著 `_risk_paths_partial` 比不到任何東西,走 `_risk_paths_fallback`。退路只看終點那一版,終點是 feat、沒有清單,所以不升。
  - 這條路徑正是這一類要補的情境:主線不叫 main 或 master,而且清單是分岔後才加。
- **這是修補造成的**:這一類是這輪新增的。第 4 輪之前這種情境本來就判不到,現在 8 份時抓得到、9 份時又漏,行為跟別人的分支數量有關。
- **建議**:
  - 超過上限時照樣讀前 8 份,只把失敗原因回報;或把這一類的上限調高,例如 64,每份只多讀一次。
  - 或者超過上限時,只要任何遠端頂端有宣告檔就當成改到,不依賴終點那一版有沒有清單。
- **測試缺口**:`t_risk_paths_remote_tips_unnamed` 的「9 份回超過上限」只在函式層斷言回傳值。`t_risk_paths_extra_category_fail_keeps_others` 靠主線頂端那類頂住,沒有「失敗的那一類正是唯一帶清單的來源」的端到端案例。
- 佐證:
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81746`(`_risk_paths_remote_tips` 超過上限的回傳點)
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81864`(`_risk_paths_partial`)
  - file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81647`(`_risk_paths_fallback`,只看終點那一版)

## 已查過、無發現
- **遠端分支頂端的基本行為**:
  - 實測 trunk 情境:範圍從空樹算與從分岔點算都 high、命中付款檔、`_also` 含「遠端分支頂端」。
  - 沒有宣告檔的遠端分支不列(`<sha>:path missing` 行不會被 `_LENS_SHA_RE` 誤收,該正規式有 `^…$` 錨)。
  - 剛好 8 份照列,9 份回 `too-many-mainlines`(僅這個回傳值本身,後果見 c1)。
- **新加的 git 呼叫**:
  - `for-each-ref` 與 `cat-file --batch-check` 都走 `_lens_git`,有 20 秒上限,失敗或逾時回 `decl-git-failed`。
  - `data=` 參數確實存在且會送進標準輸入。
  - 沒有遠端追蹤分支時,第一個 `for-each-ref` 之後就提早回空,多出的是兩次便宜的 git 呼叫。
- **逐類失敗與 `_risk_paths_partial`**:
  - 有分岔點時用聯集。分岔點版讀不懂而補讀失敗,現在會升為 unreadable,比舊寫法更保守,方向正確。
  - 算不出分岔點或空樹起點時只比補讀那幾版。
  - `names` 為 None 時 `_risk_paths_match` 會設 `names-unknown`,`partial` 回 True,沒有掉進退路。
  - 主要那一版 git 讀不出時 extra 為空,走退路,跟舊行為一致。
- **`_risk_paths_unreadable_up` 抽出**:
  - 條件跟原內嵌寫法逐字相同。
  - 無失敗路徑的呼叫順序不變:先設 `_up`,再比。
- **樣式一律多比 `<樣式>/**`**:
  - `_risk_path_expand` 只對不以 `/**` 結尾的樣式多加一條。
  - `src/Pay?ents`、`src/*/Payments`、`**/app/Secrets`(含根層與深層)都比得到底下的檔。
  - 驗證階段仍擋中間雙星號與過寬樣式,展開不會繞過驗證。
  - 200 條展開成最多 400 條,仍受 `_RISK_PATHS_MATCH_MAX` 乘積上限約束。
- **既有行為不變**:
  - `_glob_too_wide` 與原本內嵌的判斷逐字等價,`_arch_targets_config` 結果不變。
  - `_trusted_decl_ref` 預設不帶 `with_why`,仍回兩格。
  - 掛鉤只換固定句,仍有測試釘住,舊文字只剩文件與測試的反向斷言。
- **CI**:補本機 main 那句有 `|| true`,本機已有 main 就略過,不會讓步驟失敗。
- **計劃條款**:S70 到 S72 與程式行為對得上,理由句 `_also` 叫法一致。
- **圖譜固定席節點**:這次沒有附,不適用。
- **次要觀察,不列為發現**:本機有 9 份以上不同清單(含別人沒合併的分支)時,另一半會過度升級,也就是終點有清單就一律 high。這屬於計劃已認的「只會多升」代價,與 c1 同根,一併處理即可。
