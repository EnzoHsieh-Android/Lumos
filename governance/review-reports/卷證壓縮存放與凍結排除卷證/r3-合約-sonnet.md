severity: major

總評:合約層面的核對(處置閘、凍結判定、每週回放、seat-check、report-normalize、fix-check、跑滿回顧)大致站得住。`scripts/lumos` 裡讀 `snapshot_path` 的入口,〈現況〉都列到了。有兩條照字面實作會做錯。其餘是文件精度與測試前置斷言的缺口。

## 附上的固定席逐條判

- `Systems/loop-convergence-recording`:不影響。判定檔格式與帳格式都不動。重凍要帶 `--note`、暫存檔清理、「只列帳本檔不列卷證目錄」這幾條都沒碰。修補只在讀側多一層後援。
- `Systems/autonomous-iteration-loop`:不影響。`governance/autonomous_loop/replay_weekly.py` 只掃 `*/verdict.json`。它用系統 `python3` 呼叫 repo 內的 `scripts/lumos`。缺 lzma 時快照判讀不到、凍結回報錯誤,不會崩潰,S15 有覆蓋。
- `Systems/測試假綠形態` ★INVARIANT★:大部分條款有前置斷言。S5 與 S4 的缺口見 C7。
- `Systems/lumos-cli-read` ★INVARIANT★:不影響。search 排除 superseded 的行為與這份設計無關。
- `Systems/reversibility-governance-ledger`:不影響。壓縮指令不寫治理帳。刪原檔雖不可逆,但 xz 可無損解回,〈回退〉已寫。
- `Systems/convergence-evidence-gate`:不影響。panel 閘與 K 值語意不動。處置閘判定靠 S5 釘死「壓縮前後逐字相同」。
- `Issues/凍結接受非綠判定`:不影響。收尾流程第②步重凍時,新一輪可能還沒折完,會凍出非綠判定。但第⑥步會再凍一次覆蓋,不會留成最終判定。
- `Systems/pitfalls-code-loop`:不影響。`.xz` 不是程式副檔名,仍算簿記檔,「留痕後只動簿記檔才有效」那條照樣成立。
- `Issues/審查快照層層包進前幾輪卷證會超過推送單檔上限`:派工附註說會談目錄沒有這篇,但審查用的 worktree 裡有。我也驗過,計劃裡 7 個 `[[...]]` 目標都存在。

## 發現

### C1 `_prov_read` 把路徑運算放在 try 之外,含 NUL 的帳上路徑會丟 ValueError
severity: major
blocking: 是
引句:「把 `prov_path(帳上路徑)` 的回傳值與帳上 snapshot_sha256 交給快照純讀」

- 現行 `_prov_read` 把 `Path(prov_path(pth)).read_bytes()` 整個放在 `try/except (OSError, ValueError)` 裡:`scripts/lumos:41308-41320`。
- 輕量審的入口 `_nogo_snapshot_rows` 傳的 `prov_path` 是 `lambda v: _under_root(root, v).resolve()`:`scripts/lumos:17772`。
- 我實測 `Path("/tmp/a\0b").resolve()` 丟 `ValueError: lstat: embedded null character in path`。
- 照 spec 字面,`prov_path(...)` 在 `_prov_read` 裡先算成參數,才交給快照純讀。而 spec 只說 `os.path.lexists`、開檔、讀取、解壓放同一個 try,沒包到路徑運算本身。
- 輸入:帳列 `snapshot_path: "s\u0000x"`,走 `_nogo_snapshot_rows`。現行輸出「讀不到或路徑解析不了」。照字面實作變成堆疊。
- 現有測試會翻紅:`scripts/test_lumos.py:82797-82803`(「① snapshot_path 含 NUL → rc1、沒有堆疊」)。S4 只寫「回讀不到而不丟例外」,沒有點明 `_nogo_snapshot_rows` 這條帶 resolve 的路。
- 要補一句:`prov_path(帳上路徑)` 的求值也要在同一個 try 內(或把求值交給快照純讀),並讓 S4 涵蓋帶 resolve 的呼叫端。

### C2 資安席一步「取完檔名就丟、不放進 good」,沒說檔名到 blob 的對照放哪,字面實作會讓報告壞掉的席也算「涵蓋」
severity: major
blocking: 是
引句:「位元組與解出的文字不跨列保留(不放進 `good` 清單)」

- 現行 `seen` 只由「報告與快照都驗過」的列(`good`)累加:`scripts/lumos:41445-41449`。報告 sha 對不上的列就是 `bad`,它看過的檔不算涵蓋。這是「資安席出席要報告與凍結 patch 都對得上」的合約:`scripts/lumos:41423-41433`。
- spec 要在第一趟(`_prov_check` 那圈)就把快照解碼成「檔名 → blob」。它同時說對照「不放進 `good` 清單」,也沒指定放在哪裡。字面實作最自然的做法,是第一趟直接併入一個共用的 `seen`。
- 如此,有兩筆資安席帳列時,一筆報告 sha 不符(`probs` 非空)、一筆正常。壞的那筆快照照樣被讀入 `seen`,它看過的檔就蓋過了判定輪的檔,`unseen` 因此變空,該判「沒看過」的被放行。
- 輸入:資安席列 A(快照涵蓋全部檔、報告被改過)加列 B(快照只涵蓋一半檔、報告正常)。現行判 `unseen` 擋下。照字面實作可能判過。
- 要補一句:對照只掛在「兩個鍵都 ok」的那一列上,第一趟遇到 `probs` 非空就不解碼。再加一條案例:壞報告席的快照涵蓋判定輪全部檔,仍須判擋下。
- ⚠ 這條是 spec 沒寫清楚,不是 spec 寫錯。我判 major,是因為字面最自然的實作會踩到,而且後果是放行錯。若編排者認為「對照掛在列上」是顯然的,可降 minor。

### C3 凍結端判「原檔不存在」的謂詞沒指定,斷掉的符號連結會讓凍結與讀側各說各話
severity: minor
blocking: 否
引句:「是快照、工作樹的原檔不存在、壓縮檔存在,就拿 `<p>.xz` 去問 `HEAD:` 與 `hash-object`」

- 快照純讀明寫用 `os.path.lexists`,斷掉的符號連結算「在」,不退到壓縮檔。
- 凍結端 `_replay_git_blob` 的這一層只寫「原檔不存在」,沒指定同一個謂詞。若實作用 `Path.exists()`,斷掉的連結算不存在。
- 輸入:原檔是斷掉的符號連結,旁邊有已提交的 `.xz`。凍結端改問 `.xz`,files 記 `.xz` 的 blob。快照純讀對同一檔判 `unreadable`。
- 處置閘凍結前的那趟因此已經判紅,凍結仍會寫出一份非綠判定檔(`Issues/凍結接受非綠判定` 就是這種情形)。
- 要寫明:凍結端也用 `lexists`,並讓 S7 多一條案例。

### C4 設計審範本 §3.1 的「重生審材核對」與「這份差異含全部已提交變動」兩句沒跟著改
severity: minor
blocking: 否
引句:「修補差異 `rN-repair.patch`(templates.md §3.1 第 2 步):同樣在 `--` 後面加排除」

- `skills/lumos-design-loop/templates.md:236` 第 1 步要求「以固定範圍重生審材核對內容」,第 2 步寫「這份差異含兩版之間全部已提交變動」。
- spec 只改第 2 步指令,並說明第 5 步與排除的關係。但上面兩句會變得字面不成立:不排除的重生審材跟已排除的凍結快照不會逐位元組一致。
- 範圍 6 與 S13 都沒要求改這兩句。
- 這就是 fix-check 前後差異可能對不上的點。fix-check 本身只比 git 樹,`scripts/lumos:24948`,不受影響。

### C5 審查席實際讀的 `/tmp` 工作副本沒排除卷證,「不再巢狀」只對凍結快照成立
severity: minor
blocking: 否
引句:「reference.md 步驟 1 另有一條寫到 /tmp 的 `git diff -U10` 工作副本指令,不是卷證,不在這次範圍」

- `skills/lumos-code-loop/reference.md:48` 與 `skills/lumos-design-loop/templates.md:156`,審查範本明寫「Diff 檔(git diff -U10,完整讀):/tmp/code-<topic>-rN.patch」。
- 這份工作副本仍含已暫時提交的前幾輪卷證,會跟快照一樣一輪輪長大。審查席讀的與處置閘凍結的因此是兩份不同材料。
- 後果是引句核對只對快照,席位若引用工作副本裡的卷證段落會錨不到。〈相容〉①已預期這件事,但把原因歸在別處。
- 既然寫明不在範圍,至少在〈不做〉或〈要人裁〉補一行說明這份副本仍會長大。

### C6 壓縮指令讀帳走 `_canary_ledger_scan`,壞行靜默跳過,與處置閘、`code-loop pass` 的 fail-closed 立場不同
severity: minor
blocking: 否
引句:「帳讀不到(OSError)或整本不是 UTF-8 一律拒絕、rc2」

- 處置閘遇壞行回 rc2,原因是跳過壞行會判錯最新一輪:`scripts/lumos:41766-41773`。`_codeloop_pass_rows` 同樣擋:`scripts/lumos:79776-79790`。
- `_canary_ledger_scan` 底層的 `_canary_ledger_rows` 預設跳過壞行:`scripts/lumos:23993`。spec 只列兩種拒絕,沒說壞行怎麼辦。
- 輸入:帳中某列被截斷成壞行,而它是這份快照被記成 report 或 intake 的那一列。壓縮指令看不到它,會放行壓縮。處置閘在這種帳上本來就會 rc2。
- 要寫明:壓縮指令遇壞行比照 `_codeloop_pass_rows` 拒絕,或寫下為何容忍。

### C7 S5、S4 缺「現場成立」的前置斷言(`Systems/測試假綠形態` 那條合約)
severity: minor
blocking: 否
引句:「兩次 `[disposal]` 各行與離開碼逐字相同、不丟例外」

- S5 只比兩次輸出一致。若兩次都在 G3 或別步先擋下,輸出一樣、測試照綠,資安席那步根本沒讀到壓縮檔。
- 要加前置斷言:壓縮前後輸出都含「資安席: ✓」,且壓縮後該快照確實只剩 `.xz`。
- S4 的「無讀權限」在 root 下 `chmod 000` 仍可讀,場景不成立。要先斷言原檔真的讀不了,否則改成後援也不會翻紅。

### C8 〈現況〉標榜讀卷證處的清單,但漏了 `scripts/lumos` 之外直接讀卷證快照檔名的程式
severity: minor
blocking: 否
引句:「讀卷證的地方(r1、r2 各六席與編排者讀程式合起來的清單):」

- `governance/eval/historical_case_corpus.py:13-33` 寫死 `governance/review-reports/code-java補棧/r1-snapshot.patch` 和它的 sha,直接 `read_text`。
- 現況安全:那個迴圈只有 r1,是最新一輪,壓縮指令會拒。若日後該迴圈補輪或別的迴圈被同樣引用,就會讀不到。
- 要在清單補一條「scripts/lumos 以外,已知一支」,或加一句「新增被寫死檔名引用的快照不收」。

### C9 〈名詞〉「判定檔合法」的定義比現行寬鬆處與嚴格處都沒對上
severity: minor
blocking: 否
引句:「原檔不在而 `<p>.xz` 是資料夾、或帳上路徑含 NUL 時,應回讀不到而不丟例外」

- 這條只是順帶記錄。我核對了本 repo 現有 551 份 `verdict.json`:`rows` 全是字串清單、都帶 `fails`。所以「合法定義多驗 rows」目前不會誤擋任何現存判定檔。
- 但現行 `fails` 缺鍵視為合法(`res.get("fails", [])`:`scripts/lumos:79855-79856`),spec 寫「verdict.fails 是清單」沒說缺鍵怎麼算。抽出共用輔助時要明寫。
- 另外 S3 的「兩塊」沒定義單位,應寫成「每塊 1 MiB」。

## 逐節結論

- 〈現況〉:已讀,除 C8 外無發現。我逐項核對了函式存在與行為:`_prov_read`、`_prov_check`、`_replay_git_blob`、`cmd_loop_replay` 的 ②③ 順序、`_disposal_round_groups`、`_canary_ledger_scan`、`_loop_review_row`、`_spec_freeze_out_path`、`_write_bytes_atomic`、`seat-check` 讀不到材料只觀測不擋。全部屬實。
- 〈範圍〉〈不做〉:已讀,無發現。
- 〈做法〉共用讀法:有 C1、C2。
- 〈做法〉壓縮指令:已讀。判定檔讀法、寫入順序、離開碼都自洽。只有 C6、C3 兩個交界。
- 〈做法〉技能文件:有 C4、C5。`SKILL.md`、`reference.md` 各一處凍結指令屬實;`_FINISH_ORDER` 守衛只認 `^\d+\.` 清單,spec 的 ①②③ 寫法不會干擾。`commands/INDEX.md` 的「每個二層子指令都歸位」測試,靠 `commands/06` 補一行即可;該測試找 `loop evidence-xz` 或 `` `evidence-xz` ``。
- 〈條款〉:C7、C9。
- 〈預期值表〉:S3 的記憶體式與條款一致。
- 〈實務隱患〉:已讀。我另外確認 Windows 的目錄 fsync 風險(見 C10)。
- 〈回退〉:腳本邏輯自洽,無發現。

### C10 目錄 fsync 在 Windows 無法開啟,壓縮指令在 Windows 上必然 rc1
severity: minor
blocking: 否
引句:「開 `<p>.xz` 做 `os.fsync`、再開所在資料夾做 `os.fsync`」

- `scripts/lumos:67` 有 `_IS_WIN`,工具鏈支援 Windows 安裝。`os.open(目錄)` 在 Windows 會丟 PermissionError。唯讀 fd 做 `os.fsync` 也會失敗。
- 失敗路徑會刪掉剛寫的 `.xz` 並回 rc1,所以該指令在 Windows 上永遠壓不成。CI 只跑 ubuntu,測不到。
- 要寫明目錄 fsync 在 `_IS_WIN` 時略過(降級),或標明本指令暫不支援 Windows。

severity 最高 major;共 10 條,blocking 2 條(C1、C2)。
