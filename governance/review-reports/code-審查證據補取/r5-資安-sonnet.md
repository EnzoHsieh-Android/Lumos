severity: major

## F1 Windows 上半截檔復原整段失效,記錄照樣刪掉

severity: major
blocking: 是
引句:「if n in ids and p.is_file() and os.path.realpath(p) == os.path.join(top, n):」
file: `scripts/evidence_sparse.py:176`
依據: 讀程式,加 `ntpath` 模擬。沒有在真的 Windows 上跑。README 列了 Windows PowerShell 安裝,CI 沒有 Windows 工作。
歸因:有證據的修復回歸(靜態比對兩版,執行面只有模擬)

1. `n` 是 git 給的路徑,分隔符是 `/`。`os.path.join(top, n)` 在 Windows 上保留這些 `/`。`os.path.realpath(p)` 回的則全是 `\`。
2. 兩邊永遠不相等,每個名字都被跳過。迴圈走完後照樣執行 `note.unlink()`。
3. 攻擊路徑(第③類,非刻意):
   - 誰:Windows 使用者,或照常操作的 AI。
   - 從哪:稀疏工作樹的補取中斷(磁碟滿、按 Ctrl-C)之後的下一支指令。
   - 送什麼:「正在補」的記錄加半截檔。
   - 拿到什麼:指令放行,拿殘缺的證據去算。記錄已刪,以後也不會再補。
4. 修前的 `_half_written` 只用 `is_file()` 和 `is_symlink()` 判斷,不比對路徑字串。
5. 本席的嚴重度錨只列任意碼、外洩、繞登入。我仍標 major,因為 S23、S25 的保證在一個有宣告支援的平台上整個消失,而且不出聲。
6. 修法方向:兩邊都先過 `os.path.normpath`(或 `normcase`)再比,並補一支用 `ntpath` 的案例。

```
$ python3.14 -c '…ntpath…'
normpath(join(top,x)) → C:\w\repo\governance\review-reports\甲\r1-a.md
join(top,x)           → C:\w\repo\governance/review-reports/甲/r1-a.md
相等? False
```

## F2 autocrlf 以外的取出轉換,半截檔認不出,被當成完整

severity: minor
blocking: 否
引句:「return next((w for w in (blob, blob.replace(b"\n", b"\r\n")) if w.startswith(have)), None)」
file: `scripts/evidence_sparse.py:191`
依據: 兩版實跑。
歸因:有證據的修復回歸

1. 新寫法只拿兩個候選去比:原始 blob,以及全部換成 CRLF 的版本。修前用的是 `cat-file --filters`,跟實際取出時的轉換一致。
2. `.gitattributes` 有 `ident` 時,磁碟版的 `$Id$` 已展開,兩個候選都不是它的延續。復原回 rc=0、記錄刪掉、檔仍是半截。
3. 版本庫那份本身混有 CRLF 和 LF,又設 `eol=crlf` 時,第二個候選會變成 `\r\r\n`,結果相同。
4. 依同一段程式推論,`working-tree-encoding` 和 smudge 過濾器(例如 LFS)也一樣。這兩種我沒跑。
5. 攻擊路徑(第③類):使用者照常操作;補取中斷後的下一支指令;送的是記錄加半截檔;拿到的是殘缺證據照算。前提是證據資料夾套到這類屬性。本 repo 的 `.gitattributes` 只管 `*.ps1`,所以標 minor。
6. 不想執行過濾器的方向是對的。認不出時可以改成擋下並保留記錄,不要默默刪記錄。例如磁碟版不是完整版、這份又套了轉換屬性時就擋。

```
ident  修前:復原後 b'…line2\nline3\n'  記錄已刪
ident  修後:復原後 b'…line2\nli'       記錄已刪  rc=0
混合換行 (blob=a\r\nb\nc\nd\n, eol=crlf)
       修後:完整 b'a\r\nb\r\nc\r\nd\r\n' → 復原後 b'a\r\nb\r\nc\r\nd'  記錄已刪  rc=0
```

混合換行那格只跑了修後。修前會認得是由 `--filters` 的語意推得,沒實跑。

## F3 復原時的 git 呼叫仍會執行目錄自帶的 core.fsmonitor

severity: minor
blocking: 否
引句:「rows = self._must(self._run("ls-files", "-s", "-z", "--", ROOT + "/", timeout=60)」
file: `scripts/evidence_sparse.py:170`
依據: 兩版實跑;`Systems/hook信任邊界` 寫明對不信任的 repo 下 git 要固定關 `core.fsmonitor`。
歸因:有證據的原有漏查

1. 補取走的 `_lens_git` 沒帶 `_git_untrusted_c()`。
2. 有「正在補」的記錄、且 `.git/config` 設了 `core.fsmonitor` 時,跑 `prose-lint` 會執行那支程式。修前修後都一樣。同一個目錄沒有記錄檔、也沒開稀疏取出時不會跑。
3. 誰:給出整個目錄(含 `.git`)的人。從哪:任一支 lumos 指令。送什麼:`.git/config` 加記錄檔。拿到什麼:執行任意程式。
4. 標 minor 的理由:clone 帶不進 `.git/config`,要刻意偽造 `.git`,使用者自己跑 `git status` 也會中。S31 只承諾不跑「內容轉換程式」,這句成立。
5. 順帶一提:需要證據的指令接著走 `sparse-checkout add`,照樣會跑 smudge。這是取出本身的行為,這次沒改。

## 三個問題的回答

**① 原問題修好了嗎**

| 上一輪項目 | 判定 | 同一案例證據 |
|---|---|---|
| e1:復原不執行內容轉換程式 | 這條路徑已修好 | 我的案例(evil 過濾器加半截檔):修前「轉換程式有跑」,修後「沒跑」,兩版檔案都補完整。`-k evsp_recover` 4 過 |
| e1:索引鎖還在也復原得完 | 修後成立 | `t_evsp_recover_runs_nothing` 通過。修前沒跑同一案例 |
| 中間是捷徑不寫到外面 | 修後成立(POSIX) | 同一支測試通過。修前未判定 |
| e3:補不完整時講原因 | 修後成立 | `-k evsp_undo` 5 過。修前未判定 |
| e4、e5:兩支掛鉤講對原因 | 修後成立 | `-k evsp_other` 2 過。修前未判定 |

**② 正常、錯誤與相鄰路徑**
- `-k evsp_half` 12 過、`-k evsp_broken` 6 過、`-k evsp_hook` 5 過。這些是 macOS 上的結果,不涵蓋 F1、F2。
- 另試「資料夾唯讀、建不出證據檔」:連跑兩次都是 rc=2 擋下,沒有第二次默默放行。
- 掛鉤新增的附加段都是寫死的字串,沒有外來文字進派工詞。

**③ 新發現的兩版結果**
- F1:修前不比路徑字串,修後永遠跳過(Windows 實機未跑)。
- F2:`ident` 案例修前補得回,修後補不回。
- F3:修前修後相同。

## 三類面向與證據包判讀

- ① 提示注入:已看,無。
- ② 讀寫與執行越界:只有 F3。復原寫檔限於索引裡有、且沒經過捷徑的路徑。
- ③ 非刻意就能繞過的守衛:F1、F2。
- 角色卡 `be-api-compat`、`be-authz`:這個 repo 沒有對外端點,無適用。
- `Eb0f892710d95`、`Eaf7ca43ecd50`(效能、併發):不在本席範圍,pitfalls 併發題照共同說明標誤報。
- 五題棧別表態:沒看到可反駁的資安面。
- 秘密掃描是 off:我只看了修補差異的程式段,沒看到密鑰或信箱。整份快照沒有另外掃。

## 未驗範圍
- 沒跑全套。
- 沒在 Windows 上跑。
- 沒重審完整快照中與這次修補無關的部分。
- 沒讀上輪席報告。

實驗複本 `/tmp/lumos-seat-work/code-審查證據補取/資安-sonnet` 已照指定指令刪除。原 repo 沒有改動。

結束
