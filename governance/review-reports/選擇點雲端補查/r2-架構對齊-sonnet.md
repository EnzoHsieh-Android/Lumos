severity: minor

整體沒有踩到模組邊界或分層的硬問題。下面三條都是落點與一致性的小處。本席只讀程式,沒有實跑,臨時目錄也沒用到。

### F1 落點少一篇:安裝時記來源提交屬於安裝與更新那篇
severity: minor
blocking: 否
引句:「代碼審技能的選擇點章、指令參考、規格閘與檢查總表兩篇筆記。」
file: `scripts/lumos:46763`
- **證據**:`_vendored_manifest_write` 是安裝與更新寫 `.lumos/vendored.json` 的地方。`Systems/lumos-cli-lifecycle` 的 responsibility 寫明「負責…安裝、更新、初始化…以及把工具檔複製進消費專案」,`about_code` 含 `scripts/lumos`(該筆記第 8、146–148 行)。`Systems/專案檢查總表` 則明寫「不負責安裝工具檔」。
- **會怎樣**:計劃的 `lands_in` 和「跟著改的說明」都只列規格閘與檢查總表。`source` 這一格的意思(記什麼、何時記空字串、雲端靠它取規則檔)可能寫進不管安裝的筆記,改安裝流程的人看不到。
- **最小修法**:`lands_in` 加 `Systems/lumos-cli-lifecycle`,跟著改的說明一併列入。不需要新開一篇。

### F2 健檢那一步的單一來源沒寫明
severity: minor
blocking: 否
引句:「健檢印同一份內容給既有專案:條件是有流程檔、宣告了平台、沒有這一步。」
file: `scripts/lumos:90491`
- **證據**:現有健檢要貼給既有專案的步驟,都是主程式裡的常數(`_DRIFT_CI_STEP` 在 `scripts/lumos:90469`、`_REVIEW_CI_STEP` 在 `:90491`),靠測試比對另一份並真的跑一次。新專案範本是 `scripts/new_project.py:192` 的 `ci_text` 讀 `configs/new-project/ci/*.yml`。主程式裡沒有任何地方讀 `configs/new-project`。
- **會怎樣**:「同一份」有兩種做法。照先例是常數加範本兩份,用測試鎖住一致。另一種是健檢去工具庫讀 yml,這是專案裡目前沒有的做法,工具庫不在的機器也印不出來。
- **最小修法**:〈接線〉寫明照先例:主程式放一個常數,範本放同樣內容,`t_choice_ci_doctor_hint` 比對兩者逐字相同。

### F3 雲端的訊息仍會自稱「推送前」,不在四件不同的事裡
severity: minor
blocking: 否
引句:「場合是 ci 時只有四件事不同:範圍、時限、不認略過也不寫帳、下一步的說法。」
file: `scripts/lumos:118312`
- **證據**:`_ChoicePushRun.P = "[spec-gate 推送前]"` 寫死。〈待看〉那段 `_choice_push_watch`(`:119425` 起)也寫死同一個前綴。擋下帳的說明寫「選擇點推送前擋下」(`:118723`)。
- **會怎樣**:照字面實作,雲端流程的輸出每一行都掛 `[spec-gate 推送前]`,跟指令名 `choice-ci` 和同在雲端跑的其他幾步對不起來。看紅燈的人會以為是本機掛鉤的輸出。
- **最小修法**:把「訊息前綴與場合字樣」列成第五件,跟「下一步的說法」由同一支照場合給的函式產生。

## 看過沒問題的
**①模組邊界與分層**
- 判定直接走 `_choice_push_round` 加場合值。現有 `site` 已有 `push`、`pass` 兩值(`scripts/lumos:104681`、`:118800`),沿用同一條路,沒有另寫第二份判定。
- 實作時要注意 `_choice_push_event` 用 `site != "push"` 會照寫帳(`:118250` 附近)。計劃已寫「不寫帳」,不另報。
- 不掛在 `code-loop check` 底下:理由成立,`_codeloop_ci_doctor_lines`(`:90524`)就是靠 `code-loop check … --diff` 字串判有沒有接。

**②有沒有第二種做法**
- **版本記錄**:`vendored.json` 加一格 `source`,讀者 `_vendored_state` 只取 `files`(`:46795` 附近),相容的說法屬實。專案裡沒有其他「記工具庫提交」的機制可沿用;`update --dry-run` 只印短編號(`:47240`),不落檔。
- **語法樹工具版本**:目前釘在 `.github/actions/test-tools/action.yml:17`。計劃改成 `VERSION` 單檔並讓 Lumos 自己也讀它,仍是一份來源。實作時該檔第 1 行「只寫這一份…升版只改這裡」的註解要跟著改。
- **主線認法**:用 `_note_reread_mainline_names`,跟 `_es_judge`(`:75751`)相同。起點仍走 `_push_range_start`,沒有另算一套。
- **流程步驟**:空的 before 換 40 個 0、自己補 `origin/HEAD`,跟 `_DRIFT_CI_STEP` 同一寫法。
- **時限**:現有雲端放寬先例是秘密掃描的 `_SS_CI_BUDGET`(`:73446`)。這裡用總時限加倍數,屬同一類常數,沒有新的設定機制。
- **不認略過**:跟 `secret-scan --ci` 相同(`cmd_secret_scan` 的說明)。
- **規則檔位置**:用現成的 `LUMOS_HOME`,`_kt_toolchain_root`(`:53441`)本來就認它。

**③命名、參數、離開碼、訊息**
- `--diff`、`--push-remote`、`--pushed-ref`、`--repo` 與 `drift check`、`evidence check` 一致。
- 離開碼 0、1、2 與 `evidence check`、`ci-range` 一致。
- 雲端模式既有先例多是在原指令加旗標(`secret-scan --ci`、`doctor --ci`)。這裡另開 `choice-ci` 說得通:`choice-points` 是唯讀列表,`choice-kill` 會跑測試,兩者加旗標都會改掉本意。
- 訊息三段式:〈下一步的說法〉表有原因與下一步,除 F3 外沒看到不一致。

**④落點**
- `Systems/規格閘` 是選擇點那一道的家,`Systems/專案檢查總表` 管 `scripts/new_project.py` 的雲端步驟列,兩篇都對。缺的一篇見 F1。

**附帶的合約與事故節點**
- `Systems/規格閘`:參考資料列它 0 條合約。它的 WHY「查不成就擋」「治理帳與放行檔只讀被推版本」計劃照走,不影響。它的 PITFALL(案例數不等於測試數、ERROR 節點、運算子優先序、總時限停在配方之間、放行行的抽樣種子)都在沿用的判定裡,這份計劃不改,不影響。
- `Systems/專案檢查總表`:WHY「登記表是一份資料」,計劃在 `_CI_STEPS` 加一列,照它走。RULE「總表不說已生效」不受影響。PITFALL「拿現在的檔替以前的結果作證」也不受影響,新增列仍只看字面有沒有那一步。
