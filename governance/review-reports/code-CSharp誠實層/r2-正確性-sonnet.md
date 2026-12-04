severity: major

**1. `on_ml` 早退(分支頂端已在主線、帶明確範圍)沒有任何測試釘住,拿掉後照綠**
severity: major
blocking: 是
引句:「on_ml, rng = _codeloop_disp_range(repo_root, marker_branch, marker_sha, diff_range)」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:86604`(`if on_ml: return None`)、`/Users/enzo/harness/lumos-csharp-port/scripts/test_lumos.py:160610`(t_honest_unseen_step_edges)
失敗場景:feat 分支頂端已在主線上,hook 帶範圍 `<起點>..<頂端>` 推送。`_codeloop_disp_range` 回 `(True, None)`。現行碼在 `if on_ml: return None` 直接回 None,所以不印提醒行也不印「算不出來」。
- 拿掉這兩行後,`rng` 是 None,`ends` 是 None,走到 `{"cells": {}, "error": "git 讀不到"}`。放行小結會誤印「提醒:沒看的檔算不出來(git 讀不到)」。這正是修補宣稱要擋的誤印。
- 我在暫存 repo(宣告 csharp-xunit、feat 頂端等於 main)跑了這個改壞。原版得到 `last_unseen=None`,改壞版得到 `{'cells': {}, 'error': 'git 讀不到'}`。
- 改壞版跑 `-k t_honest`:70 條裡 67 條過。3 條紅的是 choice-points 的 S1 案例,那是我複製 scripts 到暫存目錄、缺型錄造成的環境問題。我在未改壞的複本上跑 `-k t_honest_choice_points` 也同樣紅 3 條,所以不是這個改壞造成的。步驟測試(`t_honest_unseen_step_edges`、`t_honest_code_loop_ok_names_unseen`)全綠。
- 該測試的 ① 只走 `diff_range=None` 加 `kg.on_ok = None` 那條路,不走 on_ml。這是被保護的必要行為(S3「沒有本分支自己的改動時不算」)。
- 最小重現:在 `_codeloop_unseen_step` 刪掉 `if on_ml:` 兩行,用 `branch="feat"`、`diff_range="<起點>..<頂端>"` 呼叫 `_codeloop_guard_verdict`,看 `last_unseen`。
歸因:有證據的原有漏查。51c9ab21 與 dc25635b 的 on_ml 早退一字不差,兩版測試都沒有 on_ml 案例。修補新增的 edges 測試沒補這條路。r1 版我沒有逐行跑改壞,只比對了碼與測試文字。

**2. 剛好等於上限(20 支)沒有測試,`>` 改成 `>=` 照綠**
severity: minor
blocking: 否
引句:「more = [f"  另 {len(fs) - _UNSEEN_LIST_MAX} 支"] if len(fs) > _UNSEEN_LIST_MAX else []」
佐證 file: `/Users/enzo/harness/lumos-csharp-port/scripts/test_lumos.py:160476`(只用 `n = cap + 5`)
失敗場景:正好 20 支時,現行碼不印「另」行。改成 `>=` 後會印出「  另 0 支」。測試只驗 25 支,抓不到。`cap` 是讀常數,也不釘 20 這個值。這是推理,我沒有實跑這個改壞。
歸因:有證據的修復回歸不成立;這是修補新增測試的覆蓋缺口,歸為未判定。

**三問**
- ①原問題的修復效果:`-k t_honest` 修後 70/70 過。
  - 共用材料只算一次:`preps == [1]`,我讀碼確認 `memo["prep"]` 只建一次。
  - 清單上限:`_unseen_guard_lines` 對 25 支只列 20 支加「另 5 支」,`--json` 全列。
  - 沒有本分支改動:`diff_range=None` 加 merge-base 等於 HEAD 那條路成立。
  - 副檔名常數:改成「已認得」的宣告,`_TG_SRC_EXTS` 也被 `_tg_rb_entry` 讀到。
  - 範圍沒驗到:正好 20 支、帶範圍的頂端在主線(發現 1)。
- ②修補處的路徑:
  - 主線本身:帶全零起點與正常範圍都走得通。我實測在 main 上推,全零被換成空樹,回報 `cells` 三格,沒有誤印。
  - feat 頂端在主線:原碼回 None,正確。
  - 沒有 merge-base 且 diff_range 為 None:印「git 讀不到」,屬真算不出來,可接受。
  - mech_only:不設掛勾。
  - 逾時:`deadline` 已過就在 prep 進門回「逾時」,不呼叫 git。
  - 錯誤快取:prep 失敗時三格共用同一個 error。
  - NFC:`_nodehome_list` 與 `_sc_changed_files` 都做 NFC,沒有路徑對不上。
- ③新發現同一案例的修前/修後:發現 1 的 on_ml 早退在修前修後行為相同,都是原碼 None、改壞版「git 讀不到」。發現 2 沒有修前對照。

**未驗範圍**:
- 主線上 force-push、起點在本機找不到、且頂端落後遠端主線的組合,我沒能在暫存 repo 重現。
- pre-push 掛鉤實際呼叫帶不帶範圍,我沒看。
- 沒有跑全套,只跑 `-k t_honest`。

總結:最高 major,共 2 條,blocking 1 條
