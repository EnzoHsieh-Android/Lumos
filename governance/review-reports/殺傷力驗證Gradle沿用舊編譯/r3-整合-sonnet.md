severity: major

整份已逐節讀完。對程式現況的假設,我用 Grep/Read 對 `scripts/lumos` 與 `scripts/test_lumos.py` 查證過。

1. **`_cs_trx_run` 原樣轉 `nowatch` 會讓三處既有替身炸 TypeError(做法第一、二條)**
severity: major
blocking: 是(實作照字面做,既有測試會直接變紅)
- 段落:〈做法〉第二條。
- 引句:「`_cs_trx_run` 加同名參數 `nowatch=True` 原樣轉給 `_kill_run`」
- 問題:
  - 選擇點的 C# 跑法吃預設,但 `_cs_trx_run` 若每次都把 `nowatch=...` 當關鍵字傳給 `_kill_run`,簽名固定的替身會收到沒宣告的參數。
  - 現行 `_cs_trx_run` 對 `started` 是「是 None 就不傳」。
- 佐證:
  - file: `scripts/test_lumos.py:180398`。`t_cs_choice_run_env` S17 的替身 `run(cmd, cwd, timeout, keep_re=None, extra_env=None)`,透過 `_ChoiceCsRun.run` → `_cs_trx_run` 呼叫。
  - file: `scripts/test_lumos.py:187283`。`bare_kr` 簽名同上,註解寫「替身沒有 started 這個參數」。
  - file: `scripts/test_lumos.py:187295`。`to_kr` 簽名同上。
  - file: `scripts/lumos:30309`。現行呼叫是 `_kill_run(cmd, cwd, timeout, keep_re=keep_re, extra_env=env, **kw)`。
- 連帶:
  - 同一類風險還有 `scripts/test_lumos.py:163603` 與 `:164223`。這兩個替身簽名是 `(cmd, cwd, timeout, keep_re=None, started=None, merge=None)`,沒有 `**kw`,它們替換的是 `_kill_merge_base_run` 這條路。
  - 所以「預設值的呼叫端一律不傳參數、只有傳 False 的四處才明傳」要寫成條款。〈做法〉現在沒寫,實作者很容易順手全傳。

2. **S5 照現況做不到,而且它是唯一能證明「關監看有效」的條款(S5 / 問題與最小解)**
severity: major
blocking: 是(spec 自己承認 S1–S4 證不出有效,S5 又無法執行,驗收等於空的)
- 引句:「實驗專案的 Android library 模組與 app 模組各挑一個會被殺的壞法至少 5 次」
- 佐證(這些都在 `docs/lumos-toolchain-knowledge/Projects/Android流程與搶票功能_調研.md`):
  - `:103` 說多模組實驗專案是「暫存複製品跑完已刪」。三模組(app、純 Kotlin、Android library)的現場已不存在,spec 沒寫要在哪重建、怎麼重建。
  - `:110` 說一個平台只有一條測試指令,別的模組的測試會「基準不綠沒跑」。
  - `:115` 說「把每個模組設成一個平台」只是推論可行、沒實跑。
  - `:115` 也說照現狀設定的選擇點整道「兩次都在量基準時逾時」。S5 寫「choice-kill 或 guard kill」,但沒指定走哪條、也沒說基準逾時怎麼處理。
  - `:113` 說「另外兩個模組沒試過」。Android library 與 app 模組裡有沒有「會被殺的壞法」及綁定測試,沒人確認過。
- 另有一個對不上:Issue 的症狀是 `>=` 改 `>`,S5 預期值表第二列寫「`<=` 改 `<`」,「原案例」到底是哪個沒定。
- 後果:Issue 第三條「Android library、app 兩個模組」會被標成由 S5 滿足,但這個前置條件(多模組實驗專案能跑)不存在,Issue 要嘛永遠 open、要嘛被虛報。

3. **「合約測試閘跑的是沒改壞的程式」的前提不完整(問題與最小解第三點 / 不做)**
severity: minor
blocking: 否(失敗方向是多擋、不會偷放行;只是理由寫錯,修法是補寫一句或補一條 REVISIT)
- 引句:「合約測試閘、程式檢查、冒煙探針跑的是沒改壞的程式,沒有「改了檔 Gradle 沒察覺」這個情境」
- 佐證:
  - file: `scripts/lumos:17274`。規格閘的紅綠判定呼叫 `_run_bound_tests`。
  - 修正關卡的「紅樹」是在隔離樹裡 `git checkout <base> -- <檔>` 換回舊檔再用 `_run_bound_tests` 跑,見 `docs/lumos-toolchain-knowledge/Projects/代碼審修正關卡_計劃.md:114,116`。這是「換檔再跑」,而且這兩條路會連帶拿到 `nowatch=False`。
  - 紅樹是剛建的新樹,沒有先建置過,風險比 guard kill 小;但根因未明(spec 自己寫的),所以不能斷言「沒有這個情境」。
  - 這個漏洞若真發生,症狀是紅樹被判綠、輸出「修之前就通過」,屬於誤擋、不是漏放行。
- ⚠ 紅樹實際會不會中,我沒有實跑,只能從樹的建法推論。

4. **要同步卻沒列的筆記:Systems/bound-tests-gate(同步舊句 / lands_in)**
severity: minor
blocking: 否(漏同步只造成筆記說錯話,不影響行為;補列一行即可)
- 引句:「`_cs_trx_run` 加同名參數 `nowatch=True` 原樣轉給 `_kill_run`,合約測試閘那次呼叫傳 False」
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:124`。該行寫合約測試閘逐支真跑用 `_kill_run`「同 kill」。實作後兩邊的 Gradle 環境不同,「同 kill」變成錯話。
  - file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:215`。該行寫「兩邊的差異全部是參數(這邊不帶記憶體上限…只帶五個)」。`nowatch` 是新增的差異,這句會漏。
  - 〈同步舊句〉列了 guard-kill、編譯快取誤判計劃、規格閘、Issue,沒有 bound-tests-gate;frontmatter 的 `lands_in` 也沒有它。三個月後有人讀該節點會以為閘跟選擇點跑法一致。

5. **計數與措辭在第二輪折入後沒對齊(問題與最小解 / 依據來源)**
severity: minor
blocking: 否(只影響讀者,不影響實作)
- 引句:「參數預設開、三處沒改壞程式的呼叫明講關」
- 問題:
  - 〈做法〉已改成「四處」(含 C# 那條)。
  - 〈依據來源〉第四列與〈問題與最小解〉的「這三處」仍是三。
  - 審計修正紀錄 r2 也還寫「三處明講關」。
- 影響:接手者拿三處去對程式,會找不到第四處(`_cs_trx_run` 那次傳 False)。

6. **RETIRE-IF 第一、三句無法照字面執行(RETIRE-IF)**
severity: minor
blocking: 否(撤除條件沒人能判,但不影響功能)
- 引句:「而且治理帳上有選擇點紀錄的消費專案都已升到含修正的 Gradle 版本時」
- 佐證:
  - `scripts/lumos` 裡沒有任何記 Gradle 版本的欄位(搜 `gradle_version`、`distributionUrl` 都無)。所以治理帳判不出消費專案升到哪一版,第一句沒有可查的資料來源。
  - 第三句要求「開監看那批」與「關監看那批」各跑 200 個壞法對比。本設計刻意沒有開關(〈不做〉),沒有開關就跑不出開監看那批。REVISIT 只說「照 RETIRE-IF 判要不要做開關監看對照」,等於先要建開關才能判撤除,順序倒掛。
  - 另外,〈做法〉第三條對值側的邊界沒寫:引句:「這個屬性名只套後界、不套前界」只處理屬性名。`sh -c "… -Dorg.gradle.vfs.watch=false"` 這種寫法,值後面緊接引號或括號,若實作取值用 `\S+` 會得到 `false"` 而誤判成非 false、被誤擋。S4 預期值表只測了裸字串的 `=false`。這條放在這裡一併記,同樣是 minor、否。

**各節結果**
- 名詞、PRIOR-ART:已讀,無 finding。
- 〈不做〉:已讀,無 finding(「不處理 Maven、Bazel」跟 finding 3 無關)。
- 預期值表 S1–S4:已讀,無 finding。S1、S2 的串接規則內部一致。
- 驗收條款 S1–S4 的規則本身:已讀,無 finding。
- 回退:已讀,無 finding。
- 〈做法〉九處清單:已讀,無 finding。已逐一對 `scripts/lumos` 的 `_kill_run` 呼叫點(30850、30912、31606、31737、32094、32487、32755、32812、32958)核對,與清單吻合。
- 〈做法〉「整詞邊界」:`--no-watch-fs` 不含 `--watch-fs` 這串連續字元,所以不會被誤判;`--watch-fs` 前後界沿用 `_CHOICE_CS_OPT_L/R`,行為一致。
- 〈做法〉「`_kill_nowatch_problem` 的插入位置」:已讀,無 finding。位置在 `run_cmd` 取得之後、`_isolated_worktree` 之前,與既有的「平台不在 config」那條路一致。

**固定席逐條判**
- 判斷對象:Systems/guard-kill 的兩條 INVARIANT。
  - `t_guard_kill_rc_precedence`:不影響。新增的是 error 列,走既有 `_kill_err_all` + `continue`,不新增回傳碼,error 本來就是 rc 2 的一類。
  - `t_guard_kill_json_purity`:不影響,前提是新檢查只把原因放進 `detail`、不往 stdout 印診斷。spec 沒明寫這一點,實作要守。這條合約只管 rc 0/1。
- 判斷對象:Systems/規格閘(0 條合約行)。
  - 不影響其合約。它的 `_choice_shard_scrub_env` 那條 WHY 只補指向。
  - 規格閘紅綠判定走 `_run_bound_tests`,見 finding 3。

**既有測試會不會變紅**
- 會:finding 1 的三處(180398、187283、187295)。
- 不會:`scripts/test_lumos.py:180427` 檢查 `extra_env` 恰為六個鍵。`nowatch` 在 `_kill_run` 內部加進 `run_env`、不進 `extra_env`,不影響。
- 不會:`scripts/test_lumos.py` 裡沒有 run_cmd 含 `JAVA_OPTS`、`GRADLE_OPTS`、`--watch-fs`、`vfs.watch` 的案例。
- 不會:`scripts/test_lumos.py:174128` 只檢查名稱開頭是 `LUMOS_CHOICE_SHARD`、`CKP_KEEP` 的變數,新增兩個環境變數不影響。
- 要留意:`scripts/test_lumos.py:177461` 會對 `t_cs_choice_run_env` 的原始碼文字做舊說法檢查,改它的說明文字時要留意不要踩到。

**實務隱患鏡頭**
- 效能:spec 已寫(每次多一次掃檔),無新增。
- 相容:spec 已寫 Gradle 6.5–9.x 未測,有 REVISIT;環境變數多出兩個,sbt 這類讀 `JAVA_OPTS` 的工具只多一個不認得的屬性,無害。
- 併發:Gradle 背景程序可能被使用者互動式建置與工具共用,開關監看來回切換只會讓使用者那邊多掃一次檔,是變慢、不是錯。spec 沒寫,補一句即可。
- 安全:無。環境變數只放固定字串,不經使用者輸入。
- 資料遺失與破壞性:無。只影響暫存隔離樹內的執行。

最嚴重 severity:major;blocking 共 2 條(finding 1、2)。
