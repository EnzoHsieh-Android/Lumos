severity: minor

我讀完 L4 整包(scripts/lumos 第四段)與修補差異 L,查證了與 L4 重疊的修補(`legacy` 查表、`manual_always` 取語言名),也實跑了修前、修後兩版。**結論:沒有 major 或 blocker,只有 1 條 minor。**

## 修補與包的重疊範圍

重疊處是三項:
- `lang != "kotlin"` 改成 `not row["legacy"]`,共 5 處:`_choice_requirement_langs` 的原因字串、`_choice_requirement`、`_choice_push_scan` 的「早於生效日」提醒、`_choice_nospec_exits`、`_choice_push_fix`。
- `_unseen_choice_lines` 的語言名清單改成由 `manual_always` 衍生。
- G8 的其餘部分(嚴格 UTF-8 查表等)不在這個包。

## Finding

1. 沒生效的 C# 同時被說成「沒看」和「有看」。這是原有漏查,也符合計劃字面,所以只標 minor。
   - 歸因:有證據的原有漏查。修前、修後輸出逐字相同,不是修補造成的。
   - 引句:「labels.append(row["label"])」
   - 失敗場景:專案宣告了 C# 與 Java 平台,C# 生效日還沒到(例如預設的 2026-12-07,今天是 12-06),改了 `.cs` 與 `.java`。同一次輸出會有兩行:
     - 「…選擇點對 C# 還沒生效(生效日 2026-12-07),沒看過它們」
     - 「….java 正式碼,選擇點只看 Kotlin、C#,沒看過它們」
   - 第二行說選擇點有看 C#,第一行說沒看,兩句互相矛盾。
   - 原因:`labels.append` 發生在判斷「這個語言有沒有生效」之前。
   - 計劃範圍 7 與 S13 把第二句寫成「宣告了 C# 平台就列 C#」,所以程式符合計劃字面,問題在計劃的口徑。
   - 查證:兩版同一個探針(`_unseen_choice_lines(res, rr)`,C# 與 Kotlin 平台都宣告)輸出相同。
   - file: `scripts/lumos:89613`
severity: minor
   - blocking: 否

## 三問

① 原問題的修復效果:
- `legacy` 查表的修復:
  - claim:Kotlin-only 專案的行為不變。
  - input:Kotlin 平台的專案,依序設 `LUMOS_CHOICE_SINCE=2099-01-01`、`LUMOS_CHOICE_SINCE_CSHARP=2099-01-01`、兩個都設,各跑一次 `_choice_push_round`。
  - expected:輸出與修前逐字相同。
  - case_source:派工的 behavior-cases G8 preserve。
  - before:四組輸出分別是 `[]` 無輸出、`[]` 帶「被環境變數關掉(LUMOS_CHOICE_SINCE=2099-01-01)」、`[]` 無輸出、`[]` 帶同一句。
  - after:四組逐字相同。
  - comparison:修前、修後一致。
  - 歸因:preserve 成立。
- `legacy` 查表的 repair 面:
  - 這個旗標只改程式裡寫死的語言名字串,沒有第二個 legacy 語言可以拿來做修前翻紅的案例。
  - 修前也沒有可比的失敗,所以這一項「未判定」。
- 這個修補沒引進回歸:
  - `t_cs_choice_r1fix` 65 項全過。
  - `t_cs_choice_requirement` 28 項全過。
  - `t_cs_choice_honest_layer` 12 項全過。
  - 以上都只跑了修後版本,測試通過本身不證明問題解決。

② 修補處的正常、錯誤與相鄰呼叫路徑:
- 只宣告 Kotlin 與 Java 的專案(沒宣告 C#):
  - claim:語言名清單仍是「只看 Kotlin」。
  - 兩版輸出相同:`rr=None` 時都是「選擇點只看 Kotlin,沒看過它們」。
  - 歸因:preserve 成立。
- 宣告了 C#,並分別設 `LUMOS_CHOICE_SINCE_CSHARP=2020-01-01` 與不設:
  - 輸出都是「對 C# 還沒生效」+「只看 Kotlin、C#」,兩版一致。
  - 這是上面那條 minor 的來源,不是修補造成。
- `_choice_requirement` 沒有任何呼叫者,只剩定義(`07e65993` 與修後都一樣)。
  - 它那行的修補實際上沒有執行路徑,我只看了程式,沒用實跑驗證。
  - 這一項「未判定」。
- 混合語言的 `_choice_push_round`:
  - 我沒另外造出同時宣告 Kotlin 與 C#、且帶計劃與測試綁定的完整專案去跑,這條路徑只靠讀碼與既有測試覆蓋。
  - 這一項「未判定」。

③ 新發現在修前、修後的結果:
- 上面唯一的 minor 兩版相同。
- 我另外讀到的兩個疑點,給不出具體失敗場景,所以不列為 finding:
  - 多語言專案裡,若 ast-grep 不在且某語言的型錄表壞,原本的「表壞擋下」會變成「ast-grep 不在」的提醒。
  - `_choice_push_has_kotlin` 仍寫死 `"kotlin-junit"`,沒有改成查表。

## 鏡頭 1:pitfalls 的 4 條檔案 handle

四條都是誤報,每處都在 `with open(...)` 裡:
- `scripts/lumos:28388`,`_kill_src_read`。
- `scripts/lumos:28399`,`_kill_src_write`。
- `scripts/lumos:31071`,還原寫回。
- `scripts/lumos:83066`,`_choice_sg_rss`(讀 `/proc/<pid>/statm`)。

## 鏡頭 2:圖譜與殘留

- 固定席的各節點(guard-kill、bound-tests、lumos-cli-read 等)的合約行,這份 diff 沒有違反:
  - guard-kill 的 rc 優先序與 JSON 純度:L4 只改 `_choice_kill_main` 外層(多包一層補 rc 2)與傳進 `cmd_guard_kill` 的參數(`choice_run`、`deadline`)。choice-kill 的 rc 不屬於 guard kill 的合約,guard kill 是在 `redirect_stdout` 裡呼叫的。
  - bound-tests、lumos-cli-read、lumos-cli-lifecycle、design-loop、測試假綠形態:L4 沒碰它們宣告的行為。
- 殘留決策:`governance/residual-index.json` 在 `46bc14c54..beffb40f6` 之間沒有變動,`docs/.governance-log.jsonl` 新增 48 行但沒有任何 `residual-ask` 列(`grep -c` 為 0)。所以這次沒有新增殘留,也沒有換編號或改字重問,也沒有第二個代理是否為另一個代理的問題。

## 檢查範圍與未驗

- 已驗:
  - 修補與 L4 重疊的部分。
  - `legacy` 在 Kotlin-only 專案上的行為。
  - 200k 檔案路徑的效能:`_choice_generated_path` 加 `_unseen_choice_cell` 約 0.6 秒,沒有退化。
  - 改動前後 Kotlin 表壞訊息文字一致。
  - 推送前「被環境變數關掉」提醒在 Kotlin-only 與 Kotlin 加 C# 專案上的行為。
- 未驗:
  - 混合語言完整推送路徑沒有端到端實跑。
  - 並行子程序的 `table_bad` 補 rc 只讀碼。
  - `cmd_guard_kill` 內部(暖身與逾時算式)屬其他包,只核對了橫幅文字與 `max(b*5, floor, warm)` 的算式一致。

我已照派工詞的字面指令刪掉自己那一層暫存目錄。

最高嚴重度:minor
