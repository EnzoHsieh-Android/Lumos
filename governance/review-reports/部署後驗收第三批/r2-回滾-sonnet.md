severity: major

**審查摘要**:回滾鏡頭。我已讀完整份 spec,並對照 hook、`scripts/lumos`、`merge-claude-settings.py`、`_hookshared.py` 與第一批計劃的〈回退〉。

## 一、持久狀態與格式變更清單,以及新舊混跑

| 變更 | 舊版讀到新寫的 | 新版讀到舊寫的 | 退回要收拾什麼、收得掉嗎 |
|---|---|---|---|
| 清單頂層 `cluster_fallback` | 舊 lumos 的 `_dv_validate_checklist` 只檢查已知鍵,不認得的鍵不擋,所以舊 lumos 不報錯。舊 hook 根本不讀這個鍵 | 沒寫等於 false | 要逐個 checkout 拿掉。見 R3 |
| 收據多 `revisions` | 舊 hook 的 `_read_receipts` 只挑已知欄位,所以不讀、不報錯 | 沒有 `revisions` 的收據當舊版,只看時刻 | 7 天自清 |
| 待驗收多 `via`、`revisions`;`ts` 是基準時刻 | 舊 `_read_pending` 只認 `id`、`repo`、`ts`,其餘欄位無害。舊 hook 把它當一般指名待驗收,且它仍會擋 | 新版讀舊待驗收沒有 `via`,當讀指令那種 | `via: cluster` 的行要靠放棄或 7 天清。見 R1、R2 |
| `<會談>.cluster.json` 基準檔 | 舊版不碰;lumos 原本就有 `base.<h>.json`,檔名不衝突 | 壞或缺都當沒有基準 | 只剩 7 天清。見 R5、R8 |
| `--via-cluster` 旗標與放棄事件 `via_cluster` | 舊 lumos 的 argparse 沒有這個旗標,整個記帳呼叫失敗,擋下事件根本不進帳。放棄事件多一個 extra 欄位則無害,`_GOV_FIELD_TYPES` 只檢查已登記的鍵 | 新 lumos 讀舊帳沒有該欄,視為 0 | 帳是只增不改,收不掉,但也不傷人 |
| `ready-only` 加 `workloads` 的指名收據 | `_OK_RESULTS` 本來就含 `ready-only`,舊 hook 認。見 R7 | 同左 | 無 |

混跑的實況是,hook 是 `install` 時 `shutil.copy2` 出去的副本,而 PATH 上的 `lumos` 若是 symlink 就會隨 checkout 即時變。所以「新 hook 加舊 lumos」與「舊 hook 加新 lumos」都會出現在還原提交之後到重跑安裝之前的空窗。spec〈實務隱患〉版本不一致與〈回退〉已涵蓋「新 hook 加舊 lumos」(收據缺版本表就只看時刻、記帳失敗)。「舊 hook 加新 lumos」我實查也安全,舊 hook 會接受新 lumos 寫的指名收據。

## 二、Findings

### R1 〈回退〉第一條說「立刻整段停」,但已記下的叢集補記仍會擋
引句:「拿掉清單的 `cluster_fallback`(或設 false)叢集保底立刻整段停」

severity: major
blocking: 是(spec 宣稱的第一條止血路徑不成立,誤擋大量時沒有說得出來的快速止血)

- 拿掉開關只讓「收工讀叢集、補記」停止。已經寫進 `<會談>.pending.jsonl` 的 `via: cluster` 行不受影響。
- 實查 `_on_stop` 與 `_problems`:它們只依 `_gate_of`(`deploy_verify.gate`)過濾待驗收,完全不看 `deploy-checks.json` 的開關。spec〈做法〉對收據一節也沒說開關關掉後要忽略 `via: cluster` 的待驗收。
- 重現:會談 A 已因叢集補記被擋,同一批只擋一次,但下一批新的變化仍會擋。這時拿掉 `cluster_fallback`,A 之後每次收工只要待驗收還沒對到收據仍照擋。
- 所有已有補記的會談都得各自放棄,或把 `gate` 改成 `warn` 或 `off`。〈回退〉第一條沒有這一句。
- 佐證:`file: scripts/hooks/claude/deploy-verify-hook.py:1738-1750`(`_on_stop` 只過濾 gate),`file: scripts/hooks/claude/deploy-verify-hook.py:1548-1587`(`_problems` 不看清單開關)。

### R2 叢集補記擋下訊息教人「用放棄指令」,但預設放棄對多數目標用不了
引句:「這是收工時比叢集版本發現的,可能不是你部署的;不是就用放棄指令寫明」

severity: major
blocking: 是(誤擋大量時的逃生口比 spec 寫的慢得多)

- `cmd_deploy_waive` 不帶 `--pending` 時,只放棄 `_dv_explicit_nonprod` 的待驗收。判準是清單明寫 `production: false`。沒寫、或寫 true 的 namespace 都不算。
- 這些目標只能逐筆 `--pending <id>`,而且 `_dv_waive_hint` 明寫「正式環境放棄要先問人」。
- 叢集補記的本質就是「別人部署的」,偏偏最容易落在別人動過的正式 namespace。結果是一個無關的 agent 被擋在收工,而且要停下來問使用者。
- 大量誤擋時每個會談、每筆補記都要手動放棄。
- spec 沒說叢集補記是否放寬這條預設放棄,也沒說訊息要附帶 `--pending <id>` 的完整指令。
- 佐證:`file: scripts/lumos:48925-48933`(`_dv_explicit_nonprod`),`file: scripts/lumos:48942-48990`(放棄預設只命中非正式),`file: scripts/lumos:48993-49013`(`_dv_waive_hint` 正式環境要先問人)。

### R3 緊急止血只有「改各 checkout 的清單」,且 spec 明文不做全域開關
引句:「不做全機器的緊急開關:開關在各專案清單,拿掉那一行就整段停」

severity: major
blocking: 是(「關開關要改清單並提交嗎」的答案不完整,實際路徑比表面慢)

- 先答問題。hook 讀的是工作樹裡的 `.lumos/deploy-checks.json`(`_listed` 讀 `os.path.join(repo, ".lumos", ...)`),所以改檔存檔就生效,不必提交。這點 spec 沒寫明,應該寫。
- 但全域 CLAUDE.md 要求每個任務一個 git worktree,而 `repo` 是各自的根目錄。
- 實際問題是同一專案的其他 worktree、其他分支、別台機器各有一份清單,拿掉要每份改,或等合併後各自更新。提交進 main 的拿掉對尚未合併的功能分支、舊 worktree 無效,那些會談照樣每回合收工連叢集。
- 專案層另一個開關 `.lumos/config.json` 的 `gate` 同理,也是 per-checkout。
- spec 沒有環境變數、`~/.cache/lumos` 旗標檔之類的使用者層開關,也沒有說明為什麼放棄它(沒有〈要人裁〉記錄)。
- 〈回退〉只列「先拿掉各專案清單那一行」。

### R4 `gate=off` 的語意在「有待驗收檔」分支沒定義,〈回退〉卻拿它當整道關掉
引句:「`deploy_verify.gate` 設 `off` 整道關掉」

severity: major
blocking: 是(spec 宣稱的整道關閉在其中一條進入路徑上沒有規格)

- 〈做法〉進入一節的無待驗收檔分支用 `_consumer_root`,實查它在 `gate == off` 時回 None,所以該分支會關。
- 但有待驗收檔時 spec 寫「叢集保底用待驗收裡記的 repo 與事件 cwd 的 repo 的聯集」,沒有說對聯集裡 `gate=off` 的 repo 要略過讀叢集。
- 現有 `_on_stop` 的 `_gate_of(...) != "off"` 過濾發生在待驗收層,不涵蓋「從清單現讀目標、對叢集 `kubectl get`」這段新程式。
- 照字面實作,聯集裡 `gate=off` 的 repo 也會被連叢集。這正是當初「憑證外掛可能彈登入」的風險面。
- 〈做法〉也沒寫 `gate=warn` 時要不要讀(要讀,因為擋下才是被 warn 降級)。
- 佐證:`file: scripts/hooks/claude/deploy-verify-hook.py:1805-1819`(`_consumer_root` 只在 cwd repo 看 gate)。

### R5 基準沒有年齡上限,關了再開的第一次收工會把整段空窗的別人部署全補記
引句:「這個會談第一次收工只寫基準、不比。」

severity: minor
blocking: 否(誤擋可放棄,但這是回滾後再開啟的放大器)

- 觸發情境是緊急關掉開關之後再打開。基準檔 mtime 停在關之前。再開時第一次收工讀到「有基準」就比。
- 空窗期內(最長到 7 天懶清理)任何人的任何部署,都以舊 `ts` 補記並擋。
- 同一情境也出現在長時間閒置後 resume 的會談。「第一次才不比」只對沒有基準檔的情況成立。
- 建議的規格缺口是基準 `ts` 距今超過某個上限,就視同沒有基準、只寫不比。這個上限(或沿用 7 天)spec 完全沒寫。
- 佐證:`file: scripts/hooks/claude/_hookshared.py:54`(7 天靠 mtime 的懶清理,只在建立目錄時才跑)。

### R6 舊 lumos 會讓叢集擋下事件整筆不進帳,RETIRE-IF「零件即撤」會因量測失效而誤觸發
引句:「帶叢集補記的收工擋下事件是 0 件——撤掉叢集保底」

severity: minor
blocking: 否

- 〈帳〉一節承認舊 lumos 不認 `--via-cluster`、只記存活事件。實查 argparse 會直接 rc 2,連原本的 deploy-stop 事件(count、batch、prompt_id)也不寫。
- 於是在 hook 比 lumos 新的空窗,帶叢集補記的擋下事件在帳上為 0。RETIRE-IF 第一條會把它讀成「開了保底的專案連續 8 週零擋下」而撤掉這個功能。
- spec 沒寫 hook 在 rc≠0 時要不要退回不帶旗標再記一次(`_record_block` 現在只 `mark("error")`)。
- 另外專案設成 `gate=warn` 時根本沒有擋下事件,〈帳〉末段只說「量不到」,沒說撤除條件要排除這類專案,否則同樣誤觸發。
- 佐證:`file: scripts/hooks/claude/deploy-verify-hook.py:1718-1735`(`_record_block`),`file: scripts/lumos:100139`(argparse 只有 `--record-stop-block`、`--count`、`--prompt`)。

### R7 〈回退〉殘留段說指名收據「沒人認」,實查舊 hook 會認
引句:「清單外服務的指名收據仍在但沒人認,不影響放行」

severity: minor
blocking: 否(結論「不影響放行」成立,但理由錯)

- 舊 `_latest` 對 `workloads` 非 null 的收據,只在 `whole` 為真、或待驗收名字不在 `workloads` 裡時排除。
- 待驗收只記到 worker、收據 `workloads` 含 worker 時,舊 hook 會接受這張指名收據,並不是「沒人認」。
- 這也說明新 lumos 加舊 hook 的混跑不會誤擋(舊 hook 認新的指名收據)。〈回退〉該句應改成「舊版接受涵蓋待驗收全部名字的指名收據」。
- 佐證:`file: scripts/hooks/claude/deploy-verify-hook.py:1524-1541`。

### R8 「基準」「基準檔」一詞跟 lumos 既有的 `start` 基準檔撞名
引句:「沒有寫基準檔、印「清單沒列的服務只驗就緒」」

severity: minor
blocking: 否

- 〈名詞〉的「叢集基準」是 `<會談>.cluster.json`。〈清單外服務〉與 S7 預期值表裡的「不寫基準」「沒有寫基準檔」,指的是 `deploy-verify start` 寫的 `base.<h>.json`。
- 兩者同在 `~/.cache/lumos/deploy-verify/`。退回、清理、寫測試斷言(例如 `glob("*base*")`)時容易寫反。
- 佐證:`file: scripts/lumos:48519`(`base.{h}.json`)。

### R9 `cluster_fallback` 非布林的處理只講 lumos 端,hook 端沒寫,而且緊急編輯寫錯會把整個專案的驗收打死
引句:「值不是布林算清單格式錯(照第一批:驗收指令結束碼 2、印欄位)」

severity: minor
blocking: 否

- 〈範圍〉1 只規定 `deploy-verify start|finish` 遇到非布林回 2。hook 讀清單時遇到字串(例如 `"false"`、`"yes"`)怎麼處理沒寫:算開?算關?是否記存活事件?
- 緊急止血時手改清單最容易寫出 `"cluster_fallback": "false"`。hook 若用 truthy 判斷就繼續連叢集。lumos 則因格式錯讓該專案所有 start/finish 結束碼 2,連正常驗收都做不了,等於再多一層誤擋。
- 佐證:`file: scripts/lumos:47968-47980`(`_dv_load_checklist` 格式錯就回 None 加錯誤)。

## 三、各節掃描

- 為什麼、名詞、範圍:已讀。問題見 R4、R8、R9。
- 不做:R3 對應。
- 做法·收工讀叢集、比補記寫基準、對收據:R1、R4、R5。
- 做法·清單外服務:R2、R7。
- 帳:R6。
- 說明同步、會翻紅的測試、驗收條款、預期值表:已讀,無 finding。上述 R 各條沒有可綁的 S 條款覆蓋,例如沒有「開關拿掉後既有補記不再擋」或「gate=off 不開子程序」的條款,應補。
- 〈回退〉:R1、R3、R7。「重跑安裝換回舊版」我實查可行,`_GLOBAL_HOOKS` 會用 `copy2` 覆寫。第一批的〈回退〉整個拿掉要走兩階段撤除,這批是還原提交,不衝突。
- 依據來源與審計修正紀錄:已讀,無 finding。

## 四、實務隱患(此功能碰的風險類)

- **對外送出**:收工讀叢集用本機憑證。見 R4(gate=off 時是否仍連叢集)。
- **不可逆**:全程唯讀。無。
- **金流**:無,不碰付款。
- **守衛面(誤擋)**:見 R1、R2、R5。
- **效能**:每次收工多一輪平行 kubectl,spec 已列。無。
- **資源**:基準檔 1 MB 上限、7 天懶清理。我實查懶清理是依 mtime 刪目錄內所有檔,所以基準檔會跟著清。不會洩漏,但見 R5。
- **併發**:兩個會談各自的基準檔,收據共用。無新增隱患。
- **版本不一致**:已逐表答覆,見 R6、R7。

最嚴重 severity:major;blocking 共 4 條(R1、R2、R3、R4)。
