severity: minor

這包被改的既有測試大致是照新行為更新預期,沒有把仍該守的斷言改鬆。改壞主程式的實驗幾乎都翻紅,只有一個例外(cj1),那個行為由別包的測試接手。

## 逐 hunk 判讀

- **鍵格式的機械改動**:`mg.plats`、`mg.survived`、`mg.isolated`、`mg.kinds`、`"plats"` 集合、`on_swap`、`_KillPrep` 的 compile 與 cov 集合,全部改成 `(平台名, None)`。這些是跟著新鍵更新預期。預期值是字面常數,不是從被測函式算出來的。
- **「永遠為真」的斷言**:計劃點名的兩處都補了正向對照,而且對照真的成立。
  - `t_choice_kill_merge_isolate_solo` 加了第三個壞法,斷言改成 `mg.survived.get(("kotlin-junit", None)) == {"g3"}`。
  - `t_cs_choice_method_segment` 把 android 改成 `compile_check: True` 加 Gradle 指令,斷言成 `("android", None) in got and ("api", None) not in got`。
- **`t_guard_kill_module_cmd` 三條翻案**:都是斷言新行為,不是刪斷言。
  - 臨時配方改用模組指令跑,結果列帶 `module == "core/money"`。
  - 表有錯時,選擇點借引擎跑的臨時配方記一列錯誤,不量基準、不開隔離樹,並用 `opened == []` 驗證。
- **`t_platform_cmd_key` 刪掉空窗期提示整組**:被刪的斷言測的是已移除的 `_situation_rule_module_gap` 和 `module_gap=`。`t_situation_rule_module_cmd` 第 215150 行檢查三個名字在主程式原文都出現 0 次,接手了這一塊。
- **`t_choice_kill_weak_evidence`**:新增「標記清單是空 → 走預設標記、不丟例外、沒有 module 鍵」的案例。我把預設標記的 `module` 拿掉,這條會紅。
- **輔助函式**:
  - `_ckm_ready_ctx` 用 `d.setdefault("gkey", (d["plat"], d["module"]))`。預設值剛好等於預期,但主程式若改讀 `c.plat` 當鍵,斷言仍會紅(M2 已驗)。
  - `_mcx_` 假 gradlew 會檢查模組資料夾有沒有 `build.gradle.kts`,沒有就印 Project not found 並回 rc 1。它也會模擬沒有測試時的 No tests found,輸出形狀接近真 Gradle。
  - `_mcc_try` 吞例外時會記一條失敗的 check,不會讓測試照綠。
  - `counting(p, **kw)` 這類替身把 `**kw` 轉給原函式,沒有吞掉參數。

## cj1 預設標記與空清單案例只守「沒有 module」

severity: minor
blocking: 否
依據: repro: 在複本把 `_KillHooks.flush` 的 `**({"module": mk["module"]} if mk["module"] is not None else {})})` 改成 `})`,跑 `-k t_choice_kill_weak_evidence`
```
8 passed, 0 failed
```
引句:「hk = m._KillHooks(m._CHOICE_STOP_ON, rows.append, None, [res], [{"ws": False, "flaky": flaky, "module": None}], False)」

這一包裡 `t_choice_kill_weak_evidence` 的所有 `flush` 案例,標記的 `module` 都是 `None`。flush 永遠不帶 `module`,這支測試照樣全綠。這支測試沒有任何「`module` 不是 None 時,列上帶得到 module」的案例,所以它對「交列時蓋上當前組的 module」這個行為沒有抓錯能力。同樣的改壞在 `t_choice_kill_module_state` 會紅(82 通過、1 失敗),所以行為整體仍有守住,只是不在這一包。

## cj2 `t_platform_cmd_key` 的 docstring 還描述被刪掉的行為

severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:213198`(函式開頭;`t_platform_cmd_key` 的 docstring)
引句:「平台指令鎖得到單支時,多講空窗期提示、下一步建議不叫人改 run_cmd,其餘情形訊息逐字不變;殺傷力驗證這一側一個欄位都不加。」

這句話在 diff 裡是 context 行,沒被改。空窗期提示整組斷言已刪,「殺傷力驗證這一側一個欄位都不加」現在也與「結果列帶 module」相反。docstring 沒跟著改,下一個讀者會以為這支測試仍守這兩件事。這是文字殘留,不影響抓錯。

## 改壞實驗(都在複本上做,repo 沒動)

| 編號 | 改了什麼 | 結果 |
|---|---|---|
| M1 | `mg.survived.setdefault(c.gkey[0], …)`(用回平台名當鍵) | `t_choice_kill_merge_isolate_solo` 紅 1 條,`t_choice_kill_merge_no_lane_chunk` 紅 1 條 |
| M2 | `_kill_merge_off` 寫 `mg.plats[plat[0]]` | `t_choice_kill_merge_need_counts_uncached` 紅 5 條,`t_choice_kill_merge_off_reasons` 紅 17 條 |
| M3 | `flush` 永遠不帶 `module` | `t_choice_kill_weak_evidence` 照綠 8/8(即 cj1);`t_choice_kill_module_state` 紅 1 條 |
| M4 | 預設標記 `{"ws","flaky"}` 少 `module` | `t_choice_kill_weak_evidence` 紅 1 條(新增的空清單案例抓到) |
| M5 | `_choice_kill_compile_plats` 不看 `compile_check` | `t_cs_choice_method_segment` 紅 1 條 |
| M6 | `_choice_kill_compile_plats` 回平台名字串 | `t_cs_choice_method_segment` 紅 1 條 |
| M7 | `flush` 取 `marks[0]` 不取 `marks[-1]` | 因 zsh 萬用字元問題與背景執行,結果沒取得;我沒再補跑,不列結論 |

總結:共 2 條,blocking 0 條,max severity minor。

我已刪除自己的臨時目錄 `/tmp/lumos-seat-work/code-選擇點與人裁依模組換指令/測試甲-sonnet`。
