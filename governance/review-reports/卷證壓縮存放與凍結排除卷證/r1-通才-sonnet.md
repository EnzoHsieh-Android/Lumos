severity: major

我讀完整份快照(145 行),也對照了 scripts/lumos 裡 spec 點名的函式。固定席:尾端沒有附到合約節點。計劃連結的 `loop-convergence-recording` 與 `pitfalls-code-loop` 兩篇,我在 `Systems/` 查過,沒有 ★INVARIANT★、★IRREVERSIBLE★、★CHECKPOINT★ 行,所以沒有合約可破壞。

### C1 處置閘與凍結還會讀 `--spec <凍結 patch>` 這個路徑,讀入口清單漏了它
severity: major
blocking: 是
引句:「當判定輪全席與資安席的報告和快照都只剩壓縮檔時,處置閘的留痕重驗、資安席、引句核對、嚴重度對帳、回顧卷證判斷應跟壓縮前的判定完全一樣」

- 漏掉的路徑:技能文件教的問閘與凍結指令都帶 `--spec <凍結 patch>`(reference.md 的 `loop status --disposal --spec`、`loop replay --freeze --spec`)。代碼審的 `result_sha256` 就是這份快照的雜湊。
- 讀法:`_loop_status_disposal` 第一步 G3 呼叫 `_hash_chain_check`,它用 `_sha256_file(spec_path)` 直接讀這個檔。`OSError` 往上丟,印「擋下:--spec 指的文件讀不到」後回 rc2。
- 出處:file: `scripts/lumos:41814`、file: `scripts/lumos:22136`。
- 失敗場景:壓縮指令允許壓判定輪快照,例如 REVISIT 那條分支的 r5 快照。壓完刪原檔,再跑 `lumos loop status --disposal --spec <rN-snapshot.patch>`,回 rc2。
- 凍結同樣中招:`cmd_loop_replay` 凍結端第一趟 `_loop_status_disposal(parsed, loop_id, spec, …)` 沒帶 `spec_sha_override`,也會 rc2。報錯訊息講成「帳形狀進不了 d5」,指錯方向。
- 現況敘述漏列:「現況」與〈範圍〉2 的入口清單沒有 `_hash_chain_check`、`--spec` 這一路。
- 同族還有 `_codeloop_pass_spec_arg`(file: `scripts/lumos:79744`),它要求 `(root / hint).is_file()`,壓縮後會退回 `<凍結 patch>` 佔位。
- 預期值表:S5 沒寫 `--spec` 怎麼給。照字面實作,S5 若重跑同一條 `--spec` 指令就紅;只要不給 `--spec`,測試又測不到真實用法。
- 需補的決定:讀側要讓 `--spec` 也走共用讀法並驗解壓後指紋,或明定壓縮後要改傳哪個路徑。

### C2 壓縮指令的「安全範圍」理由與 intake 的讀法矛盾
severity: minor
blocking: 否
引句:「只收 repo 裡 `governance/review-reports/` 底下、而且被這個 repo 審查帳某筆帳列當 report/snapshot/intake 路徑記過的一般檔」

- 〈做法〉說只收帳上記過的檔,是因為其他讀卷證的程式照檔名去找。
- intake 屬於帳上記過的檔,但 `_intake_dir_status`(file: `scripts/lumos:20088`)用 `d.glob("*intake*.md")` 找 intake。
- 輸入→預期:壓 `r1-intake.md` 成 `r1-intake.md.xz` 後,doctor 的 I 節判定該迴圈「missing」(前掃留痕缺席)。這是提醒不是擋閘。
- 這與 spec 自己的安全前提相悖。範圍 2 的入口清單與 S5 都沒提這條讀者。
- 需補的決定:把 intake 排出可壓範圍,或讓這條 glob 認 `.md.xz`。

### C3 壓縮指令的「驗證後才換上位」與「沿用 `_write_bytes_atomic`」互相衝突,暫存檔殘骸也沒防
severity: minor
blocking: 否
引句:「原子寫入沿用 scripts/lumos 既有的位元組原子寫入函式」

- `_write_bytes_atomic`(file: `scripts/lumos:35041`)是寫暫存檔後立刻 `os.replace`,中間沒有解壓驗證的空檔。
- 同一段〈做法〉卻要求「解壓暫存檔、比對 sha256,一致才用 `os.replace` 換成 `<p>.xz`」。
- 照第一句實作,只能在記憶體裡驗位元組,驗不到落地的檔。照第二句實作,就不能沿用該函式。S11「換上位丟 OSError」的注入點因此不明確。
- 暫存檔名 `…tmp-wlf`(或新取的名)沒有進 `.gitignore`。`.gitignore` 目前只有 `governance/replay/*/.verdict*.tmp` 這類先例。
- 行程被 SIGKILL 時,殘骸會留在 `governance/review-reports/<編號>/`,下一次 `git add governance` 就把它提交進去,可能是半個 100MB 檔。try/finally 管不到 SIGKILL。

### C4 提醒門檻的邊界寫成大於等於,與引的平台規則差一位元組
severity: minor
blocking: 否
引句:「`canary record` 的 --report / --snapshot / --intake 檔大於等於 50 MiB 時照記帳」

- 〈依據來源〉引的平台規則是「超過 50 MiB 警告」。
- S12 預期 `50 MiB` 剛好要印提醒,而平台對剛好 50 MiB 並不警告。
- 只提早提醒、不誤擋,所以是精度問題。預期值表的「來源」欄也支撐不了「剛好 50 MiB 要印」這個邊界。
- 把邊界改成「大於 50 MiB」,或在表裡說明這是自定的提早一個位元組。

### C5 記憶體數字的量法沒定,600 MiB 的餘裕與 2 到 3 倍的估計都站不穩
severity: minor
blocking: 否
引句:「三份都判 unreadable、不丟例外;第一份尖峰記憶體低於 600 MiB」

- 炸彈那份(512 MiB 上限)若累積輸出才判斷超限,尖峰約 512 MiB 加一段加直譯器基底。離 600 只剩幾十 MiB。
- 量法沒寫:是行程的 `ru_maxrss`,還是 tracemalloc?在 test_lumos.py 切片同行程裡,基底記憶體不定,會飄。
- 正常檔的估計是 124 MB 那份「約 300 到 400 MB」。文字解碼是 CPython 的規則:解出的 str 只要含一個大於 U+FFFF 的字元(如 emoji),整段都用 4 位元組一字元。
  - ASCII 為主的 124 MB 快照解出來就接近 500 MB。
  - 加上位元組本身與串接時的暫時副本,超過 600 MB,估計偏低。
- 引句見 line 112:「124 MB 那份約 300 到 400 MB,實作時量一次(見 REVISIT)」。
- 同一支檔現在讀原檔也一樣吃這個解碼成本,所以不是新增的風險,但 spec 的數字要改,S3 的量法要寫明。

### C6 相容一節漏了舊版工具讀新卷證
severity: minor
blocking: 否
引句:「技能文件改了凍結指令後,進行中的迴圈前幾輪用舊指令、後幾輪用新指令。」

- 這一條只講技能文件新舊混用。
- 沒講已壓縮的卷證被舊版 lumos 讀到會怎樣:舊版只讀原檔,判「讀不到」,處置閘紅。
- lumos 是安裝版,可能停在舊提交,記憶也記了「安裝版停在本機 main 不會自己更新」。CI 用 repo 內的 scripts/lumos 沒事,但其他機器或消費專案的舊安裝會誤擋。
- 〈回退〉只講還原實作提交,沒講這個情境與升級順序。

### C7 範圍夾帶與驗收只有單一分支
severity: minor
blocking: 否
引句:「那條分支壓完第 5 輪快照、推上去之後,對它跑一次處置閘與凍結判定」

- 範圍 6(凍結排除)已從源頭止血。範圍 1 到 5 動了六個讀入口與凍結、回放,服務的是已經超限的存量(目前只有一條分支)。
- spec 沒評估更小的路:為那份超限快照開新一輪(排除卷證的小快照)當判定輪。
- 也沒說明為何不做:是因為資安席那幾筆帳的 r5 檔仍被要求留在 HEAD,還是成本。〈要人裁〉也沒列這個取捨。
- REVISIT 的驗收綁在另一條分支與另一個 repo 的檔名。那條分支若改走別條路,`when-file` 永不觸發,只剩 `by` 日期。
- 這不阻擋實作,但「不加它為什麼不夠」只對 S13 講清楚,對範圍 1 到 5 沒講。

### C8 回退用的一行解壓指令不安全
severity: minor
blocking: 否
引句:「`python3 -c "import lzma,sys;open(sys.argv[1][:-3],'wb').write(lzma.open(sys.argv[1]).read())" <p>.xz` 逐檔解」

- 它直接覆寫原路徑,不先驗解壓內容的指紋。
- `lzma.open(...).read()` 對檔尾多接的垃圾資料是靜默忽略的(LZMAFile 的 trailing error 行為),與讀側「後面多接資料一律當讀不到」的規則不一致。
- 回退時用這條指令解出來的檔,可能比讀側當時接受的更寬鬆。
- 建議回退步驟改寫成「解到暫存檔、驗指紋、再換上位」。

### 逐節結論
- 名詞、範圍 1、3、5、6、不做、PRIOR-ART:已讀,無獨立發現。
- 現況敘述的函式名與行為都對得上(`_prov_read`、`_prov_check`、`_replay_git_blob`、`_report_reader`、`_severity_check_row`、`_retro_has_dossier`、`_BOOKKEEPING_DIRS`、`cmd_quote_check`)。漏列的是 C1 與 C2。
- 技能文件兩處「凍結材料」確實存在(skills/lumos-code-loop/SKILL.md:33、reference.md:607)。
- 預期值表與依據來源:除 C4、C5 外已讀,無發現。
- 〈要人裁〉:沒有把該定的事推給人,也沒有擅自定掉該問人的事。
- 實務隱患各類逐項(金流、對外送出、不可逆、守衛面、資安、併發、資源、效能、推送):除 C3、C5、C6 外已讀,無發現。

前掃留給審查席的三件事:
- (一)門檻:見 C4。
- (二)512 MiB 上限與 600 MiB 的關係:見 C5。
- (三)S5 讀入口漏項:逐條放行經 `_report_reader` 進 `_prov_read`,這條有涵蓋。真正漏的是 `--spec` 的 G3 與 intake 的 glob(C1、C2)。

最高等級 major,blocking 1 條(C1)。
