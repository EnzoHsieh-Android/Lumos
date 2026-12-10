# r3 折入結果(改稿代理交回原文)

r3 折入規格六組(A1~A7、C1/B5/I2、C2~巢狀深度、RB1~RB4、B1/R1~R3/C4)都已改進計劃檔。自查四項全過,只有一處預期中的例外(見下)。

**自查結果**
- `lumos lint` 回 0 問題。
- `spec-gate` 回 rc0。10 條條款都綁了測試名,但那些測試還沒寫,所以逐條回報「程式碼裡找不到這個名字」,條款狀態是「綁了 0」。
- `refcheck` 的 missing 是 0。
- `prose-lint` 一開始抓到一處「之類」,已改掉,現在沒有模糊措辭。
- 全文搜「各建各的」「改它要重審」「cs_items_total」「多認這兩句」,只剩〈審計修正紀錄〉的原句引用。例外有兩處:「還沒合進主線」留在〈落地順序〉講開工前提的那句,「改它要重審」也出現在〈審計修正紀錄〉r2 舊條目。
- 計劃檔現在 392 行(改前 364),條款 10 條,預期值表 45 列(新增 6 列),改前我沒數過列數。

**每組改了哪幾處**
- **組一 第二種做法**
  - A1:範圍 1〈借什麼、不借什麼〉改成抽出共用函式 `_cs_trx_run`,刪了〈分工〉與「各建各的」。兩邊差異只剩參數:上層目錄、前綴、`started`、`read`、`read_nonzero`。落點寫成子三實作分支 rebase 之後在那個分支做,選擇點那批不另改,既有 `t_cs_choice_*` 要照綠。
    - 連帶改了摘要、PRIOR-ART、跑法、只讀一次、〈依賴項〉、〈落地順序〉、〈要人裁〉第 1 列(依據來源那列)、〈回退〉(共用函式留著)、S6 條款與一列預期值,以及範圍 2 的 guard-kill 那句。
  - A2:兩句 `no-reader` 併進 `_ENV_MISSING_WHYS`,推送前那處判斷不動。判逃逸的函式名改成 `_spec_gate_push_one`,範圍 1、讀者清單、S10 一起改。
  - A3:刪 50 條與 `cs_items_total`,改成整行超過 4096 位元組就從清單尾端丟、記 `cs_items_truncated`。
  - A4:`hints`、`cs_reason_codes`、`non_cs_unproven` 各寫一句不沿用既有欄位的理由。
  - A5:`TreatNoTestsAsError` 偵測合成一支共用判斷,寫明選擇點那批原本 `=false` 也提醒的行為會變。
  - A7:「走判定表」只認語言表那一列。`_RAN_EVIDENCE` 不加 `read_results`,`_ran_evidence_check` 的防呆改依語言表判。S2、S5、S7、預期值表一起改。
- **組二**:靜態判紅不進 `cs_items`、不帶原因碼。S5 加一句,預期值表加一列。
- **組三**
  - `hints` 在 `red`、`unfilterable` 分支也印,S8 新增一列指定夾具落在 `red`。
  - `no-match` 加「或結果夾裡的檔不是 VSTest 結果檔」。
  - `no-reader` 修法分兩句(S10 與預期值表對齊)。
  - 〈落地順序〉改成按內容指〈到期重看〉那一行。
  - 巢狀過深的 `over-limit` 改講「結果檔結構異常」,預期值表補一列。
- **組四**
  - 範圍 2 與〈回退〉補了兩篇筆記、CHANGELOG、兩句常數與 `_ENV_MISSING_WHYS` 那步、三個呼叫端、`t_cs_choice_run_env`(改測試檔要先簽)。
  - 單一平台出口加上 `guard kill` 對該平台回 2,〈不做〉對齊。
  - RETIRE-IF 與〈到期重看〉補跳過出口事件、`red-advisory`、連兩次 0 筆就交人裁。
  - fail-closed 範圍寫窄,補選擇點整批撤掉會丟 `NameError`、〈回退〉順序是硬規定,以及不加程式防呆的理由。
- **組五**
  - B1:〈依賴項〉寫 `_choice_trx_read` 已接 `LookupError`。我用 `git show csharp-l2-2026-12:scripts/lumos` 自己也核對過。
  - R1:S6 同時跑那列改成「超過一天才收,一天內留著」。
  - R2:取捨寫進〈實務隱患〉。
  - R3:「不暖身」的理由改正,補出口 `LUMOS_TEST_TIMEOUT` 與 `LUMOS_SKIP_FIX_CHECK`。
  - C4:平台根在 repo 外時寫原字串,〈實務隱患〉補「本機路徑不進版控帳」。
- 〈審計修正紀錄〉加了 r3 一段,含授權代裁與破例開 r4 的那句。

**預期值表變動**
- 新增 6 列:S5 截斷(取代 60 條那列)、S5 懸空加 `failed`、S6 `_cs_trx_run` 共用、S8 `red`/`unfilterable` 分支、S10 `no-reader` 推送前兩句、S10 巢狀 `over-limit`。
- 改動 7 列:S2、S5 repo 外平台根、S6 同時跑、S7 語言表缺列、S8 `=false`、S10 `no-reader` 四種原因碼、S10 推送前逃逸。

**規格沒講清楚或照程式做不到、我自己決定的地方**
1. A3 不能直接呼叫 `_gate_event_fit`。`_bound_tests_log` 不經 `_gate_event_build`,所以改成呼叫它底下的 `_gate_event_fit_drop(extra, key, size)`,`size` 量實際寫進帳的那一行。如果你要的是直接呼叫 `_gate_event_fit`,這段要改。
2. 巢狀深度的判法。`_choice_trx_read` 把 `_TrxLimit` 的訊息原樣當 `limits` 的鍵,所以我寫成「鍵不是單檔大小、合計大小,而是巢狀深度那句訊息」,細節留給實作。
3. C1 的 `lang`。我寫成「照原規則:同批有 C# 綁定進 `cs_items` 才帶」,只有靜態判紅時不寫任何 C# 欄位。
4. `_cs_trx_run` 的參數是我定的,回傳是 `_kill_run` 四個值加解析結果。共用的 `TreatNoTestsAsError` 偵測判斷名 `_cs_treat_no_tests_on` 也是我取的。
5. `t_cs_choice_run_env` 的斷言,我讀了 `cdd0f361d` 的測試,實際會翻紅的是說明與斷言裡「合約測試閘照改動前」那一項,計劃照這個寫。
6. A7 中,語言表沒有 C# 那列時走哪邊,我寫成由前面的 fail-closed 判定接住,不經 `_ran_evidence_check`。
7. 規格沒提、我沒動:架構對齊 F6(`lands_in` 漏 `Systems/規格閘`、`Systems/代碼審修正關卡`)。

**副作用**
- 跑 `spec-gate` 讓 `docs/.governance-log.jsonl`(`git diff --stat` 多了 3 行)與 `docs/.canary-log.jsonl` 出現修改,我沒碰。
- 臨時目錄 `/tmp/lumos-seat-work/CSharp綁定測試讀結果檔/改稿-r3` 已用字面指令刪除。
- 沒有動任何其他檔,也沒有提交、推送或碰其他工作樹。

計劃檔:`/Users/enzo/harness/lumos-csharp-l3/docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md`

## 編排者補記

- 規格漏列架構對齊 F6(A6,`lands_in` 漏兩篇):編排者用 `lumos append` 補 `Systems/規格閘`、`Systems/代碼審修正關卡`,〈審計修正紀錄〉r3 段加組六一行。
- 代理自行決定的七點收進 r4 審材,由 r4 席位看。
