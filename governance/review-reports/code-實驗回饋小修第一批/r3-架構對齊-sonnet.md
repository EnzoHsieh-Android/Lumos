severity: minor

鎖檔 `…2e56…945.warming` 不存在,沒有要處理的鎖,照派工詞審查。

**1. 分層與依賴方向:對齊**
- `_kt_bj_template_cmd` 與 `_kt_bj_arb_howto` 放在 `_kt_bj_howto` 正上方(scripts/lumos:77442、77449),同樣是 `_kt_bj_*` 這一區的純字串小函式。
- 呼叫方向是 `_kt_bj_howto` → `_kt_bj_arb_howto` → `_kt_bj_template_cmd`,另外 `_kt_bj_check` 呼叫 `_kt_bj_arb_howto`(77609 附近)。沒有跨層直呼,也沒有反向依賴。
- 同層既有的先例是 `_kt_bj_howto` 被 pitfalls(67901)與 check 共用,新函式延續這個做法。
- 附帶看的 `_kill_merge_need` 放在 `_kill_merge_ready` 之後、`_choice_merge_init_path` 之前,被 `_kill_merge_ready` 與 `_kill_measure_singles` 共用。docstring 也講明它跟 `_choice_merge_base_cap`(scripts/lumos:29008)是不同算法。
- `banner = src_tag != _CHOICE_KILL_GATE` 重用 28770 同一個判斷式,沒有新機制。

**2. 命名與錯誤處理:大致對齊,兩處不齊**
- 對齊的部分:
  - 函式名用 `_kt_bj_` 前綴,測試名用 `t_blind_judge_steps_*`(跟 test_lumos.py:137322、137355 同一族)。`t_choice_kill_*` 也照既有前綴。
  - 新 WHY 的四欄 `[出處:][因:][不選:][test:]` 跟 Systems/棧別提問表態閘.md 既有 WHY 一樣。
  - docstring 引用「代碼審 … r2 c2」是這份檔既有的寫法,例如 `_kill_measure_singles` 的「代碼審 code-選擇點變異加速 r1 …」。
- 引號與 `--branch` 的處理:新函式用 `f" --branch {branch}"` 直接接字串、不加引號。
  - 這跟被它取代的舊 `_kt_bj_howto`,以及同族的 84649(`_bflag`)、83346 完全相同,所以不算新做法。
  - ⚠ 專案另有 `_sh_quote`(scripts/lumos:468,註解「印給人照貼的指令裡的一個參數加 shell 引號」),59345 附近對印給人貼的參數用它。
  - 盲判這一族整體都沒用它。這次沒把分歧擴大,所以我不計入不對齊,只提醒給你判。
- 程式印的示範跟 skill 文件:指令骨架一致(`--template --missing`、`--part k`、`--disagreements`、`--arbiter`),但輸出檔名前綴有落差。

severity: minor
blocking: 否
問題:skill 文件步驟④與 06 手冊新寫的仲裁示範用 `/tmp/<分支>-bj-arb-1.json`,程式印的是 `/tmp/bj-arb-1.json`,同一條指令兩份文件的檔名不是同一套。步驟①的 `<分支>-bj-1.json` 對 `/tmp/bj-1.json` 是舊有落差,但④的完整指令是這次新寫的。
引句:「`lumos code-loop blind-judge --template --disagreements > /tmp/<分支>-bj-arb-1.json`」
對照:`_kt_bj_template_cmd("disagreements", 1, branch, "/tmp/bj-arb-1.json")`(scripts/lumos:77452)

severity: minor
blocking: 否
問題:`_cmd_codeloop_bj_template` 的 stderr 提示自己用 dict 拼一次「模式旗標 + `--part k`」,沒有重用同次新增的 `_kt_bj_template_cmd`。同一份「模式 → 旗標」的對應現在有兩種寫法:helper 用 `"--" + mode`,這裡用 `{"missing": "--missing ", …}`。
引句:「rest = "、".join(f"{flag}--part {k}" for k in range(1, parts + 1) if k != part)」
對照:`_kt_bj_template_cmd`(scripts/lumos:77442)裡的 `"--" + mode`

**3. 第二種做法:沒有 major 級的**
- 修補只引入「整條示範指令由單一 helper 組」這個做法。這是把 `_kt_bj_howto` 原本的手寫字串收斂成單一來源,不是平行的新機制。
- 上面第二條是這個收斂的殘留,結構上屬 minor。
- 其餘沒有新依賴、新通道或跨層直呼。

不對齊共 2 條,其中 major 0 條
