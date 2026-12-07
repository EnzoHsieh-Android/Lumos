severity: major

審查範圍:整份快照,力氣放在 r3 新增段落(撤除與回頭條件、〈用詞〉消費專案的帳、範圍 0、範圍 1 測試輸入、範圍 3 `CS-53` 收窄、範圍 6 情境決策表、範圍 8)。我在 `/tmp` 底下複製程式碼與還原探針做了實驗,沒有跑 dotnet。

## 1. 範圍 8 的 67 行 `choice-kill --only` 重跑,在還原出來的探針上會變成空跑
severity: major
blocking: 是 — 照字面做,重跑 0 個壞法,卻可能把「判定與 w44 相同」當成通過;開工核對這道閘就失效。
引句:「照 w44 的 67 行用 `choice-kill --only` 在合併後的主線引擎上重跑」
- 探針 bundle 的頂端提交已經帶著 `docs/.governance-log.jsonl`,biz 那包就有 35 筆 killed 與 4 筆 survived。
- 探針還帶著 `docs/t-knowledge/Projects/*_計劃.md`,條款綁了殺掉它們的測試。
- 我用 `git clone` 還原 biz,在 `/tmp` 用假的 dotnet 跑 `choice-kill --diff 90453d8c2090..41924c7b4533 --only src/Biz/Money.cs:8`,輸出是「這次跑 0 個…已有有效處置 1 行」。
- `choice-points` 在同一份 clone 上,Money.cs 那幾行也印「殺掉 by csharp-xunit:N59_…」。
- 原因是 `_choice_kill_pick` 對 waived/killed 的行直接 `done += 1; continue`,`--only` 也不例外。
- 證據:`scripts/lumos:84924`(`_choice_kill_pick`)。
- w44 當時印的是「已有有效處置 0 行」(`evidence/w44-out/c-biz.stdout.txt` 第 35 行),所以它跑時帳一定被清空過。這一步沒有寫進計劃。
- 同一個坑也會讓範圍 5「補量一趟推送的成本」(`--max-mutants 1` 與 `30` 各一次)量不到成本。
- 計劃要補:重跑前先清掉工作樹裡的治理帳(簿記檔不算髒),或把清帳寫成步驟。

## 2. 範圍 8 要求換 `nuget.config`,但 `choice-kill` 會因工作樹不乾淨而拒跑
severity: major
blocking: 是 — 照步驟做,67 行重跑根本起不來;補救方式(提交)又會讓 `A..B` 的右端不再等於 HEAD,計劃對此沒有說明。
引句:「把提交進去的 `nuget.config`(套件來源指向已不存在的暫存區空資料夾)換成先」
- 我在 biz clone 改了 `nuget.config` 不提交,`choice-kill` 回:「擋下:工作目錄有未提交改動(簿記檔以外):nuget.config——殺傷力照 HEAD 跑,先提交再跑」。
- 證據:`scripts/lumos:88100` 一帶的 `_choice_kill_base`,它也要求範圍右端等於 HEAD。
- 殺傷力是在 HEAD 的隔離工作樹建置,所以未提交的 nuget 修正本來也進不去那份建置。
- 計劃要寫明:在 clone 裡提交這個改動,`choice-kill` 改帶 `A..<新 HEAD>`。`nuget.config` 不是 `.cs`,挑法不受影響。

## 3. 〈用詞〉「C# 消費專案的帳」描述的事件欄位位置不對
severity: minor
blocking: 否 — 照著讀帳的人會找錯欄位,但改正是一句話,不會做出壞系統。
引句:「讀各專案 `docs/.governance-log.jsonl` 裡 `row` 欄等於那一列號的 choice-kill 事件(欄位 `file`、`fp`、`row`、`label`、原因)」
- file: `scripts/lumos:18784`(`_gov_choice_counts`)與 `:46837`。
- 放行事件是 `gate:"lint-new"`,`row`、`label`、`file`、`fp` 都在巢狀的 `ck_waive` 裡。
- choice-kill 的壞法事件把 `file`、`fp` 放在 `ck` 底下,`row` 與 `reason` 才在最上層。
- `label` 只存在於放行事件,值只有 `等價|不是需求|不適用`(`_CHOICE_WAIVE_LABELS`)。
- 放行理由取自 `note[:120]`,不是欄位 `label`。
- 撤除條件與回頭條件五處都靠這段讀法,計劃要把兩種事件的位置分開寫。

## 4. 「宣告了 C#」沒有定義,而預設值會讓沒宣告的專案也像有宣告
severity: minor
blocking: 否 — 影響的是每次加總要納入哪些專案,人讀得出來,但各人解讀會不同。
引句:「找出在 `.lumos/config.json` 宣告了 C# 的消費專案;」
- file: `scripts/lumos:6523`(`_platform_decl_cfg`、`_platform_declares`)。
- 實際判法:`test_profile` 或 `platforms.*.profile` 明寫 `csharp-xunit`。
- 沒設定時 `load_platforms` 會退回 csharp-xunit,所以「看有沒有退回值」判不出來。
- 前半計劃已有這個詞〈宣告了 C# 測試平台〉,這份沒引。

## 5. 〈回退〉引「前一份計劃的 S24」,指不到明確的條款
severity: minor
blocking: 否 — 接手者查不到出處,但被引的行為本身(殺掉與放行以檔加行指紋沿用)程式碼裡確實存在。
引句:「是既定行為(前一份計劃的 S24,〈實務隱患〉資料遷移/相容那條)」
- 前半 `Projects/CSharp選擇點回指_計劃` 的條款只到 S18。
- S24 是 `Projects/改動選擇點都要有需求守住_計劃`,那一份不在 `related` 裡。
- 程式碼註解 `_choice_disposition`(`scripts/lumos:84594`)寫「(S24)」。
- 另外 `killed` 要殺掉它的測試仍被條款綁著才算有效,否則是 `stale`。〈實務隱患〉「資料遷移/相容」寫成「殺掉…照舊算數」,漏了這個條件。

## 6. 〈不做〉第二條仍引舊的撤除條件原文,r3 改寫後對不上
severity: minor
blocking: 否 — 語意沒變,只是字面搜尋找不到。
引句:「這類放行不算進撤除條件」
- 〈不做〉第二條「人怎麼處置」那一點接著引的原句是「超過一半標不適用或等價」,r3 已把範圍 1 的對應條件改寫成「放行過半…扣掉兩種」。
- 要把這句改成指向新寫法。

## 7. 條款 S5 的「逐位元組相同」基準,存放方式沒寫死
severity: minor
blocking: 否 — 實作者要自己選,但選錯的後果在 CI 就會看到,不會悄悄壞掉。
引句:「基準是前半合進主線的那個提交(`git show <那個提交>:<檔>` 取出舊版)」
- 「同一個提交更新 S5 的基準(改測試檔要簽章)」暗示基準凍結在測試檔裡。
- 但這句讀起來像測試執行時才去 `git show`。若照字面做,CI 淺層 clone 取不到那個提交,測試會失敗或沒驗到。
- 要寫明:測試內嵌雜湊或內文,不在執行時取 git 提交。

## 已核對、無 finding
- 引用的程式符號都存在:
  - `_choice_file_points`、`_cse_real_scan`、`_choice_hit`、`_choice_fp`、`_gov_choice_by_row`
  - `_CHOICE_MAX_MUTANTS`(30)、`_CHOICE_MAX_SECONDS`(1800)、`_LINT_SARIF_MAX_BYTES`
  - `_choice_kill_pick`、`_choice_pick_iter`、`_choice_disposition`、`_choice_kill_reason`、`_choice_cs_judge`
  - `dt_table`、`_choice_retired_problems`、`LUMOS_CHOICE_SINCE_CSHARP`、`LUMOS_CHOICE_SINCE`
  - `_RULEPACK_SAMPLE_RE` 在 `scripts/lumos:84537` 被重定義成含 `.cs`,計劃說法成立。
- `t_cs_choice_lang_table`、`t_cs_choice_catalog_isolated` 與兩處「47 列」字串都在。
- 測試與成本數字對得上:
  - 子集的 570/2 紅、464/1 紅、525、21。
  - 242 行挑法相同。
  - 67 行重跑、biz 39 行。
  - 固定成本約 620 秒:(767×30−1101×9)÷21≈624。
- 預期值表 S9 的 31 個「檔:行 → 列號」,對 `w44-out/b-*-picks.jsonl` 逐一比過,全部相符。
- 把六支 w44 樣本併成一支 `choice-batch2.cs`,我用 ast-grep 0.51.2 掃過:沒有 ERROR 節點,命中集合與分開掃完全相同(55 對 55)。
- `CS-53` 的接收者限定,我用自造的 5 種形狀實測:原規則 5 種全中,收窄後只剩 `r.` 與 `x.Resp.`,與計劃一致。
- 〈不做〉第二到第四條、〈舊否決比對〉第 N 列、〈用詞〉各詞、附錄 B 第 7 條、S1 到 S14 的交叉引用都存在。
- 過期句同步清單核對過:`Systems/csharp規則包` 的 WHY、〈自檢〉、〈怎麼改〉第 4 條、「分六支」,前半計劃與總路線的三處「還沒開」,README 的全形括號,型錄檔頭與說明段原句,都與現況一致。
- `REVISIT:[when-status:…][by:…]` 語法被支援。
- `retire:when-gone:…::IsRowVersion` 的字串只在 `CS-71` 規則的訊息與 context 出現,不在註解。
- 八週(2026-12-07 到 2027-02-01)日期算術正確。
- 〈實務隱患〉的 payment、external-send、prod-irreversible、self-governance 四類:各自的排除理由成立,守衛面也有逃生口與留痕。
- 其餘節(實測、〈型錄列一覽〉、〈草案 37 列去向〉、〈依據來源〉、〈舊否決比對〉、〈審計修正紀錄〉、附錄)已讀,無 finding。

最嚴重 severity:major,blocking 共 2 條。

我只複製了 `scripts/`、`configs/`、`skills/` 與 bundle clone 到 `/tmp`,實驗用的目錄已用指定的 `rm -rf` 刪掉。
