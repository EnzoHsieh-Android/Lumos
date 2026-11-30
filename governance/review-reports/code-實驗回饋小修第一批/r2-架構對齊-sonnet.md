severity: minor

三問都對得上既有做法。只有一條 minor:同一支程式裡,盲判仲裁的示範指令有兩套寫法。

**1. 分層與依賴方向:對齊。**
- `_kill_merge_need` 放在 `_kill_merge_ready` 正後方(`scripts/lumos` 約 29934 行),緊貼唯一的合併側呼叫者。
- 它是純函式,輸入只有 `baselines`、指令清單和單價,沒有碰 `c`、`mg` 這類現場物件。這跟 `_choice_merge_base_cap`(29008 行)那種「只傳數字進來」的小函式一致。
- 呼叫端是 `_kill_merge_ready`(29928 行)和 `_kill_measure_singles`(30111 行起)。兩者都在同一個 `_kill_*` 區塊,`_kill_measure_singles` 本來就是合併快篩與準備物件共用的函式,沒有新增跨層直呼。
- 指令鍵用 `_run_cmd_expand(c.run_cmd, m, name_filter=nf)` 算,跟 `_kill_merge_base` 30035 行的 `cmd_of` 是同一個算法。
- 讀 `b[2]` 當耗時,跟 30046 行 `c.baselines[...][2]` 的讀法一致。
- `banner = src_tag != _CHOICE_KILL_GATE` 重用 28770 行已有的 `src_tag` 與 `_CHOICE_KILL_GATE` 判斷。

**2. 命名與錯誤處理:大致對齊,一處不齊。**
- 測試改名對齊。`t_choice_kill_merge_need_*` 接在 `t_choice_kill_merge_budget_hint` 後面(test_lumos.py 約 148304 起),`t_blind_judge_steps_use_missing` 屬 `t_blind_judge_*` 家族,輔助函式 `_ckm_need_ready` 屬 `_ckm_*` 家族(同檔 146526、148211)。
- `t_choice_kill_no_recipe_survived_banner` 用 `_ck_*` 輔助函式、`prefix="gctl-ck-"`、`_ck_cleanup`,跟同區既有測試(144253 等)一樣。
- 圖譜 `WHY:` 的 `[出處:][因:][不選:][test:]` 欄位,以及多個 `[test:]` 並列的寫法,都跟 `Systems/guard-kill.md`、`Systems/棧別提問表態閘.md` 既有行一致。
- 程式印的示範與 skill 文件用同一套編號:`bj-1`、`bj-2`、`bj-arb-1`、`bj-arb-2`。
- 程式印 `/tmp/bj-1.json`,skill 寫 `/tmp/<分支>-bj-1.json`。這個前綴差異修補前就有(原本是 `/tmp/bj.json` 對 `/tmp/<分支>-bj.json`),修補沒有擴大,不列。
- **不齊的一處:** `_kt_bj_howto` 步驟④現在印 `> /tmp/bj-arb-1.json`,並要求分份時每份各寫各的檔、先全部印出再寫回。同一支程式裡 77607 行(`code-loop check` 的「缺仲裁」訊息,修補沒有碰)仍印 `--template --disagreements{br} > /tmp/bj-arb.json`,沒有分份、沒有 `--part`、檔名是舊的單檔名。同一個仲裁步驟,同一支程式裡有兩套示範,檔名和分份說明都對不上。結構沒壞,只是命名和寫法沒跟上新慣例。

severity: minor
blocking: 否
引句:「f"`lumos code-loop blind-judge --template --disagreements{br} > /tmp/bj-arb.json`,結果用 "」

(這行出自 `scripts/lumos` 的未修改內容,不在 r2-snapshot.patch 的 + 行裡,只在 patch 的 context 行出現;patch 內可作引句的是步驟④新字樣 `+ " > /tmp/bj-arb-1.json`(分份時同樣先把每一份都印出來,其餘每份各自的檔:`--disagreements --part 2" + br`,兩者並置即見不一致。)⚠ 這條我無法確定引句是否算「出自 patch」,請收貨時以 patch 430、431 行對照 77607 行。

**3. 第二種做法:沒有。**
- `banner` 條件沿用既有的 `src_tag`/`_CHOICE_KILL_GATE` 判斷,不是新機制。
- 測試用既有的 `_ck_repo`、`_mk_kill_env`、`GRAPHCTL` 子程序和 `contextlib.redirect_*` 模式。
- `_kt_bj_howto` 仍是 pitfalls 與推送前擋下共用的單一來源。唯一例外就是上面 77607 行那條沒收進來的舊字樣。

不對齊共 1 條,其中 major 0 條
