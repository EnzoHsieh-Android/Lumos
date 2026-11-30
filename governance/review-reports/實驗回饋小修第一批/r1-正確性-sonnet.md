severity: major

本席未改任何 repo 檔,也沒跑 git 寫入。臨時 git repo 只用來驗證第 3 條,已刪。

**1. 〈範圍〉第 3 項:`--part` 的接續提示沒帶 `--missing`,分份會對不上**
severity: major
blocking: 是(照字面實作,多份盲判材料會漏掉缺的格,又重印已判過的格)
- 範圍 3 只改 `_kt_bj_howto` 的步驟①,讓第一份用 `--template --missing` 印。
- `_cmd_codeloop_bj_template` 的 stderr 提示不帶模式旗標。它印 `其餘用 --part 2 … 各印一份`,對應 `scripts/lumos` 的 `print(f"盲判材料共 {parts} 份…其餘用 {rest} 各印一份")`。
- 缺格有 12 段、全部候選有 40 段:`--missing` 是 1 份,`--part` 提示不出現。若缺格是 35 段、全部是 60 段:`--missing` 是 2 份,全部是 2 份,分塊邊界仍不同。
- 照提示敲 `--template --part 2`(沒帶 `--missing`),印的是全部候選的第 2 塊,混入已判過的格,又漏掉缺的格。
- 範圍 3 與 S4 只管步驟①與「先全部印出」的語序,沒涵蓋這條 stderr 提示。`_kt_bj_pick_rows` 先依模式過濾再分塊,所以兩種模式的份數與塊內容不同。
- 修法:提示的 `rest` 也要帶 `--missing`(或步驟寫成每份都要 `--missing --part k`),並加一條斷言 stderr 提示。步驟④的 `--disagreements` 有同樣缺口,spec 沒提。
引句:「步驟①改成 `lumos code-loop blind-judge --template --missing`」
- 驗證:`file: scripts/lumos:77795`(`_cmd_codeloop_bj_template`)、`file: scripts/lumos:77417`(`_kt_bj_howto`)。

**2. 〈範圍〉第 1 項:改寫 `lint-waive` 訊息會丟掉選擇點放行「要在 pass 前提交」的另一個理由**
severity: major
blocking: 是(選擇點放行事後才提交,`code-loop pass` 會被擋)
- 原句「選擇點放行要在 lumos code-loop pass 之前提交」不只是為了留痕不失效。
- `_codeloop_pass_choice` 走 `_choice_push_round(site="pass")`。它呼叫 `_choice_push_waivers(rr, at_sha)`,放行檔是用 `git show <HEAD>:.lumos/lint-waivers.json` 讀 HEAD 提交版,不是工作目錄。
- 輸入:選擇點存活行已 `lint-waive choice:…`,但放行檔還沒提交,就跑 `code-loop pass`。預判讀 HEAD 版沒有放行,判「缺有效處置」並擋下。S1 讓留痕不失效後,這個擋下仍然發生。
- spec 把訊息換成「放行清單提交後不會讓表態與留痕失效」,等於叫人晚點提交,正好踩這個擋。
- SKILL.md 也有兩處原句沒被範圍 5 涵蓋,改完會與新訊息互相矛盾:⑤「治理帳與放行檔也在通過之前提交」,以及 `code-loop pass` 條目的「放行檔與計劃與補的測試要先提交」。
- 修法:訊息保留「選擇點放行要在 pass 前提交(pass 的預判只讀已提交版)」,只刪「會讓留痕失效」那半句。
引句:「`lint-waive` 印的「選擇點放行要在 lumos code-loop pass 之前提交」那句改成「放行清單提交後不會讓表態與留痕失效」」
- 驗證:`file: scripts/lumos:75113`(pass 預判)、`file: scripts/lumos:82638`(`_choice_push_waivers`)、`file: scripts/lumos:44456`(現行訊息)。

**3. 〈範圍〉第 2 項:時限門降到 1 支份量,但合併基準的成本隨支數成長**
severity: minor
blocking: 否(浪費時限,結果不錯;逐支退路仍在)
- 範圍 3 論證「`_CHOICE_MERGE_BUDGET_K` 本來就替合併基準與至少一個壞法留餘裕」。
- 實際 `need = len(uniq) × 單價 × K`,是隨支數成長的,且包含量單支基準。合併基準的上限是 `_choice_merge_base_cap`,取 `min(max(Σ單支基準耗時×2, floor), 剩餘)`,一定隨 N 成長。
- 輸入:169 支全部有快取基準、剩餘時限 100 秒。新 need 只有 15 秒,放行合併。合併基準吃光剩餘的上限(cap 等於剩餘)後逾時,印「合併基準不通過」,時限已空,連逐支退路都跑不了。舊行為是立刻退回逐支,至少還有 100 秒。
- S3 預期值表「2 倍 1 支份量就照跑」同樣沒檢驗合併基準能不能在那點時間內跑完,因為快取命中時 `Σel` 已知,本來可以拿來估。
- 建議:need 改用快取基準耗時總和(或平均 × 支數)再加一個壞法,不是固定 1 支。⚠ 無法確知實際耗時,但 cap 公式隨 N 成長可從程式證實。
- 驗證:`file: scripts/lumos:29004`(`_choice_merge_base_cap`)、`file: scripts/lumos:30024`。

**4. 〈範圍〉第 2 項:`_kill_merge_off` 的 `need=(len(uniq), need)` 提示沒說要不要跟著改**
severity: minor
blocking: 否(誤導文字,不影響判定)
- spec 只提到 `c.merge_need`(基準量測迴圈)要改,沒提 `_kill_merge_ready` 呼叫 `_kill_merge_off` 時的 `need=(len(uniq), need)`。
- 若只改 `need` 秒數、不改計數,提示會印「合併要先量齊 169 支基準,約需 15 秒」,數字互相矛盾。全命中時也會錯講「要量齊基準」,而基準其實都已取用。
- 建議:把第一個元素改成缺的支數,並規定全命中時改用別的措辭。
- 驗證:`file: scripts/lumos:29892`、`file: scripts/lumos:29913`。

**5. 〈範圍〉第 1 項:留痕後提示在「放行清單還沒被追蹤」時印出會失敗的指令**
severity: minor
blocking: 否(指令立刻報錯,不會夾帶)
- `_codeloop_print_dirty_bookkeeping` 用 `git status --porcelain -uall` 列檔,未追蹤的 `??` 也進清單,再印 `git commit -m … -- 檔1 檔2`。
- 輸入:專案第一次 `lint-waive`,`.lumos/lint-waivers.json` 還是未追蹤。我用臨時 repo 驗證,`git commit -- a.txt .lumos/w.json` 報 `error: pathspec … did not match any file(s) known to git`,整個提交 rc=1,連治理帳也沒提交。
- 現況是治理帳都已被追蹤才沒出事;放行清單新增後這條才成立。
- 建議:未追蹤的檔改印 `git add` 再 commit,或只列已追蹤者並另印一行。⚠ S2 只測「兩檔都列」,沒測這個情境。
引句:「`code-loop pass` 留痕之後印「這幾個簿記檔還沒提交」的那份清單也把放行清單列進去」
- 驗證:`file: scripts/lumos:74817`。

**6. 〈範圍〉第 1 項與〈實務隱患〉:放行清單當簿記後,放行可以在審查之後無人複審地加進來**
severity: minor
blocking: 否(spec 已列 RETIRE-IF 與緩解)
- 範圍:`lint-waive` 的 `lint-new` 告警、`kt-situation:` 段、`choice:` 選擇點放行,審查後都可再加而不失效。
- 〈實務隱患〉只講「夾帶程式改動」不成立(JSON 只讀不執行),沒講的是:審查席沒複審過這些放行的理由。
- 緩解在 spec 中已有(AI 放的會一直列出、記治理帳)。⚠ 這是設計取捨,只建議在 RETIRE-IF 補一條可觀測的撤回觸發,例如「事後放行佔推送前被擋原因比例」。
- 驗證:`file: scripts/lumos:44393`、`file: scripts/lumos:45455`。

**7. 實務隱患鏡頭**
severity: minor
blocking: 否
- 夾帶與簿記擴張:放行檔沒有副檔名風險。兩個我試過的繞法都過不了:`.lumos` 換成符號連結(`.lumos` 變成非簿記路徑,判過期),以及放行檔改成可執行或符號連結(spec 已另做模式檢查,`_codeloop_raw_modes` 回 `(舊, 新)` 模式,能實作)。已讀,無額外 finding。
- 舊的留痕有效性判斷消費者(`_fix_check_status`、安全證據背書 `bookkeeping_only`、表態背書 `_backing_valid_rows`)共用 `_codeloop_record_valid_ex`,放寬後同步放寬。這不破壞它們宣稱的「只動簿記才算有效」合約,因為放行檔不是程式、也不改背書內容;`_fix_check_status` 與背書範圍不看放行清單內容。判:不影響。
- 其他金流、對外送出、不可逆:spec 已排除,同意。
- 併發:工作目錄裡放行清單可能含別的會談放的放行,第 5 條的提交指令會一併提交。已併入第 5 條。

**8. 固定席逐條判**
- 節點 `Issues/code-loop-pass自失效追尾`:簿記豁免的原意是「留痕不得蓋到新程式碼」。放行清單只放寬一個純資料檔,有模式檢查補位,不破壞該節點宣稱;判:不影響。
- 節點 `Systems/guard-kill`:第 4 項只抑制配方層橫幅,回傳碼照舊。`cmd_guard_kill` 其他地方沒有程式解析這句 stderr(grep 只命中兩處 print),`rc` 與 `result_out` 不變;判:不影響。
- 節點 `Systems/pitfalls-code-loop`:第 3 項改 `_kt_bj_howto` 文字,但見第 1 條的盲判分份缺口,會影響該節點宣稱的「缺第一盲判擋下時印的步驟可執行」。

**9. 其餘章節**
- 〈用詞〉〈舊否決比對〉〈不做〉〈回退〉〈天花板〉:已讀,無 finding。〈用詞〉引用的 `_kill_merge_ready`、`_codeloop_record_valid_ex` 等符號都存在。

最嚴重 severity:major;blocking 共 2 條
