severity: major

## F1
severity: major
blocking: 是 — 照設計刪掉找 Python 那段,一支沒被點名的守衛一定轉紅,實作者會臨場決定怎麼改它。
引句:「不再需要 Python,刪掉它內嵌的找 Python 那段」
敘述:`t_r6sh_path_verbatim` 對四支掛鉤逐一斷言 `0 < i < s.find("# ── python-launcher begin") and i < s.find("$(git ")`,`i` 是洗 PATH 段的位置。post-commit 刪掉那段後,`find` 回 -1,條件恆假。我拿現在的 post-commit 去掉該段模擬,得到 `i=871, find=-1, 結果 False`。

設計的「要跟著改的既有測試」只列四支(`t_python_launcher_blocks_agree`、`t_hooks_block_without_python314`、`t_hooks_python_fallback`、`t_r6sh_path_attack`),漏了這支。它和 `t_r6sh_path_attack` 放在同一個檔,守的是「洗 PATH 要排在第一個裸名 git 之前」。最省事的錯改法是把 post-commit 移出那個迴圈,這會連「在第一個 git 之前」一起丟掉;而新的 post-commit 還會多叫 `date`、`tr` 這類裸名指令。
file: `scripts/lumos_tests/test_100_lwt_r3.py:1438`
建議的最小改法:清單加上 `t_r6sh_path_verbatim`,寫明 post-commit 只拿掉「在找 python 之前」這半,「在第一個 git 之前」照驗。

## F2
severity: minor
blocking: 否 — 只是改完後有幾處文字會說錯話,不影響行為。
引句:「已知限制寫進 `skills/lumos-project-notes/commands/08-自動跑的.md`、README 那段節錄旁」
敘述:範圍第 7 項點名的地方不夠,下列照改之後會與現實不符:
- **跳過帳那篇的另一條 WHY**:寫著「找 python 只認絕對路徑,寫跳過帳的那支 python 不會是 repo 根的同名檔」,改完沒有那支 python 了。設計只提「不設版本下限」那條。file: `docs/lumos-toolchain-knowledge/Systems/reversibility-governance-ledger.md:56`
- **同篇〈繞過觀察的檔案歸属〉**:WHY 說提交後觀察「必須和提交前的程式分類同口徑」。照記號記帳後,沒有程式檔也會記。file: 同檔 `:157`
- **post-commit 檔頭**:寫「凡有 code 異動但無圖譜 .md 的 commit 能落地,必然繞過了 L2」,以及判定邏輯與 pre-commit 完全對齊。新增的記號判斷不在這個說法裡。file: `scripts/hooks/post-commit:12`
- **找 python 那段的內嵌註解**:「post-commit 直接把程式交給它跑…漏寫跳過帳」是驗 `LUMOS_PYTHON` 的理由。改完就是假的,而這段逐字複製在其餘七支檔。file: `scripts/hooks/pre-commit`(同段在其他六支)
- **Windows 那篇已知限制**:「post-commit 無則 bypass-log」。file: `docs/lumos-toolchain-knowledge/Systems/native-windows-support.md:88`
- **跳過上限的註解**:寫「那時照訊息說的調整並寫理由」,而新訊息不再這麼說。file: `scripts/test_lumos.py:206`
- **測試名稱**:`test_001_about_code.py:346` 的「留了環境變數可以暫時放行」會照樣綠,但和「不把它當出路」的新立場讀起來相反。
- **英文 README**:有同一段節錄,「README 那段節錄旁」沒說兩份都補。file: `README.en.md:56`

建議的最小改法:把上列併進範圍第 7 項。

## F3
severity: minor
blocking: 否 — 提交不會被擋,只是下一個改提交前掛鉤的人看不到這條順序限制。
引句:「清記號只有一處,就是提交前掛鉤的開頭。」
敘述:「清記號要排在所有提早離開之前」這條限制住在 pre-commit。`lands_in` 四篇沒有一篇是 pre-commit 的家(它的家是 `每支檔有家`、`提交檢查併跑`、`cochange-guard`、`delguard`、`筆記內容閘`)。pre-push 也一樣,它的家是 `bound-tests-gate` 等。三個月後有人在 pre-commit 開頭加一道提早 `exit 0`,推到眼前的筆記不會提到記號,只剩 S6 的測試擋,而 S6 只涵蓋現有的幾種離開路。
建議的最小改法:在 pre-commit 清記號那行寫註解,並在 `lands_in` 加 `Systems/提交檢查併跑` 記這條順序限制。

## 其餘清點(照改之後沒事)
- **安裝與更新**:`pre-commit`、`post-commit`、`pre-push`、`scripts/lumos` 都在自帶工具清單,消費專案 `lumos update` 一起拿到。新舊混搭時,我沒找到會擋人的情況。
- **`t_commit_batch_single_check_list` 等併跑守衛**:記號不叫主程式,不動檢查表。
- **`t_code_exts_lists_agree`、`should_exclude` 漂移守衛**:沒動分類清單,沒事。
- **`t_python_launcher_blocks_agree`、`t_hooks_python_fallback`、`t_hooks_block_without_python314`**:會紅,但已點名。
- **`test_001_about_code` 的跳過基準線、`t_runner_default_fanout_skip_total`**:只要加進 `FAIL` 的結構和「加總」那行不動就綠。前者用正則只看 `if` 之後 900 字,抽共用訊息時別把 `FAIL += 1` 擠出去。
- **讀跳過帳的地方**:只有 `cmd_gov`。`reason` 已在型別表,舊列沒這欄照常顯示。
- **`scripts/lumos` 的家與每支檔有家的提交閘**:四篇 `lands_in` 都是某支改動檔的家,不會被「寫回落點」擋。
- **推送掛鉤**:其他提到 `--no-verify` 的訊息已寫「本機不留痕」,與 S8 一致。
- **操作紀錄假設**:實跑第一個提交、一般提交、`rebase -x` 內的提交,都是 `commit` 開頭。環境帶 `GIT_REFLOG_ACTION` 時開頭會換成它,正常使用碰不到,不列發現。
- **bash 3.2**:純 shell 去控制字元在 C 與 UTF-8 語系下中文都完好。另有一個實作提醒:`set -u` 下展開空陣列 `"${a[@]}"` 會報 unbound,沒有程式檔的記號路徑要避開(S2 測得到)。
- **交叉引用**:兩個 `[[Projects/…]]` 目標都存在。
- **逐節**:用詞、需求原話、不做、預期值表、依據來源、回退各節已讀,無另外的發現。

## 風險類
- **同資源同時進來**:記號每個工作樹一份,帳是單行追加;單人依序操作下沒有問題。
- **熱路徑效能**:提交前多一次 `git rev-parse` 和刪檔,提交後拿掉一次 Python 啟動,沒有問題。
- **資源釋放**:只有一個小記號檔,沒有問題。
- **回滾**:還原提交即可;記號檔殘留後若又套回,下一次提交前檢查會先清掉,只有緊接著 `--no-verify` 才會多記一筆。
- **新舊混搭**:相對路徑的 `core.hooksPath` 下,切到舊分支時舊掛鉤不清記號。切回來後直接跳過提交,會帶到過時的原因。很少見,不列發現。

## 附加的圖譜節點
- **`reversibility-governance-ledger`**:不破壞合約行(該篇 0 條合約)。`reason` 沿用型別表。兩條 WHY 會過時,見 F2。
- **`python直譯器選擇`**:不破壞版本判斷的做法。內嵌段從八支減為七支,設計已點名改寫。
- **`hook信任邊界`**:洗 PATH 段不動,信任邊界不受影響。守它的順序測試會紅(F1),份數描述要改(已點名)。
- **`測試執行器`(落點)**:判紅條件不變,只改訊息,適合寫在既有那篇。

最嚴重等級 major,blocking 1 條(F1);F2、F3 為 minor。實驗目錄 `/tmp/lumos-seat-work/跳過說實話/整合-sonnet` 已刪,repo 沒有改動。
