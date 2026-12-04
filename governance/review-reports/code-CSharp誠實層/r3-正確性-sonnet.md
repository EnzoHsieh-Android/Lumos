severity: minor

1. `_sc_numstat` 截止時間改用 `_git_timeout` 的「已過就不呼叫 git」那一行沒有測試釘住
severity: minor
blocking: 否
引句:「left = None if deadline is None else _git_timeout(deadline)」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:143`
失敗場景:`_sc_numstat` 裡那段 `if left is not None and left <= 0: return None, "逾時"` 目前沒有任何測試直接覆蓋。我在 `scripts/test_lumos.py` 搜 `_sc_changed_files(…deadline` 與 `_sc_numstat`,0 筆。
- t_honest 的「截止時間已過」案例在 `_unseen_prep` 開頭的 `_git_timeout(deadline) <= 0` 就先回,走不到這裡。
- 刪掉 `_sc_numstat` 那兩行,git 會多跑一次再靠負的 timeout 被殺並回「逾時」,結果仍是 `(None, "逾時")`,90 條 honest 測試照綠(此為推演,沒有實際改壞後重跑)。
- 被改壞的只有計劃寫的「剩下 ≤0 就不呼叫」,實際輸出不會錯。
歸因:有證據的原有漏查。這個函式上輪的測試也沒有直接測過它,修補只是換了算秒數的來源。
查證命令:對修後版本直呼 `m._sc_changed_files(repo, "HEAD~1..HEAD", None, deadline=time.monotonic()-1)`,回 `(None, '逾時')`,git 呼叫 0 次。修前版本我沒另外跑;兩版對「已過」的算法等價(都是 `deadline - monotonic` 小於等於 0)。

2. `_tg_rb_entry` 改讀 `_TG_SRC_EXTS` 後,錯誤訊息與文件字串仍寫死「.kt 或 .java」
severity: minor
blocking: 否
引句:「return f"內嵌的測試檔路徑 {_out_clean(tpath, 200)} 不合法(要 repo 相對的 .kt 或 .java)」」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:58062`
失敗場景:有人日後把 `_TG_SRC_EXTS` 加上 `.cs`,按計劃寫的流程做出 C# 比對。這時 `FooTests.cs` 以外的非法路徑(含 `..`、反斜線)被拒時,訊息仍說「要 .kt 或 .java」,與常數不一致。
- 文件字串 58053 行也寫「只收 repo 相對的 .kt/.java」,同樣沒跟著常數走。
- 不影響現在的行為,只是讓「常數是單一來源」這個修補目標在文字上沒做完。
歸因:未判定。修補只改判斷式、沒動訊息,沒有修前後的失敗案例可對照。

已驗主張與證據:
- 跑 `python3.14 scripts/test_lumos.py -k honest`,90 passed、0 failed,含 `t_honest_unseen_step_edges` 六個案例、`t_honest_test_guard_unseen_list_capped`、`t_honest_tg_rb_entry_reads_src_exts`。
- 靜態對照這幾個改壞,對應案例都會翻紅,但我沒有實際改壞後重跑。
  - 上限判斷 `>` 改 `>=`、切片 `fs[:20]` 改 `[:21]`:剛好 20 支與 25 支兩個案例會紅。
  - 刪掉 `if on_ml: return None`:範圍變 None,`ends` 為 None,走到「git 讀不到」,案例⑤的「算不出來」斷言會紅。
  - `_unseen_prep`、`_unseen_files` 的截止時間路徑:`deadline=None` 時 `_git_timeout` 回 20,不會誤判逾時;`_sc_numstat` 對 `None` 仍保持不設逾時,既有兩個呼叫端不變。
  - `_TG_SRC_EXTS` 是 tuple,`endswith(tuple)` 成立。

問一:原問題的修復效果有何行為證據?
- 放行小結那格新增的六個案例與 `_git_timeout`、`disarm_unseen`、`_unseen_choice_lines` 的改動,在修後版本 90 條全綠。
- 缺修前證據:沒有在修前版本跑同一批案例,所以「測試能抓到修前的錯」這件事標未判定。

問二:修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?
- 成立。逐條走過的路徑如下。
  - 不帶範圍且 merge-base 等於 HEAD:`kg.disarm_unseen()` 後 `on_ok=None`,`fin` 不呼叫掛勾,不印。
  - 頂端已在主線且帶範圍:`_codeloop_disp_range` 回 `(True, None)`,`_codeloop_unseen_step` 回 None,不印也不誤印「算不出來」。
  - 取不到 HEAD:印「取不到 HEAD」。這是計劃寫明的算不出來路徑,不算誤印。
  - 新分支首推換不到起點:非主線分支用 merge-base 重算範圍,不受零起點影響。只有主線本身且起點仍是 40 個 0 時,才印「git 讀不到」,與計劃一致。
  - merge-base 算不出:`_fin` 放行,掛勾照跑。
  - pitfalls 失敗:`_fin(pf_fail)` 放行,掛勾照跑。
  - 只跑兩道:掛勾沒設,不算。
  - 擋下:`fin` 不叫掛勾。
- 一個我認為不算缺陷、但與計劃用語不完全相同的點:推主線本身且帶明確範圍時,`_codeloop_disp_range` 回原範圍,所以會印那段推送範圍的提醒。計劃把「推主線本身」寫進不印的放行早退,但實際不印的只有不帶範圍的那條。這屬合理行為,只是用語可更精確,我不列為發現。

問三:新發現的同一案例在修前、修後各是什麼結果?
- 兩條 minor 都不是修補造成的新行為。第 1 條在修前同樣沒有覆蓋,第 2 條的訊息在修前也寫死。
- 兩條都沒有「修前綠、修後紅」的證據。

未驗範圍:
- 沒有實際改壞後重跑的變異驗證。
- 沒有跑 `lint-new` 與完整測試。
- 沒有查 r3-snapshot.patch 其他段落。
- 圖譜鏡頭的 lens-r3.txt 沒讀。派工詞說鏡頭計算超時、不用自己補算,所以固定席節點逐條判定留空。

總結:最高 minor,共 2 條,blocking 0 條
