severity: major

以下對照的是工作樹的 `scripts/lumos`(95243 行)、`scripts/hooks/pre-push`、`scripts/hooks/claude/stop-lint-hook.py` 與各家節點。這份設計大方向跟既有做法一致:閘名登記、`lint-waive` 前綴放行、離開碼 0/1/2/3、環境變數關閘、掛鉤叫可信來源的 lumos。有兩處引入了第二種做法,另有五處小的不一致。

## 1. 分層與依賴方向

大部分對齊。

- 新增的第七道放在 `_codeloop_guard_verdict` 的安全證據之後、其餘之前,結構跟既有兩道一樣:一支 `_codeloop_*_step`,回帶 `reason_kind` 的 dict。file: `scripts/lumos:91426`(安全證據那一道)、file: `scripts/lumos:91401`(端到端那一道)。
- 回合結束由掛鉤叫 `lumos <子指令> --worktree`,不直接叫函式。file: `scripts/hooks/claude/stop-lint-hook.py:414`。
- 抽出 `_lint_wt_pairs` 的取清單段共用、不另寫一份,這個做法是對的。file: `scripts/lumos:46595`。
- `lint-new` 已有 `--json`、`--budget`、`--pgid-file`、`--since`。計劃寫的 `secret-scan --worktree --since` 沒提 `--json`、`--budget`、`--pgid-file`。掛鉤的「最後一行是結果 JSON」判法靠 `--json`,逾時收尾靠 `--pgid-file`。這是描述不完整,下面第 3 問的第一條會用到。

## 2. 命名與錯誤處理

結構對,有四處小不一致。

- 對齊:
  - 設定鍵 `secret_scan.gate` 與 `budget_sec` 跟 `lint_new` 區塊同形。file: `scripts/lumos:48080`。
  - `LUMOS_SKIP_SECRET_SCAN` 只認 1,跟 `LUMOS_SKIP_LINT_NEW` 一樣。file: `scripts/lumos:46700`。
  - 離開碼 0/1/2/3 跟 `lint-new` 同形。file: `scripts/lumos:45900`。
  - 消毒用 `_out_clean`,放行走 `lint-waive`,新閘名登記 `_KNOWN_GATES`。file: `scripts/lumos:22866`、file: `scripts/lumos:18687`。
- 不對齊(minor):
  - 掛鉤吃的 JSON `status` 與 `unchecked_kind` 欄位沒定義。計劃自創「沒掃/沒檢查/沒有要掃的/關掉」四種說法,對不到既有的狀態詞 `not-checked`、`env-unavailable`、`off`、`no-files`。掛鉤的 `_unchecked_kind` 與 `status == "off"` 判法就是讀這些詞。file: `scripts/hooks/claude/stop-lint-hook.py:401`、file: `scripts/lumos:45856`。
  - 放行事件的 `extra` 欄位。既有的前綴放行(`kt-situation:`、`choice:`)記帳時都帶 `scope`,`secret:` 沒寫。`_lint_waive_origin` 的終端提示也只認那兩個前綴,`secret:` 會被印成「這條新增告警」。file: `scripts/lumos:47103`、file: `scripts/lumos:46990`。
  - 設定區塊名 `secret_scan` 跟主線既有的證據種類 `secret_scan` 同名不同意。file: `scripts/lumos:7457`、file: `scripts/lumos:7517`。
  - 「擋下:」那一行的出口。既有慣例是單一出口 `_say_block`。計劃只講「擋下訊息」,沒說走它。file: `scripts/lumos:22880`。這一項只列觀察,不計入不對齊。

## 3. 第二種做法

### 一、另寫一支開外部工具的函式(不對齊)

severity: major
blocking: 是
引句:「開程序要新寫一支小函式」

計劃自己承認要新寫開程序的函式,理由是 `_kill_run` 走殼層、`_lint_spawn` 丟掉錯誤輸出。但主線已有兩套開程序的做法:
- `_kill_run`。file: `scripts/lumos:29532`。
- `_lint_spawn`。file: `scripts/lumos:47471`。

`_lint_spawn` 已經被擴過一次,加了 `argv` 參數,`_choice_sg_run` 就用它跑 ast-grep。file: `scripts/lumos:84379`。

新函式會少掉 `_lint_spawn` 附帶的三樣東西,計劃都沒提:
- `_lint_wt_register` 的群組登記,以及 `_lint_wt_begin` 裝的 SIGTERM 收尾。file: `scripts/lumos:46458`、file: `scripts/lumos:46517`。
- `RLIMIT_FSIZE` 上限。file: `scripts/lumos:47450`。
- 登記表裡的 `work` 與 `temps`,收掉暫存目錄用。計劃的暫存目錄裡有快照與報告,報告內有提交者姓名與信箱。

掛鉤逾時時的流程是:先對子程序送 SIGTERM,過寬限期再 SIGKILL,收不到登記的工具群組。秘密掃描的 gitleaks 若沒登記,逾時後會變孤兒,快照目錄也不會被清。

比較省的做法是給 `_lint_spawn` 加兩個選用參數:錯誤輸出檔、要拿掉的環境變數。

### 二、第四套推送範圍算法(⚠ 既有做法本身就不一致,交編排者)

severity: major
blocking: 是
引句:「git rev-list <本機那一筆> --not --remotes=<遠端名>」

主線已經有三套推送範圍,掛鉤註解自己寫明並掛了一篇收斂 Issue:
- `_lens_push_base`。file: `scripts/lumos:75761`。
- `_push_range_start`,帶 `--push-remote` 與 `--pushed-ref`。file: `scripts/lumos:75870`。
- 掛鉤的 `_range`、`_hrange`、`_brange`。file: `scripts/hooks/pre-push:548`。

計劃的「這個遠端還沒有的提交」是提交集合,不是 `起點..終點`,也要新增一個傳遠端名的參數,是第四套。

計劃的〈自建的機制〉最後一列給了實測理由(別人已推的舊秘密會擋到我的推送),這個理由站得住。但計劃沒有:
- 提到那三套與收斂 Issue。
- 說明這一套不納入收斂,或之後怎麼併。

接手的人會在四套之間猜。我不硬判是不是 major,請編排者裁。要留的話,至少該在計劃裡寫明理由與併入條件。

### 三、推 tag 時叫秘密掃描的接法沒定義(不對齊)

severity: minor
blocking: 否
引句:「推 tag 時掛鉤現在只叫安全證據那一道,這裡加叫秘密掃描。」

tag 路徑現在是 `code-loop check --security-only`,規矩是任何非 0 都當擋下。file: `scripts/hooks/pre-push:719`、file: `scripts/hooks/pre-push:714` 的註解。

秘密掃描的「沒檢查」離開碼 3 必須放行,兩邊矛盾。計劃沒說是擴 `--security-only`(名字會變得不實)、另開旗標,還是直接叫 `lumos secret-scan`。也沒提 `pp_cl_reason` 的原因對照表要加一個種類,而且有雙向守衛測試。file: `scripts/hooks/pre-push:169`。

### 其他觀察(⚠ 計劃沒寫,未計入)

- `osv-sarif` 怎麼找工具、怎麼處理逾時沒寫。同類的 `cmd_dotnet_sarif` 是 `shutil.which` 加 `subprocess.run`,沒有 `_lint_wt_resolve_tool`。file: `scripts/lumos:72563`。實作時可能出現「找工具」的第三種寫法,這一支該先對齊哪一邊,計劃應先定。
- 版本比較沒指名函式,主線已有 `_semver_parse`。file: `scripts/lumos:49165`。

## 4. 落點合不合理

severity: minor
blocking: 否
引句:「補 WHY 與 PITFALL」

既有家節點裡,三篇各對得上一部分:
- `pitfalls-lint-adapter`:管 SARIF 轉接與放行檔。`osv-sarif`、`deps_gate`、`Directory.Packages.props` 落這裡合理。它的 responsibility 寫「四支轉接」,要改成五支。
- `bound-tests-gate`:管掛鉤的閘順序。掛鉤那段落這裡合理。
- `回合結束寫法檢查`:現在寫「收工時呼叫 lint-new」。多叫秘密掃描時,responsibility 要跟著改。

有兩處不合理:
- `lumos secret-scan` 本體沒有家。它有版本檢查、對照樣本、自己算指紋、範圍算法,這些既不是新增告警閘的檢查工具那一半,也不是「閘在代碼審檢查裡的順序」。`pitfalls-code-loop` 沒寫 responsibility,又有 20 行 KEY,再往裡塞會更亂。
- 計劃只寫「補 WHY 與 PITFALL」到四篇,等於同一件事的脈絡散在四處。比較順的是開一篇新的 Systems 節點(例如叫秘密掃描閘),用 `lumos new system <名> --code scripts/lumos --responsibility "…"`。其他幾篇只放連結與各自的接點。
- 最接近的兄弟是 `Systems/安全證據閘`,它也管「code-loop check 的安全證據那一道」與 tag 路徑。計劃只把它放在連結,沒放進 `lands_in`。兩道怎麼各判各的(範圍 3 最後一條)應該在新節點與安全證據閘兩邊各留一個指向對方的連結。

這一題只算一條 minor,因為「家」的規則本身(`scripts/lumos` 被 279 篇列為牽連)讓「哪一篇是家」不好判。

---

不對齊共 7 條,其中 major 2 條

主要發現
- 另寫一支開外部工具的函式(上面 3.一),會漏掉收尾登記,掛鉤逾時時可能留孤兒與暫存目錄。
- 第四套推送範圍算法(上面 3.二),請編排者裁。

預檢紀錄裡已列的:第 4 項名字撞用、第 5 項放行提示文字,這裡都又被對照出來,分別是第 2 問的第三、二條。

我沒有建立任何暫存檔,所以沒有要刪的暫存目錄。
