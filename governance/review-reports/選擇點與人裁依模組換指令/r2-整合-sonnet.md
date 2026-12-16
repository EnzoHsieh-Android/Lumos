severity: major

附加段說明:guard-kill 的兩條 INVARIANT 都不受影響。rc 優先序看的是判定值,這份設計沒改。`--json` 純度要求診斷走標準錯誤,而改用 `_dirty_non_bookkeeping` 的警告仍可照現有的 `file=(sys.stderr if as_json else sys.stdout)` 印出,只要實作時保留這個分支。其餘附加的節點(規格閘、棧別提問表態閘、test-profile-multiplatform、代碼審修正關卡、reversibility-governance-ledger)的宣稱行為,這份設計沒有破壞。

另外核對屬實的有四點。
- 選擇點與人裁開跑前確實都叫 `_dirty_non_bookkeeping(rr)`,而且 `untracked=False`。所以「引擎那句警告只剩沒被追蹤的檔、或平台根在另一個 repo 時才出現」成立。
- `_gate_event_fit` 的可丟清單丟完仍超長時是「再超過照寫」,不擋寫也不截別的欄位。
- `_gov_choice_count_verdict` 的 `nores` 分類本來就取冒號前一段,所以「模組指令表」會自動成一類。
- 依據來源表是 24 列,與 spec 自述相符。

## F1 既有測試要翻的清單嚴重漏列

severity: major
blocking: 是 — 清單明說只有四支要翻,實際有一大批直接寫死平台名鍵的內部狀態斷言會紅,而且 spec 沒有給 `c.gkey` 的退路。

- spec 位置:〈既有測試要翻的清單〉。
- 引句:「有命中而且跟這批有關的只有下面四支」
- 問題:spec 搜的詞是 `module_gap`、`tk[0] != plat`、`def on_swap(self, plat` 這類實作原文片段,測試裡不會出現。測試用的是物件屬性與假現場,這批要把鍵改成組鍵,這些都會紅:
  - `mg.plats["kotlin"]`、`mg.plats == {"app": (False, "時限不夠")}` 這類斷言,有十幾條。
  - `merge.survived.setdefault(p, ...)` 與 `mg.survived.get("kotlin-junit", ...)`。
  - `merge.kinds[("app", loc)] = "fail"`。
  - `kr.on_swap("lib", loc, {...})`,並手造 `plan_of[loc]["plats"] = {"app", "lib"}`、`"cov": {}`。
  - `m._KillPrep(..., {plat}, {}, ..., blob_of={(plat, n): ...})` 的建構參數。
- 假現場問題:`_ckm_ready_ctx` 造的 `SimpleNamespace(plat="app", ...)` 沒有 `gkey`。spec 要 `_kill_merge_ready` 等函式改讀 `c.gkey`,卻沒寫 `getattr` 退路,這批 `_kill_merge_ready` 呼叫會直接 AttributeError。
- 被弱化的斷言:`t_choice_kill_compile_*` 呼叫 `m._choice_kill_compile_plats(guard, False)`,斷言 `"api" not in (got or set())`。集合元素改成組鍵 tuple 之後,這句永遠為真,測試不會紅,但已經驗不到東西,清單也沒列。
- 佐證:
  - file: `scripts/test_lumos.py:165667` 到 `165683`(`mg.plats` 斷言),`164372`、`164445`、`165159`(`survived`),`165916`(`kinds`),`170390`(`on_swap("lib", ...)`),`164885`(`_KillPrep` 建構)。
  - file: `scripts/test_lumos.py:178855`(`_choice_kill_compile_plats`)。
  - 我查到的 `mg.plats`、`.survived`、`.kinds`、`.isolated`、`.trips`、`.streak`、`.cool`、`.on_swap(` 命中共 37 行。
  - 假現場:`_ckm_ready_ctx` 在 `scripts/test_lumos.py` 的 `def _ckm_ready_ctx`,約 165440 行前後,用於 `165450`、`165451`、`165459`。

## F2 `--keep-worktree` 的「行為不變」與相關說明同步沒列

severity: minor
blocking: 否 — 只是宣稱不準與漏列要同步的文字,行為本身沒做錯。

- spec 位置:〈共用工作樹〉寫法最後一點,與〈筆記與說明同步清單〉。
- 引句:「與清殘骸的行為不變(兩者本來就是每棵樹一次)」
- 問題:現況是「每一組一棵樹、`--keep-worktree` 每組留一棵」。改共用後,同一平台只留一棵,樹裡還混著前幾組的建置產物。使用者看到的「現場保留」行數與內容都變了,所以不能說行為不變。
- 同步清單只列「補三段」與改一句,沒涵蓋以下現況敘述,實作後它們會變錯:
  - `Systems/guard-kill.md` 約第 235 行「每組一棵隔離工作樹」。
  - 同檔〈--keep-worktree 留下的樹會變多〉整節,含「不帶 `--keep-worktree` 時…同時存在的樹數不變」。
  - `skills/lumos-project-notes/reference.md` 約第 578 行「各開一棵隔離工作樹」。
  - 同檔約第 581 行「`--keep-worktree` 每一組留一棵樹」。
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:235`、`260`、`249`。
  - file: `skills/lumos-project-notes/reference.md:578`、`581`。
  - file: `scripts/lumos:33812`(`keep=keep_worktree`、`on_keep` 逐樹印一行)。

## F3 平台交錯時會同時開著多棵樹,與〈不做〉的宣稱矛盾

severity: minor
blocking: 否 — 只是敘述與設計互相矛盾,資源上限仍是平台數。

- spec 位置:〈不做〉第二條。
- 引句:「同一個程序裡各組依序跑、同一時間只開一棵樹,組多只會跑得久」
- 問題:〈共用工作樹〉規定樹以平台為單位、等該平台最後一個組才收,而走訪順序是配方第一次出現的順序,所以可能交錯。
  - 例:配方依序綁 android 的 `core/money`、ios、android 的無模組組。android 的樹在 ios 跑時仍開著,同時有兩棵。
  - S12 的兩平台預期值也只驗「開了兩棵」,沒驗是否同時。
- 〈成本〉與〈回退〉按「單程序同時一棵」估算,實際上限是平台數。同時,〈沒寫表的專案不變怎麼釘〉的「前一個平台收掉才開下一棵」只在每平台單組時才成立。
- 佐證:file: `scripts/lumos:33748`(`groups.setdefault((_gp, _gm), [])` 以首次出現順序走訪)。

## F4 S10 檢查詞「空窗」「修了一半」命中大量無關現況筆記

severity: minor
blocking: 否 — 檢查做得下去,但「命中只剩歷史文件」的驗收會變成無法逐項判定。

- spec 位置:〈筆記與說明同步清單〉S10 檢查詞那一行。
- 引句:「命中的每一處要嘛已改成現況,要嘛是計劃、驗證紀錄、審查卷證這類記當時狀況的歷史文件」
- 問題:我在 `docs`、`skills`、兩份 README 與 `scripts/lumos` 逐詞搜:
  - `空窗` 在 `docs` 命中 20 多篇,含講別的事的現況 Systems 筆記:證據包、secret-scan、anchor-integrity、bound-tests-gate、hook逾時預算、ablation-lumos-first、人裁指令中斷收尾邊角與收鎖放錯層。這些都不是「空窗期提示」,既不在清單、也不是計劃或驗證紀錄。
  - `修了一半` 命中 `Systems/測試假綠形態.md:549`,與這批無關。
- 其餘八個詞命中的檔案與清單吻合。只有 `等後半`、`後半做完之前` 在 `Android多模組支援總路線_計劃.md`,這一篇清單有列。
- 佐證:file: `docs/lumos-toolchain-knowledge/Systems/證據包.md:22`、`docs/lumos-toolchain-knowledge/Systems/secret-scan.md:108`、`docs/lumos-toolchain-knowledge/Systems/anchor-integrity.md:23`、`docs/lumos-toolchain-knowledge/Systems/測試假綠形態.md:549`。

## F5 舊存活列「choice-kill 重跑、推送閘不重判」的不一致沒講

severity: minor
blocking: 否 — 推送閘行為本來就如此,只是 S7 與〈舊帳〉沒明講這個差異。

- spec 位置:〈選擇點端〉舊帳、S7。
- 引句:「既有規則是守衛測試指紋沒變就帶過去不重跑」
- 問題:新增的「`modules` 相同才帶」只改了 `_choice_kill_pick`。推送閘的 `_choice_push_judge` 對 `disp == "survived"` 只把它放進 `survivors`,再由回報上限抽中才擋,完全不看 `modules`,也不看 `tests_sha`。
- 結果:升級後,舊版寫的存活列在 choice-kill 會被重跑,在推送閘仍當「已有紀錄」。沒被抽中的存活行照放行,所以「choice-kill 認為要重跑、推送閘認為已處置」會同時存在。
- S7 只釘「三處輸出有表無表相同」,沒覆蓋這一點。
- 佐證:
  - file: `scripts/lumos:100327`(`_choice_push_judge`)。
  - file: `scripts/lumos:96334`(`_choice_kill_pick`)。
  - file: `scripts/lumos:96004`(`_choice_disposition`)。

## F6 S12 與依據表的覆蓋缺口

severity: minor
blocking: 否 — 測試與依據列有缺,不影響已寫的條款方向。

- spec 位置:S12 條款與預期值表。
- 引句:「樹裡有版控的檔跟起點不同、或起點提交變了時 應 收掉舊樹另開新的」
- 問題:
  - 預期值表只有「樹被改髒」那一列。「起點提交變了」、「`git status` 跑不起來當不乾淨」、「各階段暫存檔用前重寫」都沒有列。
  - 做法裡也沒有針對 `--keep-worktree` 共用樹的列(見 F2)。
  - 取不到絕對路徑那個機制,〈依據來源〉24 列裡沒有對應列,第 501 列只管索引不完整。
- 測試名 `t_guard_kill_shared_tree` 放在 guard-kill 家,歸屬沒問題。
- 佐證:file: `scripts/lumos:33748` 到 `33812`(目前每組都 `rev-parse HEAD` 取 `ghead`,沒有樹重用的前例)。

最嚴重等級 major,blocking 共 1 條(F1)。
