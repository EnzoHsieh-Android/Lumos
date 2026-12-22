severity: major

我只比對了 diff 與 repo 內的既有寫法,沒有執行任何東西。三問的結論是:第 1 問對齊,第 2 問有兩條 minor,第 3 問有一條 major。

## 問 1:分層與依賴方向

**大致對齊,沒有跨層直呼。**

- 閘名與中文名的對照只放在 lumos 的 `_PUSH_GATES`(diff 第 912 行起)。擋下種類換成句子的對照只放在 `_CL_KIND_SAY`。掛鉤原本自己存的 `pp_cl_reason` 與 `pp_plain_summary` 都被刪掉,句子不再留在掛鉤。
- 掛鉤只寫四欄擋下檔,由 lumos 的 `cmd_push_summary` 讀檔組句。這跟既有的 `push-range` 一樣,都是掛鉤叫 lumos、lumos 回結果,方向沒有反。
- lumos 不讀掛鉤原始碼。`t_push_gates_table_matches_hook` 是測試去讀掛鉤,不是 lumos 本體讀,不算跨層。
- 掛鉤逐字複製了 lumos 的中文名,放在 `pp_stop_if_signaled` 的閘名參數和「中斷就停」清單裡。這是兩邊各存一份,靠測試對齊,方向上沒問題。
- 對照:`scripts/hooks/pre-push: scripts/hooks/pre-push:73`(`pp_stop_if_signaled`)、`scripts/lumos:87092`(`cmd_push_summary`)。

## 問 2:命名與錯誤處理

**大致對齊。** 有 `pp_record_gate` 這個新函式,前綴 `pp_` 照舊。回傳碼對映維持「1 擋、128 以上停、其他非零講一句再放行」。這個形狀跟 `room-guard`、`drift` 原有的寫法一致。

**finding 1**
severity: minor
blocking: 否
- 掛鉤自己的「這次沒檢查」句式不統一。`home`、`note-shape` 用「每支檔有家這次沒檢查(離開碼 …),放行」。`drift` 改成「存量漂移這次沒檢查(離開碼 …,工具錯誤或 git 太慢,沒能跑完),放行;CI 會再檢查一次」。`code-loop` 用「代碼審判定這次沒檢查(離開碼 …),放行」。
- 同一組閘裡,`drift`、`reread`、`room-guard` 另外夾帶了原因說明,其他閘沒有,措辭不一致。
- 這個不一致有一半早就存在:原本 `drift` 寫「漂移檢查沒能跑完(…)」,`room-guard` 寫「(rc=…)」。這份 diff 把它們收斂了大半,但沒收斂完。
- 引句:「echo "存量漂移這次沒檢查(離開碼 $dr_rc,工具錯誤或 git 太慢,沒能跑完),放行;CI 會再檢查一次。」
- 對照:``pre-push: `scripts/hooks/pre-push:418` ``(`home` 那句)

**finding 2**
severity: minor
blocking: 否
- `pp_record_gate` 的第三欄「狀態」只收 `passed|skipped`,不是這兩個詞就靜默 `return 0`。而 `pp_record_block` 的狀態是寫死的 `blocked`。
- 同一個擋下檔的四欄格式,寫入端分成兩支函式、各自驗一半。傳錯狀態詞會悄悄丟掉一筆,不印任何訊息。
- 引句:「case "${3:-}" in passed|skipped) ;; *) return 0 ;; esac」
- 對照:``pre-push: `scripts/hooks/pre-push:95` ``(`pp_record_block`)

## 問 3:第二種做法

**finding 3**
severity: major
blocking: 是
- diff 引入 `hook-api` 握手,拿掉了其他閘各自的「讀 lumos 原始碼找旗標字樣」探測(`--keep-going`、`--security-only`、`add_parser("secret-scan"`、`--capped` 等)。
- 同一支掛鉤裡還留著另一套舊式探測,diff 沒碰:`grep -q -- '"--shard"' "$REPO_ROOT/scripts/test_lumos.py"`,同樣探 `"--suite"` 與 `"--graph"`。
- 結果是同一支 `pre-push` 同時有兩套對「版本錯開」的做法。一套是 lumos 側用整數握手、不夠新整次擋下。另一套是 test_lumos.py 側用讀檔找字樣、探不到就退回串行或全套。兩套的失敗行為相反,握手是硬擋,字樣探測是靜默退回。
- 掛鉤說明只講了 `hook-api` 管 lumos,沒說明 test_lumos.py 為什麼不併進同一套,也沒留下回頭條件。
- 引句:「_PP_HOOK_API_MIN=1」
- 對照:``pre-push: `scripts/hooks/pre-push:1068` ``、``pre-push: `scripts/hooks/pre-push:1074` ``、``pre-push: `scripts/hooks/pre-push:1084` ``

**finding 4 ⚠ 交編排者**
severity: minor
blocking: 否
- `_HOOK_API_VERSION`(整數)與既有的 `LUMOS_VERSION = "v1.5"` 是兩個版本概念。
- `LUMOS_VERSION` 是手動 bump 的粗略標籤,註解明寫「不是內容指紋」,用途是 CLAUDE.md sentinel 與 reinject 比對。`_HOOK_API_VERSION` 是掛鉤與 lumos 之間的介面版本。兩者管的東西不同,不算重複。
- 專案裡沒有現成的「介面版本」機制可以對照,例如 contract 版本或 install 版本。只有各處散落的 `_*_VERSION`,例如 `_DOOR_RULE_VERSION`。這些各管各的規則指紋,也不是掛鉤相容性。所以這條判不準,標 ⚠,不硬判成 major。
- 兩個 bump 規則也不同:`LUMOS_VERSION` 靠人手 bump,`_HOOK_API_VERSION` 靠測試把關。同一個 repo 有兩種「改了要 bump」的做法。
- 引句:「_HOOK_API_VERSION = 1」
- 對照:``scripts/lumos: `scripts/lumos:277` ``(`LUMOS_VERSION`)

**擋下檔格式:對齊。** 四欄擋下檔仍是同一個 `$_PP_TMP/blocks` tab 分隔檔,延續原有格式,只多一欄。`_push_summary_rows` 同時收三欄舊檔,是向下相容,不是新做法。

不對齊共 4 條,其中 major 1 條。

severity: major
