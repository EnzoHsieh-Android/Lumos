severity: major

我只審了凍結快照,也核對了程式現況。兩個固定席節點(`Systems/loop-convergence-recording`、`Systems/pitfalls-code-loop`)都是 0 條合約,我讀了它們的 KEY、PITFALL、RULE 行,判斷如下。

- 沒有合約被破壞。
- `loop-convergence-recording` 的判定回放那行 KEY 寫「卷證 HEAD blob」。範圍 3 之後,壓縮後記的是 `.xz` 的 blob,所以寫回時要補這句,現在不衝突。
- `pitfalls-code-loop` 的兩行 KEY 說 `pitfalls --diff` 與留痕豁免都排除 `governance/review-reports/`,簿記目錄共用一組常數(`_BOOKKEEPING_DIRS`)。凍結指令排除整個卷證資料夾跟它們同向,不影響。這兩行是佐證,spec 的依據來源表沒引用,可以補上。

### C1 `--spec` 直接讀快照檔,S5 的「判定完全一樣」在壓縮快照時不成立
severity: major
blocking: 是
引句:「當判定輪全席與資安席的報告和快照都只剩壓縮檔時,處置閘的留痕重驗、資安席、引句核對、嚴重度對帳、回顧卷證判斷應跟壓縮前的判定完全一樣」

〈現況〉列的入口漏了一條:處置閘的 G3 雜湊鏈。代碼審慣用的 `--spec` 值就是凍結 patch 本身。
- 證據在 `scripts/lumos:26464`,以及技能指令表 `skills/lumos-project-notes/commands/06-代碼審與推送.md:7`(`loop replay --freeze --spec <凍結 patch>`)。
- `_loop_status_disposal`(`scripts/lumos:41814`)呼叫 `_hash_chain_check([latest], spec, ...)`,直接讀這個路徑。讀不到就丟 OSError,印「--spec 指的文件讀不到」並回 rc2。
- `cmd_loop_replay` 凍結端第一趟(`scripts/lumos:1395`)也帶著同一個 `spec`。

例子:把最後一輪 `rN-snapshot.patch` 壓成只剩 `.xz`,再跑 `lumos loop status <編號> --disposal --spec governance/review-reports/<編號>/rN-snapshot.patch`。預期跟壓縮前一樣通過,實際 rc2,而且連 G3 這步都進不去。

S7 要「凍結時卷證只剩壓縮檔」,但 `--spec` 在第一趟凍結就會被擋。S7 的測試如果 `--spec` 指到別的檔,就測不到這個洞。

spec 要二選一寫明:
- 讀 `--spec` 也走共用讀法。
- 或規定 `--spec` 指到的那份快照不准壓,並在壓縮指令拒絕。

### C2 跑滿回顧的證據檢查另有 `is_file`,spec 沒列,壓縮報告會讓回顧變過期
severity: major
blocking: 是
引句:「`_retro_has_dossier`(原檔或壓縮檔在都算有卷證)」

spec 只改了 `_retro_has_dossier`(`scripts/lumos:25183`)。回顧檔的合格檢查 `_cap_retro_check` 另有一處(`scripts/lumos:25609-25610`):
- `evidence` 裡每個報告路徑都要 `_under_root(root, nx).is_file()`。
- 報告被壓成 `.xz`、原檔不在時,會報「是帳上的報告,但檔案現在不存在」。
- `_cap_retro_status`(`scripts/lumos:25636` 起,處置閘第八步、`loop next`、doctor 都叫它)會因此把已記回顧判成 stale,處置閘第八步擋下。

例子:已記好的回顧,evidence 指到 `r2-xxx.md`,壓縮該報告後處置閘第八步由通過變擋下。這跟 S5 的「回顧卷證判斷一樣」直接矛盾。

修法:這處也改成「原檔或 `.xz` 是檔」,並且加進 S5 或另開一條有測試的條款。

### C3 其餘直接讀卷證檔的入口沒列(不影響處置閘判定,但壓縮後會悄悄失效)
severity: minor
blocking: 否
引句:「`cmd_quote_check`(手動指令,讀使用者給的路徑)」

壓縮指令允許壓 `intake_path` 與報告檔,但下列入口讀不到壓縮檔:
- `_intake_dir_status`(`scripts/lumos:20089-20102`)用 `glob("*intake*.md")`。intake 被壓成 `.md.xz` 後判成 `missing`。它只影響非 code 迴圈的 doctor 滾動窗和處置閘尾段的提醒,不擋。
- `cmd_seat_check`(`scripts/lumos:42397` 起)直接讀報告,材料裡若列了快照也直接讀。
- `cmd_report_normalize --items` 直接讀報告。
- `_codeloop_pass_spec_arg`(`scripts/lumos:79746`)的 `is_file()` 讓印給人照貼的 `--spec` 回成佔位字。

建議二選一:這幾處也走後援,或在壓縮指令明寫這些不涵蓋。「只收帳上記過的檔」並沒有把這些入口排除。

### C4 提醒門檻 50 MiB 的邊界跟 spec 自己引的平台文件對不上(前掃一)
severity: minor
blocking: 否
引句:「當記帳的報告、快照或收貨紀錄大於等於 50 MiB 時,記帳應照常寫入而且離開碼不變」

spec 自己的 PRIOR-ART 與依據表寫的是「超過 50 MiB 警告」,條款卻寫「大於等於」。預期值表第一筆用剛好 50 MiB 要求印提醒。這樣在剛好 50 MiB 時平台沒警告,工具卻先喊。

邊界只差一位元組、也只是提醒,所以是精度問題。三處(做法、S12、預期值表)寫成同一個方向即可。

### C5 記憶體數字三處對不上,而且 512 MiB 上限不是記憶體上限(前掃二)
severity: minor
blocking: 否
引句:「第一份尖峰記憶體低於 600 MiB」

- S3 的 600 MiB 只在「超過上限就丟掉已吐出的塊、不 join」的實作下成立。若累積塊再 `b"".join`,到 512 MiB 就會有約 1 GiB 的尖峰。
- 判讀時該卷證在測試行程裡讀,行程本身有基底 RSS,餘裕只有 88 MiB。
- 〈實務隱患〉寫的「約 2 到 3 倍」套到上限內的合法檔(例如 400 MiB),尖峰會到 1 GiB 以上,不是 600 MiB。所以 512 MiB 只擋炸彈,不是記憶體上限。

建議條款改寫成「超過上限時不再累積,尖峰不超過上限加一塊」,並說明合法大檔不在 600 MiB 保證內。

### C6 處置閘重複解壓次數估得偏低
severity: minor
blocking: 否
引句:「以最大那份估計多花 1 到 2 秒,不做快取」

處置閘對判定輪每一席各讀一次快照(`scripts/lumos:41427` 的迴圈走 `_prov_check`),資安席又讀兩次(`scripts/lumos:41405`、`scripts/lumos:41448`),另有引句核對。一個 6 席的迴圈約 10 到 12 次解壓,以 124 MB 約 0.35 秒算約 4 秒,不是 1 到 2 秒。不影響正確性,但 REVISIT 量測時要按次數算,而不是只量單次。

### C7 壓縮指令寫的是「驗過才換上位」,但引用的原子寫入函式做不到;暫存檔名也沒進 `.gitignore`
severity: minor
blocking: 否
引句:「原子寫入沿用 scripts/lumos 既有的位元組原子寫入函式。」

`_write_bytes_atomic`(`scripts/lumos:35041`)是一次呼叫寫暫存、直接 `os.replace`,中間沒有「解回來比對」的位置。要做到範圍 4 的順序,只能在呼叫前先對記憶體裡的壓縮位元組驗過,等於驗的不是落地那份。spec 要明講是哪一種:
- 先驗記憶體位元組,再呼叫。
- 或自寫暫存、驗、replace,這樣就是新寫一份。

這個函式的暫存名是 `*.tmp-wlf`,`.gitignore` 沒有它。強制中斷留下的暫存檔會被 `git add governance` 一起提交,類似現有 PITFALL 提到的 `.verdict.tmp`。

### 各節結論
- 名詞、現況、範圍、不做:已讀。現況列的入口,C1 到 C3 是漏掉的部分;其餘宣稱已逐一對過程式(`_prov_read`、`_replay_git_blob`、`_severity_check_row` 的 `trust_sha`、`_disposal_security_step` 讀兩處、`_BOOKKEEPING_DIRS` 都屬實)。
- 凍結指令改動位置:SKILL.md 第 33 行與 reference.md 第 607 行兩處屬實。reference.md 第 48 行的 `/tmp` 副本如 spec 所說不在範圍。lumos-design-loop 的 templates.md 與 lumos-project-notes 的 05、06 都沒有另一條代碼審凍結指令,不用多改。
- 資安席「看過的檔涵蓋最後一版」:新舊指令混用時,新快照的檔較少,所以只會讓「沒看過」更少,結論成立。派工鏡頭與 fix-check 走 git 範圍,不讀卷證快照,不受排除影響。
- 文件內部交叉引用:〈回退〉、〈要人裁〉、〈實務隱患〉資源一條、REVISIT、`[[Issues/審查快照層層包進前幾輪卷證會超過推送單檔上限]]`、`[[Projects/改制回測_計劃]]`、`[[Projects/代碼審資安席_計劃]]` 都找得到。
- 實務隱患:金流、對外送出、併發的排除理由成立。不可逆那步的保護成立,但前提是 C7 的驗證順序要寫明。資源(C5、C6)與相容(C1、C2)是這次的缺口。回退段沒有發現,只是壓縮後再回退時要先解回原檔,spec 已寫。

最高等級 major,blocking 2 條(C1、C2)。
