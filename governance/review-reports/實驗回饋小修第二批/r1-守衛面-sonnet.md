severity: minor

## S1 最外層有非空 materials 時 `--seat` 被靜默忽略,各席材料仍不被讀
severity: minor
blocking: 否(原本就是「照舊」的行為,不是新增的錯誤;只是計劃宣稱要修的缺口在這個形狀上仍在)
引句:「最外層有非空 `materials` 時照舊用最外層、不看 `seats`」

1. 我數了卷證裡的派工單:231 份同時有最外層 `materials` 和 `seats`,而且每席都有自己的 `materials`。其中 391 席的清單比最外層窄。例:`code-新寫句子寫法提醒/r1-dispatch.json` 的「架構對齊」席只列 `r1.patch`,最外層多列一份 `manifest.json`。
2. 照計劃,這類派工單一律用最外層(各席材料的聯集),就算使用者帶了 `--seat 架構對齊`。結果是 `seat_used` 為 null,`seat` 和 `lens` 欄還是最外層的值。
3. 兩個後果:
   - 報告引了別席的材料,也會被判成「錨得進」,`out_of_scope` 少報。
   - 席沒被指派的材料會被記成 `unreported`,多報。
4. 風險是使用者以為自己已經按席檢查了,實際沒有。建議:明確帶 `--seat` 且 `seats` 裡找得到那一席時,優先用那一席的 `materials`。或者至少在 `--seat` 被忽略時印一行說明。

## S2 席名重複時,`--seat` 與完全相等比對沒有規則
severity: minor
blocking: 否(卷證 5382 個席裡找不到重複的 `seat` 值,只是計劃沒補洞)
引句:「有給 `--seat` 就用席名完全相等的那一席」

1. 輸入:`seats: [{"seat":"a","materials":["x"]},{"seat":"a","materials":["y"]}]`,帶 `--seat a`,或報告叫 `rN-a.md`。
2. 計劃只在 ③(後綴比對)寫了「最長的不只一席就算對不上」。①與②沒寫完全相等有多席時怎麼辦。
3. 照字面實作很可能取第一個命中的席,只對 `x` 判,不報錯。
4. 沒寫 `seat` 欄的席依計劃取 `auditor`。卷證裡有 408 份派工單含這種席,`auditor` 常是 `sonnet` 這類模型名,同一份裡重複的可能性高。
5. 建議在 ①②③ 統一寫成:完全相等的席不只一席也算對不上,rc2。

## S3 小改動閘的「裁判檔」維度會漏掉原封不動的工具 hook,計劃把它歸在擴散維度也不準
severity: minor
blocking: 否(威脅模型是單人、不防偽造;`_vendored_skip` 本來就用指紋把關,計劃的〈實務隱患〉也承認少看)
引句:「小改動閘擴散維度裡會被特別點名的 hook 與錨點這類檔」

1. 裁判檔在程式裡是歷史維度判的:`scripts/lumos:16705` 的 `_sc_history` 對 `scripts/hooks/` 開頭或在錨點清單裡的檔回「碰到裁判檔」。擴散維度 `_sc_diffusion` 不管它。計劃〈用詞〉寫成擴散維度,文件對不上程式。
2. 計劃讓歷史維度也吃濾過的清單。正常流程 `lumos update` 一次推上新版 `scripts/hooks/pre-push`、`pre-commit` 加 `.lumos/vendored.json`,再加一行自己的程式。
3. 結果:這些 hook 指紋對得上,被濾掉,「碰到裁判檔」不再觸發,整批判成小改動。以前這種推送一定被點名。
4. 指紋清單 `.lumos/vendored.json` 是同一次推送的終點版本記的(`scripts/lumos:36438` 讀 `end` 版)。信任的是當次提交自己帶的清單。`lumos update` 會同時覆蓋工具檔再重算指紋,所以正常操作下不會出錯。
5. 建議:〈用詞〉改成「歷史維度」。〈實務隱患〉補一句:工具 hook 被更新時裁判檔點名會消失,改由錨點核可那道把關。要保守的話,`_sc_history` 的裁判檔判斷改吃未濾的清單。

## S4 濾過之後仍有約一成派工單維持 vacuous,而且 `snapshot` 欄不被讀
severity: minor
blocking: 否(沿用原行為)
引句:「挑到的那席沒列材料才算 vacuous」

1. 卷證 1393 份派工單裡,最外層與各席都沒有 `materials` 的有 123 份(約 9%)。其中 50 份有 `snapshot` 欄,例如 `probe-boundary-remediation/r2-dispatch.json` 的 `r2-snapshot.patch`。
2. 這 123 份在計劃實作後仍輸出「沒東西可對(vacuous 豁免)」並回 rc0,跟修之前一樣。
3. 計劃〈白話〉第 2 項要解的是「看起來像通過、實際什麼都沒查」,這 9% 沒解到。
4. 建議:訊息改成「這份派工單沒有 materials 欄」,並把 `snapshot` 欄視為候選材料,或至少列入〈天花板〉。

## S5 沒列材料的派工單原本回 rc0,新規則會讓其中一部分變成無法解決的 rc2
severity: minor
blocking: 否(缺的是訊息與逃生路徑,不是判錯)
引句:「`seats` 不是陣列、元素不是物件 → rc2」

1. 計劃只要最外層沒有 `materials` 且有 `seats` 陣列,就先挑席,挑不到或元素不是物件一律 rc2。哪怕所有席都沒材料、改版前是 rc0 的 vacuous,也一樣。
2. 具體例子:
   - 卷證裡 17 席的元素是字串。
   - `probe-boundary-remediation/r2-dispatch.json` 的席只有 `id`(`correctness`、`architecture`),沒有 `seat` 或 `auditor`。報告 `r2-correctness.md` 比不到任何席名,而 `--seat correctness` 也比不到,因為席名只認 `seat`/`auditor`。
3. 這些派工單沒有任何材料可查,rc2 只是把一個不影響結果的 rc0 變成擋人。
4. 建議二選一:
   - 席名來源多認 `id`,或沒挑到席時退回 vacuous 並印提示。
   - 只有在至少一席列了 `materials` 時才因對不上而 rc2。

## 已讀,無 finding
- 第 1 項 `_vendored_skip` 的判法:
  - 只看新路徑、刪除列、改名列、舊安裝沒清單的情況,都沒有繞過方式。
  - `scripts/test_lumos.py`、`scripts/templates/android-arch-target.md` 這類專案可能自己改的檔,指紋一變就照樣掃。
  - 清單以精確檔名比對,不以目錄前綴比對。
  - 工具鏈本 repo 回空集合。
- 第 1 項的 lint-new `--worktree`(`scripts/lumos:44080`)與收工鉤子仍會把工具副本算進去。計劃〈不做〉已列出,且記載實驗沒撞過。我沒有進一步驗證。
- 第 3 項 `@Config(sdk=…)`:
  - 對照 `DefaultSdkPicker.configuredSdks`:`sdk` 空陣列走預設,`ALL_SDKS`、`NEWEST_SDK` 之類只會多跑;不支援的版本是失敗而不是跳過。
  - 兩邊都給的 `minSdk`/`maxSdk` 範圍空了會丟例外,是失敗不是跳過,仍被當候選只會多報,不會漏。
  - 會漏的是 `robolectric.properties`、`enabledSdks` 這類寫在測試檔之外的設定。〈實務隱患〉和〈天花板〉已提到,前者原本就沒被這條規則看。
  - 實作提醒:`minSdk` 要限定在 `@Config(` 的括號內、用 `\b` 比對。寫成 `.*minSdk` 會把 `@Config(sdk=[34]) fun minSdkCheck()` 誤報。
- 第 4 項 `_choice_range` 收空樹起點:
  - `scripts/lumos:79080` 起 `_choice_changed` 等下游已用 `_diff_range_ends` 與 `_EMPTY_TREE_SHA`。
  - `_choice_skip_dirs_at`(約 `scripts/lumos:79855` 之後的呼叫鏈)遇到空樹起點會「當沒設、全挑」,只會多看。
  - 放行用 `choice:<檔>:<行指紋>` 當鍵,綁指紋不綁版本,範圍不會進鍵。`--diff` 指到推送範圍外的一行,放行只對內容完全相同的行有效,推送閘不會因此少看,不是新繞法。
