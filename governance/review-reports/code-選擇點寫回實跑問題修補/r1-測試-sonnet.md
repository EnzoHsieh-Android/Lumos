severity: major

我共實跑 27 個改壞,其中 11 個測試照綠;排除等價改壞(M21)後,有 3 個指向驗收條款本身,列為 major。實驗在複本 `/tmp/lumos-seat-work/code-選擇點寫回實跑問題修補/測試-sonnet`,每次只給一個 `-k`,複本已刪。基線(未改壞)時九支新測試中我只實跑了 `t_situation_rule_rank`,結果全綠;其餘八支沒單獨跑基線,只在改壞實驗裡看到它們多數案例是綠的。

## 改壞實驗表

| # | 改壞(scripts/lumos) | 測試 | 結果 |
|---|---|---|---|
| M1 | 排序拿掉 NFKC | `t_situation_rule_rank` | 紅 |
| M2 | 同分第二鍵(條款號)改成 0 | `t_situation_rule_rank` | 紅 |
| M3 | `_SR_CAND_FULL` 5 改 6 | `t_situation_rule_parent_ranked_list` | 紅 |
| M4 | `_SR_CAND_IDS` 30 改 31 | `t_situation_rule_parent_ranked_list` | 紅 |
| M5 | `more > 0` 改 `more >= 0` | `t_situation_rule_parent_ranked_list` | 綠 |
| M6 | `_situation_rule_src_same` 拿掉 `hs != head` | `t_situation_rule_parent_reach_tests_changed` | 紅(⑧) |
| M7 | 物件編號比較改成 `bool(a) and bool(b)` | 同上 | 紅(④) |
| M8 | 拿掉 `new_sha` 比對 | 同上 | 紅(⑤) |
| M9 | 拿掉 `_FULL_SHA_RE.match(hs)` | 同上 | 綠 |
| M10 | stale 時唯一候選也自動帶 | 同上 | 紅 |
| M11 | scope 自動帶時不記 `parent_cands` | `t_situation_rule_point_parent_csharp` | 綠 |
| M12 | `cmd_gov` 統計拿掉 `parent_cands` | `t_gov_situation_field_types` | 綠 |
| M13 | `_short_note` 拿掉 `cb.tripped` | `t_choice_cov_partial_resume` | 綠 |
| M14 | `keep` 的 `any` 改 `all` | 同上 | 綠 |
| M15 | `_choice_cov_partial` 的 `>` 改 `>=` | `t_kill_measure_singles_partial` | 綠 |
| M16 | 第二道收手拿掉 `not go_on()` | 同上 | 紅(③) |
| M17 | 第一道收手拿掉 `not go_on()` | 同上 | 紅(①) |
| M18 | `_situation_rule_tops` 拿掉合格檢查 | `t_situation_rule_parent_no_source_blocks` | 紅 |
| M19 | `measured` 判斷反向 | 同上 | 紅 |
| M20 | stale 的 none 訊息拿掉註明 | `t_situation_rule_parent_reach_tests_changed` | 紅 |
| M21 | choice-points 提醒只比 `at_sha` 字串、不解析成完整編號 | `t_choice_points_other_rev_hint` | 綠 |
| M22 | `_situation_rule_point_parent` 的 `try/except` 失效 | `t_situation_rule_parent_no_source_blocks` | 綠 |
| M23 | `_situation_rule_cand_list` 的排序失敗 fallback 失效 | `t_situation_rule_parent_ranked_list` | 綠 |
| M24 | Dice 改成 `len(want&got)/len(want)` | `t_situation_rule_rank` | 綠 |
| M25 | C# 清單不排序 | `t_situation_rule_parent_ranked_list_csharp` | 紅 |
| M26 | `_situation_rule_tops` 不排除 duplicate/shadowed | `t_situation_rule_parent_no_source_blocks` | 綠 |
| M27 | `src_same` 出例外時回真 | `t_situation_rule_parent_reach_tests_changed` | 綠 |

M21 的 `at_sha` 多半已是完整編號,應是等價改壞,不列為 finding。

### t1 `_situation_rule_src_same` 的例外保護沒有測試,改成 fail-open 照綠
severity: major
blocking: 是
引句:「候選只是幫人少找一步:算不出來就當成變了、照舊指去重量」
位置:測試包 `t_situation_rule_parent_reach_tests_changed`。程式在 `scripts/lumos:94625` 的 `_situation_rule_src_same`。
場景:程式註明「讀 git 出錯或例外 → 假」。M27 把 `except Exception: return False` 改成 `return True`,測試 12 案全綠(`12 passed, 0 failed`)。出錯時改成回真,是把一條沒把握的回指當成程式沒變、列出過期候選,這正是修補要擋的錯。測試的 ⑥⑦⑧ 只造「欄位不齊」,沒造讀 git 出錯(例如 `head_sha` 是完整格式但 repo 不認得)。
建議補的斷言:加一案,`head_sha` 寫成 40 位但不存在的提交編號(如 `"a"*40`),期望離開碼 2、訊息含 `--reach-only`、不含「守的測試變動之前量的」。
file: `scripts/lumos:94625`

### t2 `_situation_rule_tops` 的 duplicate/shadowed 過濾沒有案例
severity: major
blocking: 是
引句:「照相似度列出這份計劃的頂層條款而且不列表格列形式的條款」
位置:測試包 `t_situation_rule_parent_no_source_blocks`。M26 在 `_situation_rule_tops` 拿掉 `duplicate`/`shadowed` 排除,九案全綠。
場景:S5 與其程式 docstring 要求「不是重複定義、沒被遮住」才列,否則帶 `--parent` 插不進去。測試夾具只有正常條款與表格列,沒有重複編號或被遮住的條款。使用者會被列出一條選了卻寫不進去的父條款。
建議補的斷言:夾具加一條重複定義的 `[S1]`,斷言清單裡 `S1` 只出現一次,或不出現在被遮住那條。
file: `scripts/lumos:94732`

### t3 `keep` 的 `any` 與「至少一支算得出快取路徑」沒有混合案例
severity: major
blocking: 是
引句:「⑤每一支都算不出快取路徑 → 不傳 partial、不說會接著量」
位置:測試包 `t_choice_cov_partial_resume`。M14 把 `any` 改成 `all`,六案全綠。
場景:S8 條款寫「至少一支算得出快取路徑時」才傳 `partial`。⑤ 全部算不出、① 全部算得出,兩端都不能分辨 `any` 與 `all`。改成 `all` 後,只要有一支算不出就不續量,「量不完繼續量」這個修補在真實專案(部分測試名算不出簽章)會失效,而測試照綠。
建議補的斷言:加一案,`blob_of` 只給部分測試簽章,期望 `partial` 可呼叫且有「再跑一次會接著量」。

### t4 `parent_cands` 在 scope 自動帶與 gov 統計兩處沒有斷言
severity: minor
blocking: 否
引句:「事件多記 parent_cands。判準來源:計劃預期值表 S1 十案」
位置:M11 把 C# scope 單一候選自動帶時的 `parent_cands` 拿掉,`t_situation_rule_point_parent_csharp` 全綠。M12 把 `cmd_gov` 統計的 `parent_cands` 拿掉,`t_gov_situation_field_types` 全綠,因為它只測欄位型別,不讀統計輸出。
建議補的斷言:C# 自動帶案加 `e.get("parent_cands") == "ok"`;gov 統計加一案讀出 `parent_cands`。

### t5 排序測試只驗順序,不驗 Dice 公式
severity: minor
blocking: 否
引句:「分數是設計審時用 _rank_tokenize 離線實算的:0.65、0.48、0」
位置:`t_situation_rule_rank`。M24 把 Dice 換成 `|交集|/|條款文字片段|`,五案全綠。
場景:測試只比較順序,沒有任何斷言檢查 0.65/0.48 這幾個分數。但 `t_situation_rule_point_parent_csharp` 的 S5/S2 案例寫了 0.303 與 0.194,也只是註解。公式被換掉,順序碰巧不變就看不出。
建議補的斷言:對 `_situation_rule_rank` 內部分數加一個可讀出的輔助,斷言三條分數約為 0.65、0.48、0。

### t6 `_short_note` 的 `cb.tripped` 與 `if not left` 沒有案例
severity: minor
blocking: 否
引句:「⑥基準記 3 支而覆蓋資料 0 支 → 講沒有留下可以沿用的覆蓋資料、不說會接著量」
位置:`t_choice_cov_partial_resume`。M13 拿掉 `or cb.tripped`,六案全綠;測試的假物件固定 `tripped=False`。`if not left: return` 也因為假函式永遠回 False 且 `left>=2` 而沒被打到。
建議補的斷言:加一案 `cb.tripped=True` 且 `kept>0`,期望含「沒有留下可以沿用的覆蓋資料」。

### t7 `_choice_cov_partial` 邊界(恰好等於一半)沒有案例
severity: minor
blocking: 否
引句:「比例在測試裡固定成 0.5(常數日後調整不讓這支翻紅)」
位置:`t_kill_measure_singles_partial`。M15 把 `>` 改成 `>=`,五案全綠,因為五案的剩餘值都不剛好等於門檻。
建議補的斷言:一案設計成量完後剩餘恰好等於起始的一半,期望收手。

### t8 其他防呆分支沒有任何斷言
severity: minor
blocking: 否
引句:「候選只是幫人少找一步:算不出來照實講、請人指定,不讓寫回整個崩」
位置:M22(`_situation_rule_point_parent` 的 `except Exception` 失效)與 M23(`_situation_rule_cand_list` 的排序失敗 fallback 失效),對應測試都照綠。M5 的 `…另 M 條` 邊界(`more>=0`)也綠:測試只用 7 條與 37 條,沒有「剛好 30 條」的案例,改壞後會多印「…另 0 條」。M9 拿掉 `_FULL_SHA_RE` 也綠。
建議補的斷言:餵一個會丟例外的候選函式,期望訊息含「候選算不出來」並擋下;加剛好第 35 條候選一案,期望不含「…另」。

### t9 測試衛生
severity: minor
blocking: 否
引句:「m._KillCovBase.start = classmethod(lambda cls, prep, c_, ns, pkgs: cb)」
位置:`t_choice_cov_partial_resume`。`orig_start` 取自 `m._KillCovBase.start`,取到的是綁定到類別上的方法;`finally` 用它還原後,類別屬性變成綁定方法而不是原本的 `classmethod`。我沒有為此單獨造出會壞的情境,所以只列為衛生問題。這個模組是整支測試共用的單例(`_load_lumos_inproc` 的快取),建議用 `m._KillCovBase.__dict__["start"]` 取原物件還原。臨時目錄與 `_kill_run`、`_CHOICE_COV_PARTIAL_FRAC` 等替換都有在 `finally` 還原或清除。
file: `scripts/test_lumos.py:277`

## 沒找到問題的部分
- 沒有靠真實時鐘、機器速度或外部工具而不穩的地方。`t_choice_cov_partial_resume` 的 deadline 餘裕遠大於需求,`t_choice_points_other_rev_hint` 用假的 ast-grep。
- 三支被改期望的既有測試仍守住原本的檢查,新增了「計劃與帳不動」的比對。
- S1 ①②③⑤⑧、S3、S4、S5 ①②⑤、S6、S7 的主要改壞都翻紅,覆蓋面大致到位。

共 9 條,major 3 條。
