severity: minor

**整合席結論。** 〈連帶要改的既有守衛與文件〉的數字、字面、檔名我都對過 repo,沒有發現漏列會讓推送或 CI 翻紅的項目。下面四條都是「實作者會多繞一圈」的缺口,都不改變設計。

**已核對、對得上的項目(已讀,無 finding):**
- 掛鉤註解:`file: scripts/hooks/pre-push:90` 與 `:118` 現寫「11 道閘裡的 10 支 lumos 呼叫」與「全套測試之前的 11 道閘」,加一道後 12 與 11 正確。
- 「中斷就停」清單目前 13 筆,`pp_stop_if_signaled "` 呼叫 13 行,加一筆各 14,`t_prepush_interrupt_stops_every_gate` 的等量檢查仍成立。
- `file: .github/workflows/ci.yml` 的 `gh release download` 目前 prep 3 個加 shards 3 個共 6 個,加 oasdiff 後 8 個,「各三支改各四支」「下面四步改五步」都對。
- `_CI_TEST_TOOL_STEPS` 目前 4 支。`file: scripts/test_lumos.py:94339`。
- 頂層指令數:`lumos --help` 的 choices 實數 106,加一為 107。寫死 106 的活文件為 `ARCHITECTURE.md` 3 處、`skills/lumos-project-notes/reference.md` 2 處(120、1267 行),與 spec 一致。
- 指令總目錄:`INDEX.md` 實測 4498 字(上限 4500),`t_command_index_complete` 掃全部子檔,只在 06 加列可過。
- 放行檔讀寫點:`_lint_waivers_split` 的呼叫端(47775、47828、47847、60910)與兩個測試端(159563、188962)都在清單裡。
- 分流與登記:`_KNOWN_GATES` 與 `_GOV_LOCAL_PAIRS` 的寫法、`t_gov_split_pairs_drift` 找字面的規則,都與 spec 描述一致。
- 度量文法:RETIRE-IF 的 `度量 contract-diff.skipped-env >= 10 近8週` 符合 `_SLOT_METRIC_RE`。
- 簽過名的檔:`-k t_lumos_content_diffs` 能前綴比對到既有測試。
- 抽共用造成的舊名包裝問題:r3 已改成不抽共用,不適用。

**N1**
severity: minor
blocking: 否。語意不變,只是落地順序少寫一個前置,實作者推送時當場會發現。
- 位置:〈連帶要改的既有守衛與文件〉第 11 項、〈落地順序〉。
- 問題:spec 承認本機沒裝 oasdiff 跑全套會因跳過數超標而紅,但沒寫誰來裝、裝哪版,落地順序還寫「沒有前置等待」。
- 實查:`oasdiff` 不在這台機器的 PATH 上(只有 gitleaks 在 `/opt/homebrew/bin/gitleaks`)。
- 後果:第一步(CI 守衛加真工具測試)推 main 的本機全套會紅。

引句:「本機沒裝 oasdiff 跑全套也會因跳過數超標而紅,跟秘密掃描對 gitleaks 一樣。」
引句:「秘密掃描已在主線,要叫的函式都在,沒有前置等待;不抽共用,秘密掃描不改。」

file: `scripts/test_lumos.py:126`(`EXPECTED_SKIP_MAX` 預設 0)、`scripts/test_lumos.py:52097`(沒帶 `-k` 且跳過數超標就判紅)

**N2**
severity: minor
blocking: 否。
- 位置:〈連帶要改的既有守衛與文件〉第 1 項。
- 問題:`t_prepush_next_step_is_the_call_the_gate_ran` 的 `gates` 元組加一列,前提是它的假 lumos 帶 `add_parser("contract-diff"` 註冊字樣,否則掛鉤不會叫那一道。這個測試用的是 `_ss_ppc_repo()`,不是中斷測試那一路。
- 實查:`_ss_ppc_repo()` 只追加 `_SS_PPC_REG`(只有 secret-scan 字樣)。spec 只在講中斷測試時提到補註冊字樣。
- 風險:若實作者直接把 contract-diff 字樣併進 `_SS_PPC_REG`,會影響另外 8 個 `_ss_ppc_repo` 呼叫端(含 `reg=False` 的「太舊」提醒測試)。spec 沒說註冊字樣常數放哪、這個測試怎麼補。

引句:「`t_prepush_next_step_is_the_call_the_gate_ran` 的 `gates` 元組加 `("contract-diff", {"FAKE_RCS": "contract-diff:1"})`」

file: `scripts/test_lumos.py:91592`(`_ss_ppc_repo()`)、`scripts/test_lumos.py:188719-188728`(`_SS_PPC_REG` 與 `_ss_ppc_repo`)

**N3**
severity: minor
blocking: 否。
- 位置:〈範圍〉8 與 lands_in。
- 問題:plan 的 `related` 列了 Issue「推送前其他閘的範圍在合過主線時會多算」,但落點與範圍 8 都沒寫要不要補它。
- 對照:秘密掃描那份計劃有明寫「已補一段」,記它為什麼另算。
- 這道閘的差別:它是 `_push_range_start` 的新消費者,而且用法特殊(舊值刻意給全零、自己處理 c 路)。這個 Issue 在追蹤各閘怎麼算範圍起點,不補就掉出追蹤。

引句:「只用既有函式的實際行為,不新寫算法:」

file: `docs/lumos-toolchain-knowledge/Issues/推送前其他閘的範圍在合過主線時會多算.md`(〈推送前掃秘密那一道為什麼另算一個集合〉那一節是先例)

**N4**
severity: minor
blocking: 否。
- 位置:〈範圍〉8。
- 問題:新節點只寫了 `about_code`,沒寫 `responsibility`。專案鐵則 5 要求 `lumos new system <名> --code <檔> --responsibility "<負責什麼、不負責什麼>"`,`scripts/lumos` 與 `scripts/hooks/pre-push` 都是被很多節點管的檔,不寫負責範圍會被 S8–S10 唸。
- 對照:`Systems/secret-scan` 寫了負責範圍。

引句:「新開一篇 Systems 節點 contract-diff 管這道閘(about_code:`scripts/lumos`、`scripts/hooks/pre-push`)」

**N5**
severity: minor
blocking: 否。
- 位置:〈範圍〉5 的放行檔讀寫點清單。
- 問題:清單把測試端要改的點只列了兩處,但 spec 同時要改 `_lint_waive_ack` 的 `left`、`kind` 文字。
- 實查:既有 `t_lint_waive_ack_all_skips_secret`(S78)會逐字斷言這兩段輸出。它要求「剛好一行含『秘密掃描』與 `--ack`、含『2 筆』、不含 `--ack --all`」,問句要含「秘密掃描」。
- 缺口:spec 沒列這支,改字樣時要自己想到。

引句:「`n_left`、`left` 那一行與 `kind` 字樣跟著改成兩類都講得出。」

file: `scripts/test_lumos.py:189016-189040`

**固定席節點逐條判:**
- `Systems/bound-tests-gate`:不影響。它的 ★INVARIANT★ 管的是 `code-loop check` 逐支真跑合約綁的測試,這份設計不碰那條流程,只在兩條 WHY 上用 `lumos summary-line` 改數字(八道改九道、11 改 12)。`about_code` 已含 `ci.yml`,CI 加裝步驟的家也在這。
- `Systems/reversibility-governance-ledger`:不影響。只是 `_GOV_LOCAL_PAIRS` 加兩對,`t_gov_split_pairs_drift` 照字面找寫入點,spec 已要求寫成字面。這篇沒寫負責範圍,是既有狀態。
- `Systems/pitfalls-lint-adapter`:不影響既有行為。`_lint_waivers_split` 新增第五份且前四份順序不動,`[3]` 取秘密掃描的呼叫端仍對。
- `Systems/csharp規則包`、`Systems/每輪修補差異派工`:只涉及文件(`checks-catalog.md`、`SKILL.md` 半句、06 指令頁),不影響行為。06 的家已在後者的 `about_code`。
- `Systems/room-guard`、`Systems/test-guard`:只是被引為「用分岔點而非推送起點」的先例,設計沒碰它們的行為。
- `Systems/secret-scan`:spec 明言程式一行不動,只加一句連結。

最高等級:minor;blocking 共 0 條
