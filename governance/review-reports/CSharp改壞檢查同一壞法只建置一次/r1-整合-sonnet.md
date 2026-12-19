severity: major

## i1 〈範圍〉6 的同步清單漏了會變成錯的說法
severity: major
blocking: 是 設計落地後工具會自己改寫使用者的指令,但手冊與筆記裡至少四處白紙黑字寫「工具不改寫指令」,清單沒列,會變成給人看的錯誤說明。
- spec 段落:範圍 6(說明同步)
引句:「C# 慣例 skill〈選擇點〉節補一句與關掉的環境變數。」
- 照字面只在手冊補一句,舊句子原樣留著。以下各處落地後都不對:
  - C# 慣例手冊那句「工具不改寫這條指令,暖身、基準、每個壞法跑的都是它」。壞法那次可能被插入 `--no-build`,與它直接矛盾。
  - `Systems/guard-kill` 的 WHY「用環境變數打開、不改寫使用者的指令」,清單只說「補一段與一條 WHY」,沒說要改這句。
  - 舊計劃 `Projects/CSharp選擇點回指_計劃` 有四處:
    - 範圍 3 第 122 行的「工具不改寫使用者的 `run_cmd`」。
    - 範圍 6 第 194 行的「不另跑一次建置當暖身」。這句沒被清單點名(清單只提「不另跑建置」「擋 `--no-build`」兩種講法)。
    - 第 263 行的「跑的只有使用者設定的 `dotnet test`」。
    - 依據來源表第 280 行的「工具不改寫使用者的測試指令」。
  - 清單也沒提環境變數的落腳處。`LUMOS_SKIP_CHOICE_MERGE` 與 `LUMOS_SKIP_CHOICE_INFECT` 同列在 `06-代碼審與推送.md` 第 23 行的 choice-kill 指令列;`lumos-code-loop/SKILL.md` 第 17 行也列了 `LUMOS_SKIP_CHOICE_MERGE`。`LUMOS_SKIP_CHOICE_CS_REUSE` 沒有落到這兩處,想找關閉開關的人查不到。
- 佐證:
  - `/Users/enzo/harness/lumos-cs-build-once/skills/csharp-idioms/SKILL.md:620`
  - `/Users/enzo/harness/lumos-cs-build-once/docs/lumos-toolchain-knowledge/Systems/guard-kill.md:97`
  - `/Users/enzo/harness/lumos-cs-build-once/docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:122`
  - `/Users/enzo/harness/lumos-cs-build-once/docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:194`
  - `/Users/enzo/harness/lumos-cs-build-once/docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:263`
  - `/Users/enzo/harness/lumos-cs-build-once/docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:280`
  - `/Users/enzo/harness/lumos-cs-build-once/skills/lumos-project-notes/commands/06-代碼審與推送.md:23`
  - `/Users/enzo/harness/lumos-cs-build-once/skills/lumos-code-loop/SKILL.md:17`

## i2 沿用失敗後的重跑沒有「要不要停」的檢查
severity: minor
blocking: 否 只讓中斷反應變慢,不影響判定結果。
- spec 段落:範圍 3
引句:「其他(沒有結果檔、結果裡一筆都沒執行):記號清成空,用原指令再跑一次,判定只看原指令那一次。」
- 這次改動讓壞法這一段最多變成兩次 dotnet 呼叫(沿用一次加重跑一次),設計沒說兩次之間要不要查 `should_stop`。
- 照字面實作:收到第一個中斷訊號時,若剛好在沿用那一次之後,還要等重跑跑完(最長一個壞法逾時上限)才停。
- 既有筆記已把「一個配方多次 dotnet、中間沒查停止」記成過去的缺陷並補了檢查(`_choice_cs_stop_check`)。
- 這裡檔案還處在壞版狀態,如果在重跑前丟 `_KillHalt`,要先還原。設計沒寫順序。
- 佐證:
  - `/Users/enzo/harness/lumos-cs-build-once/docs/lumos-toolchain-knowledge/Systems/guard-kill.md:101`
  - `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34696`(`_choice_cs_stop_check`)
  - `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35115`(壞法呼叫點,還原在呼叫之後)

## i3 RETIRE-IF 與 REVISIT 要看的訊號,現有的帳看不到
severity: minor
blocking: 否 不影響執行行為,只是撤除條件沒有觀測來源。
- spec 段落:〈實務隱患〉REVISIT 與 RETIRE-IF
引句:「REVISIT:2027-03-05 量治理帳 C# 壞法事件的每筆耗時,看沿用之後還慢不慢」
- 治理帳只有整次 run 的 `secs`、`base_secs`、`ran`(`gov --stats` 的每壞法淨秒數就是這樣算出來的,且不分平台)。`cmd_guard_kill` 把每次 dotnet 的耗時丟掉(`_me`),事件列沒有每筆耗時。
- 帳裡也沒有任何欄位記「這一列有沒有沿用」或「沿用失敗重跑」。所以 RETIRE-IF 寫的「沿用判存活、關掉重跑判殺掉的回報」與〈回退〉的訊號「重跑次數多到比關掉還慢」,都沒有資料來源。設計沒說靠什麼看到,也沒說要加欄位。
- 另外,〈為什麼〉說「跟舊計劃同一天回頭看」(2027-03-05),但舊計劃裡專門談合併快篩 dotnet 版的 REVISIT 是 2027-02-08(第 271 行)。
- 佐證:
  - `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35116`(`_me` 被丟棄)
  - `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:23336`(帳的欄位白名單)
  - `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:22315`(`gov --stats` 的淨秒數算法)
  - `/Users/enzo/harness/lumos-cs-build-once/docs/lumos-toolchain-knowledge/Projects/CSharp選擇點回指_計劃.md:271`

## 已查過、無發現
- 其他呼叫端:
  - `_ChoiceCsRun` 只在 `cmd_guard_kill` 建立(`scripts/lumos:35022`)。
  - 合約測試閘走 `_cs_trx_run`,不經 `_ChoiceCsRun`,不受影響。
  - `situation-rule` 是單一配方、單一測試,不會觸發沿用,所以也不受影響。
  - 平行子程序、`--keep-worktree`、`--only` 各自有獨立的物件與工作樹,記號不會外洩。
- 合併快篩:舊計劃〈不做〉第 229 行確實寫了 C# 第一版不做。Gradle 的合併快篩確實存在於 `Projects/選擇點變異加速_計劃`。
- 逾時:
  - 沿用那一次不編譯,卻用含暖身耗時的較寬上限,只會比較寬鬆,沒有別的副作用。
  - 重跑那一次依剩餘總時限重算,總耗時不會超過 `deadline`(下限 1 秒除外)。
- 關掉環境變數(只認 `1`,與 `LUMOS_SKIP_CHOICE_MERGE` 同寫法)時,新入口不插旗標、不改指令,呼叫次數與關掉前相同。
- 「使用者原話」與「協調者的理解」在〈需求原話〉裡分得清楚。
