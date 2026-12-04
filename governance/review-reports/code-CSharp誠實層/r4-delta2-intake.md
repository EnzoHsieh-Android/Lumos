# 推送前全套紅後的修補補看(2026-12-04,不記帳的補充紀錄)

起因:代碼審通過後推功能分支,推送前全套只紅 `t_slim_gen`(公開精簡版產物有懸空名稱 `_fin`、`_norm`)。乾淨主線 430c319ee 同一支測試綠,所以是本分支造成。

根因:`_CodeloopKg.arm_unseen` 在類別方法裡直接寫了 `_codeloop_guard_verdict` 與 `_codeloop_unseen_step`。`scripts/slim-gen.py` 把每個類別的內容都當起點保留(root ②),於是推送判定整串被拉進精簡版:產物從主線的 43438 行變成 53748 行,其中 `_codeloop_guard_verdict` 的 `_fin = kg.fin`、`_impact_mark_about` 的 `_norm = _posix_norm` 是區域別名,被測試判成懸空。

修法:`arm_unseen(self, step)` 只收不帶參數的可呼叫物;`_codeloop_guard_verdict` 在 `if not mech_only:` 時組好 lambda(閉包在收尾當下讀 `diff_range`)傳進去。產物回到 43507 行。

變異:
- `if not mech_only` 改 `if True`:`-k honest` 1 紅,殺掉。
- 掛勾改讀換起點之前的 `raw_range`:修改當下 `-k honest` 全綠(存活;舊寫法 `lambda: diff_range` 同樣沒有案例)。補 `t_honest_unseen_new_branch_zero_start`(起點全零、找不到主線,沒看提醒要列出改到的 .cs)後,同一變異翻紅,殺掉。

補看:材料 `r4-delta2.patch`(164 行,064536c77 → 70ed1f35c;sha256 a9b1dbd2579e22855fd78905179cd66bcc0c10abecf0dd05541d6aa3581d4dc9),派一位沒參與過本迴圈的通才,報告 `r4-delta2-通才-sonnet.md`:clean、0 條。席位另以自己的變異確認新測試在舊寫法上翻紅、精簡版不再含推送判定。

圖譜:推送判定筆記加一條 PITFALL(常駐類別方法寫判定函式名會拉大精簡版);計劃預期值表補一列、審計修正紀錄補一行。
