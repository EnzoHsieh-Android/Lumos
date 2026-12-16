severity: major

### F1 S12 綁的測試守不住「不改回傳碼」,改壞照綠
severity: major
blocking: no
引句:「當規格閘與 spec-trace 印出處摘要,兩支指令 應 維持沒有這段摘要時的回傳碼,算不出來時只印一行 [test:t_spec_origin_gate_rc_unchanged]」
依據: repro: 在 `/tmp` 的 `--shared` clone 上把 `cmd_spec_trace` 結尾的 `return 1 if untagged else 0` 改成「有任何暫定條款就回 1」,再跑 `python3.14 scripts/test_lumos.py -k spec_origin_gate_rc_unchanged`,接著跑 `-k spec_origin_rc_zero_stays_zero`
```
(綁在 S12 上的測試)
  ✓ S12 兩支指令的回傳碼跟沒有出處節時一樣
6 passed, 0 failed
(沒綁任何條款的測試)
  ✗ FAILED t_spec_origin_rc_zero_stays_zero(2 條斷言)
6 passed, 2 failed
```
- 輸入:spec-trace 在計劃有暫定條款時回傳碼多出一個 1。這正是 S12 要禁止的改壞。
- 為什麼綠:`t_spec_origin_gate_rc_unchanged` 的夾具裡 S2 本來就沒標測試,所以兩邊基準回傳碼都是 1。多出來的 1 被蓋掉,「有」跟「沒有」比出來一樣。
- 規格閘那邊同理:我在 `_so_gate_line` 裡「有降級值就 SystemExit(1)」,這支測試也照綠。
- 只有沒綁任何條款的 `t_spec_origin_rc_zero_stays_zero` 會紅。這支測試的 docstring 自己承認是補這個缺口。
- 後果:規格閘、綁定測試閘、`guard kill` 這類按條款綁定去跑測試的機制,看到的 S12 是綠的。「只提示不改回傳碼」這個核心承諾,只剩全套測試在守。
- 修法:S12 補綁 `[test:t_spec_origin_rc_zero_stays_zero]`。條款行允許多個 `[test:]`。
- 歸因:有證據的原有漏查。`r4-repair.patch` 對計劃只動了〈範圍〉3 與〈依據來源〉兩處,S12 那行沒動;修前修後的綁定相同。

### F2 〈出處舉證〉引的改動前路徑,會跟設計審步驟 2 的 refcheck 打架
severity: minor
blocking: no
引句:「引的檔案/行號不存在直接修真檔」
依據: repro: 在臨時 repo 放一份引用 `src/Limits.cs` 的「原本就這樣」計劃,再 `git mv src/Limits.cs src/Caps.cs`,先跑 `python3.14 scripts/lumos refcheck <計劃> --repo .`,再跑 `python3.14 scripts/lumos spec-origin demo_計劃`
```
  ✗ missing           src/Limits.cs        (rc=1)
  S3 原本就這樣 — `src/Limits.cs`「Max = 30」
把舉證改成 src/Caps.cs 之後:
  ✓ ok                src/Caps.cs
  S3 AI 補的 — 改動前沒有 src/Caps.cs 這支檔(或讀不到)
```
- 輸入:這條分支改名或刪掉了「原本就這樣」所引的那支檔。
- 結果:設計審步驟 2 要求 refcheck 排乾、「不存在直接修真檔」。照做就把路徑改成新名,spec-origin 隨即把該條降成 AI 補的。不照做,refcheck 永遠回 1。
- 手冊兩邊都沒講這個例外。計劃的〈範圍〉也沒提 refcheck。
- 歸因:有證據的原有漏查。`old_lumos` 的 refcheck 輸出相同,是新增「原本就這樣」舉證後才暴露。

### F3 計劃寫「請人用值指明」,程式實際叫人手寫
severity: minor
blocking: no
引句:「同一次有兩題撞號時,`--answer` 擋下並請人用值指明」
依據: file: `scripts/lumos:20227`
- 計劃〈用詞〉〈題號〉說兩題撞號時 `--answer` 擋下,並請人「用值」指明是哪一題。
- 程式只印「有兩題撞號,改在〈需求原話〉手寫這筆回答」。`--answer` 沒有以值指題的參數。
- 8 位 sha256 撞號實際上碰不到,所以只是文件跟程式對不上,沒有行為傷害。
- 歸因:未判定。這條文字與程式在 r4 修補前後都沒動,我沒另外跑修前版。

## 三問
- ①原本的問題修好了嗎:是。我在副本把 r4 改過的判斷逐一改壞再跑對應測試,結果全紅。
  - 已改壞的判斷:`message:`、`Is.True/False`、`Equal` 串、`BeInRange` 參數個數、CsvSource 單引號、註解原話標頭要日期、Kotest 繼承判斷、不可讀檔列入沒查。
  - 另外用手冊範例原樣建 repo 跑 `spec-origin`(含 `--answer`)與 `spec-trace`,輸出跟手冊講的一致。
- ②修補處的相鄰路徑還成立嗎:大致成立。
  - NUnit 的 `Has.Count.EqualTo`、`Does.StartWith`、`Is.EquivalentTo`、lambda 裡的 `==` 都分對預期邊與輸入邊。
  - 只有 `.Within(0.5)` 的容差 0.5 會被當成預期值列題。這是邊角值,不報。
  - 沒有檔名以 Test 或 Spec 結尾的檢查後,只有無法讀取或繼承 Kotest 的檔才列沒查。
- ③新發現在修前與修後:F1 的綁定在兩版相同,F2 的 refcheck 輸出在兩版相同,F3 的文字與程式兩版都沒動(F3 未另跑修前版)。

另外:
- `-k spec_origin_large_input` 在機器負載約 15 時單支 32.7 秒,各案例約 4 秒,離內層 20 秒門檻還有餘裕,不算易碎。
- 有找不到證據、沒報的項目:公開 repo 隱私檢查,材料裡沒有真實專案名、路徑或個資,夾具都是自編的點餐與額度例子。

## 固定席
- `Systems/lumos-cli-read.md`、`Systems/guard-kill.md`、`Systems/bound-tests-gate.md`、`Systems/測試假綠形態.md`、`Systems/design-loop.md`、`Systems/lumos-cli-lifecycle.md`(各自的 ★INVARIANT★):這份改動沒有動到它們管的行為,不受影響。
  - `bound-tests-gate`、`測試假綠形態` 與 F1 有主題上的關聯:S12 綁的測試是「改壞照綠」的案例。
  - `design-loop` 的處置閘第五步要求 `.md` 計劃且條款綁測試。S12 已綁,只是綁得弱,見 F1。
- `Systems/pitfalls-code-loop.md`、`Systems/loop-convergence-recording.md`(★RISK★):我沒找到影響,新指令不寫帳也不改帳。

最高等級:major(F1,不阻擋,補綁一個測試即可)
