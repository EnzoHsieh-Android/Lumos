severity: minor

**1. 分層與依賴方向:對齊,沒有不對齊。**
- 新參數放在 `_kill_run`(`scripts/lumos:30090`),在 `run_env` 組好、`extra_env` 蓋上去之後處理。`_kill_run` 在 `scripts/lumos:30107-30109` 本來就在這個位置組 `run_env`,所以位置跟鄰居一樣。
- `_kill_run` 現在就呼叫 `_choice_shard_scrub_env`(`scripts/lumos:30107`),這是 kill 層呼叫 choice 層的小工具。新函式借用 `_CHOICE_CS_OPT_L/_R`(`scripts/lumos:30609`)是同方向,不是跨層直呼。
- `_cs_trx_run` 把參數轉給 `_kill_run` 的寫法是 `extra_env=env, **kw`(`scripts/lumos:30309`)。計劃寫「`_cs_trx_run` 加同名參數 `nowatch=True` 原樣轉給 `_kill_run`」,形狀一致。
- 合約測試閘一般路徑是 `_run_bound_tests` 直接叫 `_kill_run`,在 `scripts/lumos:85848`。C# 路徑經 `_cs_trx_run`。計劃兩條都有點到。
- `cmd_guard_kill` 在拿到 `run_cmd` 之後、建工作樹之前判,有理由就呼叫 `_kill_err_all` 再 `continue`。這跟 `scripts/lumos:30774` 平台不在設定時的處理同形(整組記 error、換下一個平台)。`_kill_err_all` 的定義在 `scripts/lumos:28678`。
- 呼叫端清單我對過:`_kill_run` 的呼叫點是 `scripts/lumos` 的 30850、30912、31606、32487、32755、32812、32958,再加經 `self.runner` 的合批編譯與感染觀測,共九處,跟計劃的「九處」相符。計劃也漏列沒有:程式檢查在 51146、冒煙探針在 85590,都在「傳 False」那四處裡。

**2. 命名與錯誤處理:兩條 minor。**

severity: minor
blocking: 否
對照 file: `scripts/lumos:30090`
引句:「**`_kill_run` 加參數 `nowatch=True`**:為真時,在 `run_env` 組好」
說明:`_kill_run` 既有的選填參數(`keep_re=None`、`started=None`、`merge=None`、`extra_env=None`,`scripts/lumos:30090`)預設全是 None,docstring 每一條都寫「不給不影響」(`scripts/lumos:30094-30102`)。`nowatch=True` 是第一個預設會改變行為的參數:不傳就改環境,要關才傳 `False`。同檔有預設開的先例,但在 `_cs_trx_run` 上,不在 `_kill_run` 上:`read=True, read_nonzero=True`(`scripts/lumos:30294`)。合約測試閘用 `skip_env` 當退出口、選擇點吃預設,這個分工方向跟新參數一致。所以結構對,只是 `_kill_run` 這個函式上多了一種預設方向。計劃的〈依據來源〉第 48 列有講理由(逐處打開會漏)。該寫進 `_kill_run` docstring 的是「這個參數預設為真、跟其他選填參數方向相反」。另外 `nowatch=False` 是雙重否定,會讓人讀成「不要關閉監看」。

severity: minor
blocking: 否
對照 file: `scripts/lumos:30612`
引句:「新增 `_kill_nowatch_problem(run_cmd)` → 理由字串或空字串。」
說明:同名尾的 `*_problem` 函式,回傳慣例是「原因或 None」:`_secinv_vault_problem`(`scripts/lumos:7996`)、`_guard_name_problem`(`scripts/lumos:27486`)、`_residual_ref_problem`(`scripts/lumos:33339`)。最近的鄰居 `_choice_cs_cmd_problem` 回清單、空清單表示不擋(`scripts/lumos:30612`)。新函式回「字串或空字串」,是第三種形狀。建議改成回字串或 None,或跟 `_choice_cs_cmd_problem` 一樣回清單。回清單的話,同時命中多種原因可以一次講完,也讓 `cmd_guard_kill` 對選擇點與一般 guard kill 用同一種判斷。另外鄰居開頭會判 `run_cmd` 不是字串(`scripts/lumos:30619`),計劃沒寫新函式遇到非字串怎麼辦。`cmd_guard_kill` 在 `scripts/lumos:30777` 只擋了「沒設」,沒擋型別,這裡值得補一句。

**3. 第二種做法:沒有 major。**
- 判工具關不掉,沿用 `_CHOICE_CS_OPT_L/_R` 的整詞邊界、不切詞、不解析 shell(`scripts/lumos:30609`、`scripts/lumos:30623`)。錯誤出口沿用 `_kill_err_all`,不另設回傳碼,也不另立模組層狀態。
- 計劃明說不學選擇點 C# 那種「印出原因、整趟不跑、不記帳」。那條路只在選擇點入口(`_choice_cs_precheck`,`scripts/lumos:30650`),這裡要連一般 guard kill 也擋,所以照 `cmd_guard_kill` 自己的做法,這個取捨站得住。
- 環境變數「接在原值後面」與 `extra_env` 的「覆蓋」語意不同。但它在 `_kill_run` 內部、同一個 `run_env` 上,計劃也有寫清楚,所以不算引進第二種做法。

**4. 落點:一條 minor。**

severity: minor
blocking: 否
對照 file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:79`
引句:「- **傳 `nowatch=False` 的四處**(跑的是沒改壞的程式):專案層程式檢查」
說明:`Systems/guard-kill` 是 `_kill_run` 與選擇點的主要落腳處(`guard-kill.md:95` 起有 C# 專屬跑法那批 WHY),主體寫在這篇是對的。`Systems/規格閘` 只放指向(計劃自己寫「只放指向不複寫」),放在 `lands_in` 可以接受。
有缺的是 `Systems/bound-tests-gate`:它是 `_run_bound_tests` 的家,而且已經用同一種「共用函式加參數、閘這邊退出」的形狀寫過一條 WHY(`bound-tests-gate.md:79` 的 `skip_env`)。「合約測試閘為什麼不關監看」是閘自己的行為,卻沒列進 `lands_in`,也沒在〈同步舊句〉裡補一句指向。建議在 `bound-tests-gate.md` 的家加一條 WHY 或指向。三篇 Systems 的 `about_code` 都只列 `scripts/lumos`,所以不用另開新節點。

不對齊共 3 條,其中 major 0 條
