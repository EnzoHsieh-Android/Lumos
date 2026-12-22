severity: major

我只讀了快照、`scripts/hooks/pre-push`、`scripts/lumos` 和兩篇家筆記,沒有跑任何指令。下面的 file:line 都對照 legacycompat 工作樹。

**1. 分層與依賴方向:大致對齊,有一處跨層**
- 彙總、閘顯示名與順序、擋下種類句子都放在 lumos(`_PUSH_GATES`、`_CL_KIND_SAY`),掛鉤只記帳。這跟現況同方向:`push-summary` 本來就在 lumos,掛鉤只負責叫它。
- 擋不擋只看 `_PP_BLOCKED` 與 `_PP_NBLK`,也維持現況。
- 不對齊的是「參數錯誤」的判斷。`pp_lumos_arg_mismatch` 放在掛鉤,靠比對 lumos 標準錯誤裡的中文開頭字樣。專案裡掛鉤向 lumos 取機讀資訊的通道是結束碼和 `LUMOS-BLOCKS:` 行。
  - file: `scripts/lumos:107092` 把 `LUMOS-BLOCKS:` 稱為「掛鉤唯一的機讀通道」。
  - file: `scripts/lumos:108495` 印「擋下:不認得這幾個參數」。
  - file: `scripts/hooks/pre-push:687` 掛鉤已經 grep 過 `_cl_out` 的文字,所以掛鉤讀 lumos 輸出文字有前例,但那是為了印給人看或記逃逸帳,不是決定擋不擋。
  - 這份設計第一次讓掛鉤靠文字比對決定「擋下或放行」,而且擋下的判斷依賴 lumos 的措辭(快照〈實務隱患〉自己也承認措辭改了會漏)。
- ⚠ 專案沒有「lumos 回報自己參數錯」的專用通道可對,所以是 ⚠,不硬判成跨層。

severity: minor
blocking: 否
引句:「判法放在一支新函式 `pp_lumos_arg_mismatch <錯誤輸出檔>`,各閘的放行出口先問它。」
file: `scripts/hooks/pre-push:90-111` 掛鉤現有的做法是 lumos 以結束碼或 `LUMOS-BLOCKS:` 機讀行回報。這份改成掛鉤比對 lumos 的中文錯誤字樣來決定擋下,是第二條回報管道。

**2. 命名與錯誤處理:大體對齊,有兩處語意不一致**
- 對齊的部分:
  - `pp_record_gate`、`pp_lumos_arg_mismatch`、`_PP_BR_ARGERR` 都用 `pp_` 或 `_PP_` 前綴,跟 `pp_record_block`(`pre-push:127`)、`_PP_BR`(`pre-push:73`)同族。
  - 判到參數錯誤時只設變數、不用 `$(...)` 回傳,跟 `pp_block_range_for` 的 `_PP_BR`(`pre-push:67-79`)寫法一致。
- 狀態字三種 `block/pass/skip` 跟 lumos 治理帳的詞彙不同,另一邊是 `blocked/warned/skipped-env`。
  - file: `scripts/lumos:5508` `_SLOT_METRIC_KINDS`。
  - 這是掛鉤與 lumos 之間的暫存檔格式,不是治理帳,影響小。
- 擋下檔第四欄「一句」的語意被改雜了。
  - 現況是寫死的一句人話,`pre-push:122-123` 註解寫「$3=一句原因(寫死的,不放工具輸出)」。
  - 改後只有 `code-loop` 那一道寫的是種類代號,其他閘仍是句子,由 lumos 對 `code-loop` 單獨翻譯。同一欄兩種語意。

severity: minor
blocking: 否
引句:「代碼審那一道記擋下時,一句那欄寫擋下種類本身(例:`bound_tests`),`LUMOS-BLOCKS:` 行沒有或解析不出種類時寫空字串。」

**3. 有沒有第二種做法:有兩處**

(a) 標準錯誤捕捉的第三種寫法:
- 現況只有兩種,各有用處。
  - file: `scripts/hooks/pre-push:624` 規格閘用 `2>&1 | tee "$_sg_out" >&2`。
  - file: `scripts/hooks/pre-push:672` 代碼審判定用 `2>&1` 進變數。
- 其他閘現在直接讓標準錯誤印到終端(`pre-push:567`、`:777`、`:795` 等)。
- 這份對其中七道新增第三種:寫進 `$_PP_TMP` 的檔、跑完再原樣印回。
- 它還讓標準錯誤跟標準輸出的先後順序改變(快照〈範圍〉5 自己承認)。
- 既有的 `tee` 寫法(`pre-push:621-624`)其實可以沿用,又不用等跑完才看得到輸出。

severity: major
blocking: 是
引句:「其他七道今天把標準錯誤直接印到終端,改成執行時寫進這次推送暫存資料夾(`$_PP_TMP`)的檔、跑完原樣印回標準錯誤,所以那一道的標準錯誤改成跑完才一次印出」

(b) 第二張閘名表,沒有同步守衛:
- 同一組閘現在已有兩份清單。
  - file: `scripts/hooks/pre-push:92-105` 「中斷就停」清單,每道閘有短名和中文閘名(例:`每支檔有家檢查`、`裁判簽名檢查(anchor verify)`)。測試 `t_prepush_interrupt_stops_every_gate`(`scripts/test_lumos.py:98742`)驗它。
  - file: `scripts/lumos:22234` `_KNOWN_GATES` 是治理帳的閘名清單,已含 `room-guard`、`code-loop`、`bound-tests`。
- 這份新增 `_PUSH_GATES`(12 個短名對中文名)。
  - 中文名跟「中斷就停」清單用的不同(`每支檔有家` 對 `每支檔有家檢查`)。
  - 快照〈範圍〉3 的漂移守衛只涵蓋 `_CL_KIND_SAY`,沒有守衛要求 `_PUSH_GATES` 與掛鉤實際 `pp_record_block/pp_record_gate` 用的短名一致,也沒有要求它與「中斷就停」清單一致。
  - 快照只靠「表上沒有的閘名照收、用短名顯示」兜底,等於接受兩份表會漂移。
- 專案對這類散落清單的慣例是配漂移守衛(記憶「散落同步要守衛」、`t_prepush_cl_reason_table_matches_lumos` 就是這個樣子)。這份把舊守衛換成只管種類句子的新守衛,閘名表反而沒有。
- ⚠ 顯示名單一來源放 lumos 本身合理,所以不判成「不該有這張表」。該判的是缺守衛、又跟現有兩份清單並存。

severity: major
blocking: 是
引句:「閘的顯示名與順序只放在 lumos 一張表 `_PUSH_GATES`(短名 → 中文名,上面 12 道)。」

**4. 落點:大致合理,有一處值得商榷**
- 掛鉤的 `push-summary` 與彙總現況寫在 `Systems/bound-tests-gate`。
  - file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:8` 的 responsibility 明寫涵蓋「推送前掛鉤的閘順序與一次列出全部擋下原因」。
  - file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:101-104` about_code 含 `scripts/hooks/pre-push` 與 `scripts/lumos`。
  - 所以改寫彙總與混用段落進它是對的。
- `_CL_KIND_SAY` 與 `reason_kind` 寫進 `Systems/pitfalls-code-loop` 也合理。
  - 它的 about_code 有 `scripts/lumos`,正文已有 `reason_kind`、`LUMOS-BLOCKS` 的脈絡(grep 命中 6 次)。
  - 缺點是它沒寫負責範圍,而且 `scripts/lumos` 牽 324 篇,但這是既有狀況,不是這份設計造成的。
- `pp_lumos_arg_mismatch` 與擋下檔四欄格式屬於掛鉤的記帳,應該跟彙總寫在同一篇 `bound-tests-gate`。快照〈範圍〉8 沒明說這兩件事寫哪裡,只說改寫「推送前彙總與混用那幾段」。建議補明,不算不對齊。

不對齊共 3 條,其中 major 2 條
