---
type: issue
status: done
created: 2026-12-05
updated: 2026-12-06
aliases: []
about_code:
  - scripts/lumos
tags:
  - type/issue
  - status/done
  - scope/guards-gates
summary: |-
  FLAG:TECHNICAL
  PITFALL:完全沒有遠端、也沒有主線可比的 repo,本機不帶範圍的 code-loop check 從空樹算整個歷史,在本 repo 那種形狀量到約 60 秒並擋下 [出處:2026-12-05 代碼審收尾順序代碼審第 3 輪資源席,r1 正3、r2 源2、第 3 輪 正2 源1 通1 同條放行] [根因:_codeloop_default_range 沿用 _push_range_start,找不到主線時走 _push_no_mainline;遠端舊值為全零時起點是空樹,跟第一次推送同口徑] [repro:建一個沒有任何 remote 的 repo、分支上有多個提交,在該分支跑 lumos code-loop check(不帶 --diff),看 rc 與耗時;資源席量到本 repo 形狀約 60 秒,我沒重量] [人裁:要不要對完全沒有遠端的 repo 改回放行,見〈什麼條件算修好〉]
---
# 無遠端repo本機check從空樹算

## 症狀

收尾順序修補(Projects/代碼審收尾順序_計劃 範圍 1)讓本機 `code-loop check` 的預設起點跟推送閘同一支 `_push_range_start`。於是沒有任何主線可比(沒有 origin、本機只有 main 或只有 develop)的 repo,本機 check 從空樹算,範圍是整個歷史。第 3 輪資源席量到:在本 repo 那種形狀,約 60 秒並被擋下,要人表態。

卷證(r1 正3、r2 源2、第 3 輪 正2 源1 通1)一律放行,理由:方向是變嚴、跟「第一次推送時推送閘從空樹算」同一口徑,計劃〈實務隱患〉明寫「在 main 上、遠端沒有 main 或沒有遠端:改後從空樹算、照擋」;已寫進兩份手冊。延後的是「要不要對完全沒有遠端的 repo 改回放行」這個取捨,交使用者裁。

## 根因

已對照程式確認:`_codeloop_default_range` 在 HEAD 是分支時取 `_codeloop_local_push_old` 的舊值、再問 `_push_range_start`;`_push_range_start` 找不到主線時由 `_push_no_mainline` 收,該函式 docstring 與程式寫明「全 0 從空樹算」。`start == _EMPTY_TREE_SHA` 時換成這個 repo 的空樹(SHA-256 也對)。
沒確認:約 60 秒是資源席的單次量測,我沒重量;不知道完全沒有遠端的 repo 實務上有多常見(自用 lumos 工具鏈單人情境下我只能推測偏少)。

## 現在怎麼繞

帶範圍跑:`lumos code-loop check --diff <起點>..HEAD`,起點自選(例如根提交之後的某個提交)。或先設一個遠端、或讓本機有一條主線可比。

## 什麼條件算修好

**要人裁**,兩個選項:
- **維持(現況)**:完全沒有遠端的 repo 本機 check 從空樹算、照擋。好處:跟第一次推送同口徑,不會在本機放行、到推送時才被擋(本機看到的就是推送會看到的);也沒有「沒遠端就免審」的洞。代價:大歷史 repo 本機 check 可能要約 60 秒、整段歷史都要表態,對從未推送過的純本機 repo 很重。
- **改回放行**:沒有遠端時本機 check 放行(像「判不了」那條出口)。好處:本機不卡。代價:本機與推送兩邊口徑分家,等於讓「完全沒遠端」那一類在本機看不到會被擋的東西,第一次推送才爆;要改 `_codeloop_default_range`,動到計劃範圍 1 的說法,回設計審。
修好的條件:人裁定其一並寫成決策(`lumos decision-add`);若選改回放行,補「無遠端 repo 本機 check 放行」與「有遠端時照舊」兩個案例,並同步兩份手冊;若選維持,把這篇改成 wontfix 並在手冊寫明量測數字與帶範圍的繞法。

## 進度

- 2026-12-06 使用者裁定,原話「直接放行」:選「改回放行」。設計寫進 [[Projects/代碼審收尾順序_計劃]] 2026-12-06 修訂(範圍 1 最後一條、做法 15、條款 S21–S23、決策 d1):「完全沒有遠端」= `git remote` 一個遠端都列不出來,而且預設起點會算成空樹才放行;有遠端但沒主線照舊從空樹算(不選的理由在計劃做法 15)。推送閘不改。共用同一支預設範圍的盲判樣板、盲判寫入、situation-rule 與 `code-loop pass` 的兩道跟著同一個出口——這是計劃對原話的解讀(原話只講 check),寫在計劃範圍 1,交使用者核(條款 S21–S23、S27、S28)。照計劃條款實作完後結案。

## 修法(2026-12-06,[[Projects/代碼審收尾順序_計劃]] 範圍 1、做法 15)

`_codeloop_default_range` 在推送範圍起點算成空樹時多問一次 `git remote`:跑成功而且一個遠端都列不出來,起點欄回哨兵 `_CODELOOP_NOT_JUDGED`、原因句 `_CODELOOP_NO_REMOTE_NOTE`(講為什麼不判、推送閘第一次推送照舊從空樹算、怎麼帶 `--diff`);`git remote` 跑失敗當成有遠端、照舊從空樹算。消費端一律用 `is` 認哨兵:check 放行(tier unknown、記一筆 code-loop fail-open)、`code-loop pass` 的兩道不判照記通過並印原因句、盲判樣板印同一句沒有段、盲判寫入與 `situation-rule` 回 2 要帶 `--diff`。有遠端(遠端還沒有主線)照舊從空樹算;推送閘不改。兩份手冊〈合回主線再推〉末句同步。測試 `t_codeloop_check_no_remote_releases`、`t_codeloop_check_no_remote_only_when_no_remote`、`t_blind_judge_no_remote_releases`、`t_no_remote_exit_write_and_situation_rule`、`t_codeloop_pass_no_remote_exit`。
