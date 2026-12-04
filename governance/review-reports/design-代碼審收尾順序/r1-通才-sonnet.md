severity: major

# 設計審 r1 通才席報告:代碼審收尾順序計劃

我讀完整份快照,並對照 scripts/lumos、scripts/hooks/pre-push、舊計劃筆記逐項查過。F2 的行為用臨時 repo 實跑確認,測完已刪。以下的「佐證」都是審材外查證,不是引句。

## 判定總表

| 項 | 判定 |
|---|---|
| A | 有洞。多擋方向成立,「不會少擋」不成立 |
| B | 有洞。計劃只講到「在主線上遠端沒有主線」一種變嚴,其餘形狀沒講,另有一個實跑確認的算錯起點 |
| C | 沿用條件(段身分相同)本身夠嚴,不會放行沒被盲判過的材料。但 `carried_from` 的寫入路徑沒定義 |
| D | 處理方式合理,但 S16 預設了結論,且與現行指紋的設計取捨衝突 |
| P1 | 成立,major |
| P2 | 成立,minor |
| P3 | 成立,major |
| P4 | 成立,major |
| P5 | 成立,minor |

## Findings

### F1 範圍 1、做法 1、實務隱患〈守衛面〉:遠端舊值本機找不到時,範圍從「全掃」縮成分岔點或只查最後一個提交
引句:「這次再判一次只會多擋、不會少擋自己的改動」
severity: major
blocking: 是。照字面實作會讓 force-push 後沒 fetch 的推送少擋,且推翻舊決定卻沒列進〈舊否決比對〉。

- **問題**:做法 1 把 `pp_block_range_for` 改成所有 `refs/heads/*` 都問 `push-range`。現行掛鉤對「遠端舊值本機找不到」的形狀,是用 `pp_range_for` 回空樹全掃。改後這個形狀進入 `_push_range_start`。
- **具體例**:
  - 輸入:force-push 後沒 fetch,遠端舊值不在本機,repo 又找不到主線。
  - 現況:空樹到頂端,全掃。
  - 照 spec:`_push_no_mainline` 退到頂端的第一個父提交,「只查最後一個提交」。
  - 有主線時:從分岔點算,也比空樹窄。
  - 與計劃矛盾:〈守衛面〉寫「只會多擋、不會少擋」,這句不成立。
  - 應該怎樣:舊值本機找不到時維持空樹,或直接不問 push-range。
- **舊否決**:舊計劃明確否決過這條路,理由是設計審 r2 兩席實跑確認它比空樹鬆。
  - file: `docs/lumos-toolchain-knowledge/Projects/新分支首推會擋的閘改用真起點_計劃.md:34`:「不做:遠端舊值本機找不到(force-push 後沒 fetch)……照舊從空樹算(寧可多擋)」。
  - file: `docs/lumos-toolchain-knowledge/Projects/新分支首推會擋的閘改用真起點_計劃.md:17`:WHY 的〔不選〕寫「遠端舊值找不到也走它(……找不到主線時退到只查最後一個提交,比今天的空樹鬆)」。
  - file: `docs/lumos-toolchain-knowledge/Projects/新分支首推會擋的閘改用真起點_計劃.md:67`:S5 現有條款要求這個形狀「範圍跟改之前一樣」,綁測試 `t_prepush_newbranch_tip_on_main`。本計劃沒有列出要改這條。
- **程式佐證**:
  - file: `scripts/lumos:73286`(`_push_no_mainline`)有「遠端舊值在本機找不到:從頂端的第一個父提交算,只查最後一個提交」。
  - file: `scripts/hooks/pre-push:50-60` 的註解寫「不是 fail-open:放行會讓『推個新分支』變成穩定繞法」。
- **修法**:`pp_block_range_for` 只在「舊值全零,或舊值本機存在(`git cat-file -e`)」時問 push-range。

### F2 範圍 1、做法 2:本機 check 用「分支上游」當遠端舊值,上游是 origin/main 時起點算錯
引句:「遠端舊值取目前分支的上游(沒有上游當新分支首推)」
severity: major
blocking: 是。照字面實作,最常見的開分支法會得到錯的範圍,可能把主線的改動反向算進來。

- **問題**:`git checkout -b feat origin/main` 會把上游設成 origin/main,這是預設行為。做法 2 取 `<分支>@{upstream}` 當舊值,再交給 `_push_range_start`。
- **實跑結果**:
  - 設定:feat 從 m0 開出,上游是 origin/main,之後 origin/main 前進到 m1。
  - 結果:`_push_range_start(old=origin/main 頂端, tip=feat 頂端, "origin", "refs/heads/feat")` 回 `(m1, "一般增量推送:從遠端舊值 … 算")`。
  - 應該怎樣:起點是分岔點 m0。
- **原因**:`_push_pick_base` 見到所有分岔點都是舊值的祖先就用舊值。這裡的「舊值」是 origin/main,不是這條分支自己推過的位置。範圍變成 m1..HEAD,若 pitfalls 與 lint 用兩點差異比對,會把 m1 新增的檔案算成這條分支刪掉的。
- **缺的規則**:計劃沒有要求「上游必須是同名遠端分支(`refs/remotes/<遠端>/<分支名>`)才當舊值」,也沒有排除上游是主線或本機分支的形狀。
- **關聯**:上游是本機分支(遠端名是 `.`)時,舊值會取本機分支的頂端,同樣的問題也會出現。

### F3 範圍 1、實務隱患〈本機 check 會變嚴〉、天花板 4(題 B):變嚴與變窄的形狀只列了一種
引句:「本機主線有還沒推的提交時,本機 check 的範圍比推送窄」
severity: minor
blocking: 否。F2 是正確性洞,這條只是說明不完整,實作不會因此做錯。

我把各形狀逐一列出。

| 形狀 | 現況 | 改後 | 計劃有沒有講 |
|---|---|---|---|
| 在 main、遠端沒有 main | merge-base==HEAD 放行 | 空樹到 HEAD,照擋 | 有講 |
| 在 main、有上游 origin/main、有未推提交 | 放行(本機 main 候選等於 HEAD) | origin/main..HEAD,照擋 | 沒講 |
| 在 main、已全推 | 放行 | 空範圍(tip..tip) | 沒講,空範圍的 tier 是否可預期也沒寫 |
| 功能分支、無上游 | 分岔點..HEAD | 不變(首推形狀) | 一致 |
| 功能分支、上游是同名遠端分支 | 整條分支對主線 | 只剩未推提交(題 P2) | 沒講 |
| 功能分支、上游是 origin/main | 分岔點 | 見 F2,算錯 | 沒講 |

- 使用者看到的:
  - 在 main 上原本會放行的本機 check 改成照擋。這一點對應議題 5 症狀 3,合理。
  - 功能分支推過一次後,本機 tier 只看未推提交。這與推送行為一致,但〈天花板〉4 只寫了「本機主線有未推提交時比推送窄」,沒寫這個方向。
- 題 B 要求的「變窄」確實存在,就是上表第 5 列。

### F4 做法 2 對 `_kt_bj_segments`(題 P3):盲判預設範圍不跟著改,在 main 上與 check 分家
引句:「分離 HEAD 照舊走 `_codeloop_default_range`」
severity: major
blocking: 是。照字面實作,在 main 上 check 會要求盲判票,但 `blind-judge` 不帶 `--diff` 又算不出範圍,形成死鎖,要靠使用者想到加 `--diff` 才解得開。

- **問題**:計劃只改 `_codeloop_guard_verdict` 不帶 `diff_range` 那段。`_kt_bj_segments` 不帶 `--diff` 時仍走舊的 `_codeloop_default_range`(含本機 main 候選)。
- **具體例**:
  - 輸入:在 main 上有未推提交,有情境段需要盲判。
  - check:新範圍是 origin/main..HEAD,算出情境段,要求盲判票。
  - `lumos code-loop blind-judge --template`:舊預設起點等於 HEAD,範圍成 None,在 main 上 `_codeloop_disp_range` 原樣回 None,印「擋下:算不出改動範圍」。
  - 應該怎樣:兩邊共用同一個範圍函式。
- **佐證**:
  - file: `scripts/lumos:79538`(`_kt_bj_segments`):「if not diff_range: _mb, diff_range = _codeloop_default_range(...)」,docstring 寫「跟 code-loop check 用同一個範圍」。這句話在 main 上不再成立。
  - file: `scripts/lumos:79296`(`_codeloop_disp_range`):非主線分支會覆蓋成 merge-base..sha,所以功能分支不受影響,只有 main 上分家。
  - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:276` 已有一條 REVISIT,記錄表態範圍與分級範圍用不同主線判法可能分家。本計劃又多開一個分家點,應該一併處理。

### F5 範圍 4、做法 6(題 C、P4):`carried_from` 從樣板到寫帳的路徑沒定義
引句:「樣板是從別的分支 `--carry` 來的就在紀錄記 `carried_from: <分支>`」
severity: major
blocking: 是。實作者沒有可依循的資料流,自己選的設計可能不合驗證流程,也可能被手填或手改繞過。

- **問題**:
  - 範圍 4 寫「`code-loop dispositions` 寫入時,樣板是從別的分支 `--carry` 來的就在紀錄記 `carried_from`」。
  - 但 `dispositions` 只收一個 JSON 檔路徑。樣板是 `題號 → 答案` 的字典,沒有存放分支名的位置。
  - `_cmd_codeloop_dispositions` 只收 `branch, head_sha, ts, disp_file`,也沒有分支來源參數。
  - 做法 6 只說「表態紀錄加 `carried_from`」,沒說欄位存在哪個鍵。
- **缺的定義**:欄位放頂層保留鍵還是每題一個、`_dispositions_validate` 會不會當成題號擋下、使用者手動編輯後怎麼保留、寫入時是否驗證該分支真的存在。
- **佐證**:
  - file: `scripts/lumos:86306`(`_dispositions_template`)的 `old` 來自 `_codeloop_read_dispositions(repo_root, branch)`,輸出是 `tpl[qid]` 的純字典。
  - file: `scripts/lumos:87089`(`_cmd_codeloop_dispositions`)沒有 carry 來源可讀。
- **沿用條件(題 C)**:
  - 段身分是 `sha256(rel, raw, rows, 出現序)`,材料一字不差才相同,所以不會放行沒盲判過的材料。
  - 殘餘風險:
    - 材料外被呼叫的程式改了,盲判看不到。這與同分支內沿用舊盲判的既有風險同級。
    - 盲判票帶的 `spec` 欄位要對新版本的計劃名單重驗(`_kt_bj_specs`)。計劃沒說後備票的 spec 怎麼處理,沒對上時是擋還是放。
    - 「缺票」是整段還是單格:一段有 first 沒有 arbiter 時,後備票是否補上,計劃沒寫。
- **佐證**:
  - file: `scripts/lumos:79067`(`_kt_bj_fold`)與 `79076`(`_kt_bj_read`)以 `ev.get("branch") == branch` 過濾。

### F6 範圍 3、做法 5(題 P5):段首位移不一定等於證據位移
引句:「段身分是段內容雜湊,身分相同代表段內容一字不差,段內相對位移精確」
severity: minor
blocking: 否。錯位的證據只會落成「證據樣式提醒」,不會放行錯誤表態。

- **問題**:段身分是材料範圍(`material`)內容的雜湊。`where` 的起訖是命中行加上下文(`first - _KT_SIT_CTX` 到 `last + _KT_SIT_CTX`),命中行來自 diff 的新增行。
- **具體例**:
  - 材料不變,但範圍換了(例如先前新增的一行在新範圍已不算新增),命中首行就變了。
  - 這時 `where` 的起點變化不等於程式位置的位移,照「新段首 − 舊段首」平移會落在錯行。
  - 更準確的位移是材料起點之差,但紀錄沒存舊材料起點。
- **缺的規則**:範圍 3 沒有「平移後落點不在新段就清空」。S8 只管舊範圍外的證據,沒管平移後掉出新範圍。
- **影響邊界**:
  - 位置超出範圍會被擋(`evidence … 不在段範圍`)。
  - 落在範圍內但行不對,只觸發「證據樣式提醒」,不擋。
  - 所以後果是證據指向錯行、被提醒掉,不是漏擋。
- **佐證**:
  - file: `scripts/lumos:43650-43665`(`_kt_sit_file_segments`)。
  - file: `scripts/lumos:78166-78179`(`_kt_sit_row_verdict`)。

### F7 範圍 10、S16(題 D):預設了結論,且「改成不吃」與現行設計衝突
引句:「當功能分支合過主線、主線只改了同一支程式的別處時,reread-check 應 不要求重新對照分支已對照過的守檔筆記」
severity: major
blocking: 是。S16 的 [test] 與條款先寫死,但做法 12 說要依重現結果決定,實作者會被兩邊拉扯。

- **處理方式合理**:先重現再決定,符合「先跑出紅燈才建理論」的家規。
- **問題**:S16 寫成「應不要求重新對照」,等於先認定指紋有 bug。條款與預期值表(S16 範例)又只舉「主線改 h、分支改 g」這個最容易重現不出來的形狀。
- **可能根因**:指紋用 `-U3` 取上下文,並把上下文行算進指紋。
  - 主線改的行落在分支 hunk 的前後 3 行內時,指紋會變。
  - 兩個 hunk 相距不到 6 行時還會合併成一個 hunk,指紋也變。
  - 這是設計上的取捨。
  - file: `scripts/lumos:39853-39857`(`_patch_file_changes` 說明)寫「上下文與段落標頭也要算。代價:rebase 之後這段附近的程式也變了,資安席要對最新版再看一次(誤擋方向)」。
  - file: `scripts/lumos:59669`:`_NOTE_REREAD_FP_DIFF_ARGS` 帶 `-U3`。
- **後果**:
  - S16 的「別處」若真的離得遠,現行指紋應該不變,測試會一開始就綠,條款退化成既有行為。
  - 若 h 靠近 g,就是資安席當年為了擋「同一段改動搬到另一個函式」而加的防護。照做法 10 的「改成不吃」要拿掉上下文,會放寬一個設計審 r1 資安席判過 major 的防護,也會讓所有舊指紋失效,需要升指紋版本(v3)。計劃沒提版本升級與舊紀錄相容。
- **另一個矛盾**:〈收尾順序〉把「回頭重讀」(第 2 步)排在「壓提交或 rebase」(第 3 步)之前。若指紋對主線附近的變動不穩,正好是 rebase 之後要重讀的情境。所以收尾順序的正確性依賴範圍 10 的結論,計劃沒有說明。
- **建議**:S16 改成條件式,例如「當主線改動離分支改動超過 3 行,應不要求重對照」,再另列「近鄰改動應重對照」當既有行為守住。

### F8 範圍 1、做法 1:`push-range` 實際呼叫次數比計劃寫的多
引句:「每次推分支多一次 `lumos push-range`(實測單次約 0.8 秒)」
severity: minor
blocking: 否。只影響耗時估計與一個測試字樣。

- 〈實務隱患〉〈時間〉寫「每次推分支多一次」。實際上 `pp_block_range_for` 在 `pp_touched_file` 與主迴圈各呼叫一次,每個 ref 至少兩次,約 1.6 秒起跳,多個 ref 線性增加。
  - file: `scripts/hooks/pre-push:199` 與 `520`。
- 掛鉤第 89 行有三行 `# 中斷就停:…|新分支首推起點(push-range)|…` 的列舉字樣,`t_prepush_interrupt_stops_every_gate` 會讀。做法 1 說要同步改,這一點寫對了,但 `t_prepush_newbranch_tip_on_main`(F1 提到的 S5 綁定)也要一起改,計劃沒列。

### F9 範圍 2、S5、做法 3:「四處」的範圍和 S5 的四種情形不完全對得上
引句:「只有它們的改動不讓表態與留痕過期」
severity: minor
blocking: 否。只是計數與清單的小出入。

- 範圍 2 的四處是:`cmd_lint_waive`、`reread-prepare` 結尾與 `reread-check` 擋下訊息(算一處)、表態過期、`code-loop pass` 擋下。
- S5 的四種情形是:選擇點放行、回頭重讀產項目檔、表態過期、pass 擋下。`reread-check` 擋下訊息沒有對應條款。
- 另外,「之後再改第 1–3 步的檔,第 4–6 步要重來」把第 6 步(只提交帳本)也算進「要重來」。帳本是簿記檔,改它不會讓表態過期,這句話與〈用詞〉「簿記檔」定義不一致。

### F10 範圍 2、做法 4:rebase 造成的失效不會列檔名
引句:「當表態或留痕因之後動了非簿記檔而過期時,原因 應 列出那些檔名(最多 5 支,多的寫還有幾支)」
severity: minor
blocking: 否。計劃只承諾「之後動了代碼」這條路,但容易讓人以為所有失效都會列檔名。

- 失效路徑有兩條:
  - 「記錄 sha 之後動了代碼」,有檔名。
  - 「記錄 sha 不是目標的祖先(壓過提交或 rebase)」,沒有檔名,也不在 `_codeloop_record_valid_ex` 最後一句的範圍內。
- 收尾順序的第 3 步正是壓提交或 rebase,最常觸發的就是這條路,但 S6 只驗第一條。
- 佐證:file: `scripts/lumos:78518-78524`(`_codeloop_record_valid_ex`)。

### F11 〈舊否決比對〉遺漏項
引句:「沿用它選定的 `_push_range_start`,不另起算法」
severity: minor
blocking: 否。F1 已涵蓋最嚴重的一條,這條只是補清單。

〈舊否決比對〉列了四項,但缺少:
- 舊計劃〈不做〉的「遠端舊值本機找不到」(F1)。
- Systems/pitfalls-code-loop 的 REVISIT(2026-11-13)與 `_codeloop_disp_range` 使用 `_mainline_ref` 的既有分家(F4)。

## 各節檢查

- 白話、為什麼:已讀,無 finding。
- 用詞:已讀,見 F9。
- 範圍 5(修正紀錄測試缺口):已讀,無 finding。`_FIX_CHECK_CATEGORIES` 是 tuple,加 `test-gap` 即可;`_fix_item_record` 的類別判斷、`other` 的 note 規則都對得上。
- 範圍 6(回頭重讀預設報告路徑):已讀,無 finding。`reread-record` 目前要求 `--report`,改成選填可行,模板檔不改合理。
- 範圍 7(合併側首推講理由):已讀,無 finding。`_merge_side_start` 現在對空樹或全零起點回 `(None, None)`,加一句理由不會破壞其他路徑。
- 範圍 8、9、S15、S17:已讀,無 finding。
- 〈不做〉〈依據來源〉〈回退〉:已讀,無 finding。
- 交叉引用:函式與常數都存在。`_push_range_start`、`_push_pick_base`、`_lens_default_remote`、`_drift_empty_tree`、`_codeloop_bookkeeping_code`、`_BOOKKEEPING_FILES`、`_BOOKKEEPING_DIRS`、`_kt_sit_template`、`_kt_bj_read`、`_merge_side_start` 都能對上。`_FINISH_ORDER`、`_finish_order_hint`、`_kt_sit_shift_evidence` 是新增項,計劃已說明。frontmatter 的六篇 Issues 只在凍結提交裡存在,會談目錄沒有,屬預期。

## 判定

**A 推送範圍從分岔點算:有洞。**
- 多擋成立:合過主線後重推,整條分支的已推提交會被再判。使用者要對新頂端重新做表態與留痕。
- 範圍變窄(少擋)有兩種形狀,計劃都沒承認:
  - 舊值本機找不到,從空樹縮成分岔點,或只查最後一個提交(F1)。
  - 本機 check 用上游當舊值(F3、F2)。
- 一般增量推送、沒合主線的形狀範圍不變,S2 成立。

**B 本機 check 不帶範圍的變嚴與變窄:有洞。** 逐形狀見 F3 的表。其中 F2(上游是 origin/main 時起點算錯)是正確性洞。

**C 盲判沿用:條件夠嚴,路徑沒定義。**
- 沒有讓沒盲判過的材料被放行的路,因為段身分綁材料內容。
- `carried_from` 的資料流沒定義(F5)。

**D 範圍 10 的處理:合理,但 S16 不該預設結論(F7)。** 可能根因是 `-U3` 上下文行被算進指紋,屬設計取捨。

**P1:成立,major(F1)。** 與「只會多擋」矛盾,也推翻舊計劃〈不做〉且沒列進〈舊否決比對〉。

**P2:成立,minor(F3)。** 有上游的分支,本機範圍縮成上游到 HEAD。計劃已說要用上游當舊值,但沒寫這個效果。這個縮窄與推送行為一致,但上游是 origin/main 時會出錯,見 F2。

**P3:成立,major(F4)。** 在 main 上,check 與 blind-judge 的預設範圍分家,導致死鎖。

**P4:成立,major(F5)。** 資料流沒定義。

**P5:成立,minor(F6)。** 平移後證據落在範圍內但行錯時只會被提醒,不擋。計劃缺「平移後落點不在新段就清空」。

## 固定席節點

收到的固定席節點都是計劃自己連結的節點,沒有額外附加的固定席。

- `Systems/bound-tests-gate`(有 1 條 ★INVARIANT★ 合約)與 `Systems/pitfalls-code-loop`:
  - bound-tests 的合約是 code-loop check 對綁定測試逐支真跑,不依賴範圍起點,不影響。
  - pitfalls-code-loop 的 WHY(2026-10-13,本機 main 當候選)與 REVISIT(2026-11-13)被本計劃改動,已在 F3、F4、F11 提出。

## 最嚴重 severity 與 blocking 計數

最嚴重 severity:major。blocking 共 5 條,即 F1、F2、F4、F5、F7。
