severity: major

我沒有動 repo,也沒有建任何暫存目錄。整份 spec 已逐節讀完,內部引用都存在:三篇相關計劃、`governance/eval/stale-ref/report-2026-09-30.md`、先問世界那篇。報告 09-30 的數字(8/20、3/20、2/30、665/2685)逐項對得上。

1. 〈做法〉5 與條款 S11:預算 0 秒的預期值做不出來
- 引句:「預算設成 0 秒時含 changed 的行也只列出」
- 引句:「整段準備(`_drift_probe_prepare`)失敗時:其他組有行就照既有回判不了;其他組是空的就把原因放進只列出。」
- 問題:預算耗盡的回傳發生在 `_drift_probe_check` 之外。`_drift_check_core` 在進到它之前就有三處提早回傳(樹讀不出、預算剩 0 以下、範圍事件算不出),都直接回 `[], [], [over]`,而且不看行內容。spec 只改 `_drift_probe_check` 與 `_drift_probe_prepare`,所以預算 0 秒時 changed 那行根本沒被評估,不會出現在「只列出」。「over」會讓 block 模式照擋,S11 預期的「changed 行只列出、含只提醒」寫不出來。「changed 的結果絕不擋」這條承諾也守不住。
- 佐證:file: `scripts/lumos:74802-74821`(三處提早回傳)。file: `scripts/lumos:78068`(推送閘的預算是常數 `_DRIFT_BUDGET_SEC`,沒有設定鍵,spec 沒說測試怎麼把它設成 0)。
severity: major
- blocking: 是(照字面實作會做出錯的行為,S11 預期值對不上)

2. 〈範圍〉8、〈做法〉6:補指紋的第一個用途被乾淨檢查擋掉
- 引句:「用途兩個:剛寫下綁定時補指紋;回頭看過、說明還成立、要繼續盯時重新定錨。」
- 引句:「寫入走既有 drift fix 的原子寫入與治理帳。」
- 問題:`drift fix` 在非 dry-run 時一律先過 `_drift_fix_clean_err`。那篇筆記要在 git 裡有追蹤,而且跟 HEAD 沒差,或是只剩 drift fix 自己留下的改動。「剛寫下綁定」的筆記幾乎一定是新檔或有未提交改動,會被拒:「沒被 git 追蹤」或「有未提交的改動(不是 drift fix 自己留下的)」。
- 實際流程變成:先提交沒指紋的綁定、再補指紋、再提交一次。這跟「一個功能一個提交」衝突,而且 spec 沒有任何其他取得指紋的方式。
- 靜默寫出來也有後果:沒指紋的行,推送會印出現在的指紋當提示,作者得手抄,而一筆沒指紋的綁定在 S11 裡就是「判不了」。
- spec 沒有說 `--kind changed` 要豁免乾淨檢查,也沒有給一條只印指紋、不寫檔的路(例如 dry-run 印現值)。條款 S13 沒測「筆記還沒提交」這個情境。
- 佐證:file: `scripts/lumos:77192`(`kind != "c4"` 才略過乾淨檢查)。file: `scripts/lumos:77179`(`_drift_fix_load`)。
severity: major
- blocking: 是

3. 〈範圍〉4:改範本沒列出跟著要重新注入的 CLAUDE.md 與 AGENTS.md
- 引句:「紀律範本〈寫筆記時〉那張表的 PITFALL 列常用選填加 `[applies:]`」
- 問題:這個 repo 的 `CLAUDE.md` 與 `AGENTS.md` 都是範本的注入副本,表格那幾列各出現一次。`t_claude_block_matches_template` 跑 `doctor --ci`,Check D 只要出現「不同步」就紅。spec 把這項標成 `[noclause:只改文件措辭,範本表的鍵由既有單源測試釘]`,而且 `lands_in` 與〈範圍〉都沒寫要重新注入兩份副本。
- 另外 `t_slots_single_table` 只釘必有鍵,不釘選填,所以「由既有單源測試釘」這個理由對 PITFALL 加 `[applies:]` 不成立,沒有任何測試會因為漏改而紅。
- 消費專案要等 `lumos update` 才拿得到新範本。`LUMOS_VERSION` 是手動 bump 的標籤,spec 沒說這次要不要 bump。
- 佐證:file: `scripts/test_lumos.py:40217`。file: `CLAUDE.md:44`、`AGENTS.md:45`(PITFALL 列在 CLAUDE.md 與 AGENTS.md 的位置)。file: `scripts/lumos:277`。
severity: major
- blocking: 是

4. 〈範圍〉3 與條款 S5:記憶清掃的②項會變成長期噪音
- 引句:「一行講幾篇、列前 5 篇名(同一篇不印兩次)。」
- 問題:②的條件是 type 為 feedback、最近 14 天改過、正文沒寫「不適用」。它不限動作型教訓,這跟 spec 第一件自己的論述(只有「改測試、改預期值、略過」才需要點名)矛盾。
- 我在本機實測:`/Users/enzo/.claude/projects/-Users-enzo-harness-lumos-toolchain/memory/` 共 185 檔,type 為 feedback 的 100 篇,內文含「不適用」的全部只有 1 篇。照這個比例,只要最近 14 天寫過任何一篇回饋記憶,每個 session 開場都會出聲。
- `Tally.changed` 加了 `lesson` 之後,安靜模式「沒有發現就完全不出聲」的原則也被破壞:使用者沒有任何辦法讓它停下來,除非在每篇記憶硬塞一句「不適用」。
- 這一行的下一步也沒寫在框外。memory-sweep 既有的 r1 架構席規矩是:只列問題不說怎麼辦,就沒人動。spec 只有檔名清單。
- 佐證:file: `scripts/hooks/claude/memory-sweep.py:605-615`(`Tally.changed`)。file: `scripts/hooks/claude/memory-sweep.py:840`(`_emit` 的框外下一步)。
severity: major
- blocking: 是

5. 〈範圍〉4:「記憶寫法」要補的位置不存在
- 引句:「寫回圖譜那份指令說明的 PITFALL 寫法與記憶寫法各補一句」
- 問題:`skills/lumos-project-notes/commands/03-寫回圖譜.md` 全檔零處「記憶」。記憶寫法的規矩在範本鐵則 6(`scripts/templates/graph-discipline.md:63`),講的是「記憶只回答去哪裡查」,不是寫法。
- 〈為什麼〉說的 `**How to apply:**` 範本是 Claude Code 自己的記憶範本,不在 repo 裡;整個 repo 只有 spec 這一處出現這串字。我 grep 過,沒有任何位置可以讓人改。
- 結果:②會點名一篇沒寫「不適用」的 feedback 記憶,但沒有任何一份文件教人怎麼寫。「技能寫回的教訓同一句」也沒指到是哪支檔。
severity: minor
- blocking: 否(文件定位不精確,不影響程式行為)

6. 〈做法〉6「提示要跟著改」:提示函式拿不到行文字
- 引句:「那一行含 `when-changed` 時改印補指紋的指令。」
- 問題:`_drift_fix_hint(kind, path, line, names=None)` 與 `_drift_print_hints` 的呼叫簽章只有種類、路徑、行號,沒有行文字,也就判不出「那一行含 when-changed」。spec 只寫要改,沒寫簽章怎麼動。
- 同一處要補的還有 `--kind` 的 help 字串,它列出可用種類但沒有 changed。
- 佐證:file: `scripts/lumos:76961`。file: `scripts/lumos:109943`。
severity: minor
- blocking: 否

7. 〈範圍〉9:條件鍵清單的散落副本沒有列全
- 引句:「寫回圖譜那份指令說明的條件鍵清單加 `when-changed`」
- 問題:目前至少這幾處有手抄的清單或「非 Python 改用 when-file」的說法,spec 只點名其中一份(技能的回頭條件段)。
  - `scripts/lumos:64183` 是否定現況句提醒的印出字串,會教人「其他語言改用 when-file」,跟新鍵並存會互相打架,而且這句有測試釘字面。
  - `skills/lumos-project-notes/commands/03-寫回圖譜.md:110`。
  - `skills/lumos-project-notes/reference.md:407` 的撤除條件段,應明寫「不收 when-changed」,否則讀者會以為「跟回頭條件同一套」就等於全收。
  - `scripts/templates/graph-discipline.md:51` 與 CLAUDE.md、AGENTS.md 的 RULE 撤除條件清單。
- 沒有漂移守衛釘這些副本的一致,spec 也沒新增。
severity: minor
- blocking: 否

8. 〈做法〉1:字表複本的守衛測試沒有條款也沒有名字
- 引句:「記憶清掃那支檔抄一份逐字相同(那支檔不 import 主程式),由守衛測試比對兩份相同。」
- 問題:驗收條款 S1–S13 沒有一條綁這個守衛測試。照既有範例 `t_r5path_hooks_verbatim` 應該有名字和條款。沒有條款,「兩份被改成不同」就不會被任何 `[test:]` 釘住。
severity: minor
- blocking: 否

9. 〈做法〉1:字表會把「禁止改測試」的規矩當成動作型教訓
- 引句:「2026-12-21 對本機 100 篇回饋記憶試跑:字表命中 4 篇」
- 問題:字表只比對動詞加名詞的相鄰,沒處理前面的「不准、不要、禁止」。像「不准跳過測試」這種禁止規矩也會中,而且 spec 自己說寬字表命中的「多半是禁止略過的規矩」。窄字表仍含「跳過、略過、關掉」加「測試」,對 RULE 行和記憶都有同一個誤報形狀。
- 它的後果是提醒叫人在禁止規矩上補「不適用:測試抓到真 bug」,語意反了。條款 S3、S4 沒有負面案例。
severity: minor
- blocking: 否(只提醒,代價是噪音)

10. 〈範圍〉7:一行同時帶 when-changed 與其他條件鍵就整行不擋
- 引句:「含 `when-changed` 的行(同一行另有別的條件鍵也算)」
- 問題:同一行加上 `[when-file:...]` 或 `[when-gone:...]` 就從「要處理」變成「只列出」,任何人在原本會擋的條件行多寫一個 `[when-changed:…]` 就能放過自己。
- 這是 spec 明寫的取捨,但沒有在〈實務隱患〉列成已知繞法。這道閘本來就只防疏忽,所以我只判 minor。
- 佐證:file: `docs/lumos-toolchain-knowledge/Systems/存量漂移守衛.md:54`(閘只防疏忽、不防存心繞過)。
severity: minor
- blocking: 否

11. 〈做法〉3:`lesson_scope` 的時間預算用完時沒有講
- 問題:`lesson_scope` 自己建 `_Clock(deadline)`。預算耗盡時,spec 沒說要像 `cross_check` 那樣往 `tally.flood` 寫「結果不完整」,會靜默少報。既有的清掃規矩是時間不夠就要喊。
severity: minor
- blocking: 否

固定席節點逐條判:
- 〈Systems/筆記內容閘〉:不影響。節點沒有合約行。它的 WHY 要求前綴提醒用自己的容器與例外隔離。W5 共用同一個容器,但另包一層 try,出錯只記 `w5_error`,所以隔離的合約沒破壞。節點 WHY 寫的是「先只有 W4」,實作後這句要改,是落點文件更新,不是行為破壞。
- 〈Systems/記憶過期清掃〉:不影響它的 KEY(下一步放框外)與 RULE(索引大小)。唯讀不改檔的現況也保留。但安靜模式的語意受 finding 4 衝擊,屬設計取捨,已列為 major。
- 〈Systems/存量漂移守衛〉:沒有 KEY 合約行,所以沒有被破壞的合約。它的 WHY「只列出不擋」靠 finding 1 才守得住,這是會被破壞的地方。RULE「閘只防疏忽」與 finding 10 相關。

實務隱患逐類:
- 守衛面:有,見 finding 1 與 10(新鍵可能擋或被拿來繞過)。
- 效能:spec 已處理(只切被綁的檔、不用語法樹),我沒有重跑它的 7.5 秒量測,這項我沒查。
- 誤判:有,見 finding 9 以及 spec 自己列的縮排與括號誤判(配不平就判不了)。
- 相容:舊版 lumos 讀到 `when-changed` 會在提交時擋,spec 已寫。我補一點:CLAUDE.md、AGENTS.md 與消費專案的範本要靠 `lumos update` 同步,見 finding 3。
- 並行會談:`drift fix` 的乾淨檢查正好把「別的會談的未提交改動」擋成錯誤,這是既有行為,不是這份 spec 的新風險。
- 資安:無。路徑走既有 `_probe_bad_path`,記憶檔名走既有 `_clean`,`lstat` 不跟隨連結、不開檔。
- 金流、對外送出、不可逆:無,spec 已寫明排除,我也確認這功能不碰這幾類。

最嚴重 severity: major;blocking 共 4 條(finding 1、2、3、4)。
