severity: major

## F1 外掛守衛 t_ledger_mod_git_paths_one_newline 擋不住 `gitLine(...).trim()`
severity: major
blocking: 是
引句:「trims = _re.findall(r"\.stdout\s*\.\s*(?:trim|trimEnd|trimStart|split)\s*\(", src)」
file: `mods/claude/lumos-ledger/hooks/register.ts:155`
來源:https://git-scm.com/docs/git-rev-parse (git 文件只說每個值印一行;我本機實測路徑原樣加一個 LF、不加引號)

失敗場景:
- 這支測試是 CI 的後備,因為 CI 跑不了外掛自己的測試。它只比對字面的 `.stdout.trim(`。
- 把 register.ts 的取根改成 `const top = gitLine(r.stdout).trim()` 與 `const common = gitLine(c.stdout).trim()`。這就把 G1 修掉的那個 bug 原樣放回去,目錄名結尾的空白和換行又被吃掉。
- 在我的臨時 clone(修後版 a3e23eb12)套用這個改動,跑 `python3.14 scripts/test_lumos.py -k ledger_mod_git_paths`,輸出是 `✓ git 輸出不用 trim、split 處理`、`4 passed, 0 failed`,全綠。
- 另外兩種改法也同樣全綠:先 `const rawTop = r.stdout` 再 `rawTop.trim()`;把 `io.run` 的參數先放進變數 `argv2`,裡面同時放兩個旗標。原因是 `io.run\(\s*\[` 只認字面陣列。
- 外掛自己的 ledger.test.ts「工作樹目錄名以換行或空白結尾」會抓到第一種改法。我沒能跑它,理由見「未驗範圍」。我手算:假的 git 回 `/wt/x\n\n`,`gitLine` 後是 `/wt/x\n`,`.trim()` 後是 `/wt/x`,與預期不符。所以只有本機的外掛測試擋得住,CI 擋不住。
- 歸因:修後新增守衛的盲點。修前版 2bcc74d84 沒有這支測試,register.ts 還是 `r.stdout.trim().split('\n')`。
- 兩版同一案例:修前的 trim 寫法,修後的守衛抓得到;修後再加 `.trim()`,守衛抓不到。
- 判不準處 ⚠:改法是否「合理」,以及 CI 少了外掛測試是否能被接受。因為這支守衛明說自己是 CI 的唯一後備,我照「測試抓不住錯」標 major。

## F2 結構守衛修補後,以 `+` 串接組出的 git 命令從抓得到變成漏掉
severity: minor
blocking: 否
引句:「if isinstance(a, (_ast.List, _ast.Tuple, _ast.Starred)):」
file: `scripts/lumos:36893`
來源:https://docs.semgrep.dev/writing-rules/data-flow/taint-mode/overview (Semgrep 的 sink 預設只比對完全相符、不鑽子運算式;但 source 預設連子運算式一起算)

失敗場景:
- 碼 `run(["git","rev-parse"] + ["--show-toplevel"]).stdout.strip()`,`_gp_flag_call` 只往 List、Tuple、Starred 裡走,碰到 BinOp 就停。
- 修前版(2bcc74d84)點得到,修後版(a3e23eb12)漏掉。我在兩版的守衛函式上跑同一段程式碼確認。
- 同一批探針裡,修後版另外漏的有:`cmd=[...]` 這類 keyword 參數、旗標放在變數、`str.strip(x)`、`.replace("\n","")`、`.partition`、`[:-1]`、`with ... as r`、增強指派 `+=`、跨函式回傳、`self.x`、模組全域變數。這些修前版也一樣漏,不是修補造成的。
- 歸因:`+` 串接這一條是有證據的修復回歸。其餘是原有盲點。
- 降為 minor 的理由:scripts/lumos 與 scripts/hooks/claude/*.py 裡每一處路徑旗標字面,我都列過了,全是直接參數;repo 裡沒有這個寫法。

## 對照
- Semgrep taint mode(https://docs.semgrep.dev/writing-rules/data-flow/taint-mode/overview):
  - 對齊:來源子運算式整個受污染;預設只在函式內追;sanitizer 清洗。`_git_line(...)` 等同 sanitizer。
  - 不同:Semgrep 預設污染會穿過函式呼叫。本守衛刻意只穿 str、Path 等包裝,並用 `_lens_git(root,"ls-tree")` 的案例避免誤報。
  - 刻意不做:跨函式、物件屬性、全域變數、propagator。守衛註解和議題都已寫明。
- CodeQL、Pysa、pylint 外掛:時間不夠,沒查。
- git rev-parse 實測(git 2.39.2,macOS):
  - `--show-toplevel`、`--path-format=absolute --git-common-dir`、`--absolute-git-dir` 都印絕對路徑加一個 LF。
  - `--git-dir` 印 `.git`,`--git-path index` 印 `.git/index`,`--show-prefix` 印 `sub dir\n/\n`。以上都是相對路徑。
  - `--show-superproject-working-tree` 在非子模組時完全不印,連換行都沒有。
  - 目錄名含換行、尾端空白、tab、雙引號、反斜線、中文時都原樣輸出,沒有 core.quotePath 式的引號或跳脫。
  - macOS 的 APFS 建不出非 UTF-8 目錄名,所以 U+FFFD 替換的情況沒驗到。
  - 所以「只去一個 LF」在這些情況下都成立。
- Node 端:用 `spawnSync(encoding:'utf8', env LC_ALL=C)` 跑,CR 保留(Python 文字模式則會改掉 CR,已由新議題涵蓋);目錄名帶 `\n`、`\n\n`、尾端空白、中文時,`gitLine` 結果都等於 realpath。
- git 文件(https://git-scm.com/docs/git-rev-parse):
  - 另外兩個印路徑的旗標 `--shared-index-path`、`--resolve-git-dir` 不在 `_GIT_PATH_FLAGS` 裡。repo 沒有用到,所以不報。
  - 文件也沒說 Windows 是否 CRLF。外掛的 `startsWith('/')` 判斷本來就把 Windows 路徑當暫時失敗,不新增問題。
- 不重報的項目:shell 掛鉤命令替換吃結尾換行、目錄名含 CR 被文字模式改掉、scenario_probe.py、bypass-ask-hook 的 `_git_out`。這四項新議題與進度已涵蓋,我看過程式。`_git_out` 是對所有輸出 strip,只用來判斷是否在暫存根底下。
- 改成分兩次問後,最壞時間從一次 3 秒變成兩次各 3 秒,但判定有 10 分鐘快取,不致命。
- `$.process.run` 是引擎自己的函式,我讀不到實作,沒法確認它是否改動 stdout。外掛測試是用假的 run,不涵蓋這點。

## 三問與已驗主張(都在我的臨時 clone 跑,修前 2bcc74d84、修後 a3e23eb12)
- ① G1 修復效果:修後 register.ts 分兩次問、各用 `gitLine`。Node 實跑確認 `gitLine` 對換行或空白結尾的目錄名都還原成真實路徑(見「對照」)。修前的一次問兩個再 `trim().split('\n')`,依 git 輸出格式必壞;我沒在修前版跑外掛測試。
- ② 修補處的正常、錯誤與相鄰路徑:
  - 修後版跑 `-k git_path_strip`、`-k ledger_mod_git_paths`、`-k git_toplevel_keeps`、`-k hooks_git_root`,全綠(40、4、12、5 項通過)。
  - 對真檔的結構守衛 0 筆,與 G2 要求一致。
  - 修前版同一守衛函式對真檔也是 0 筆,誤報是 fixture 案例層級,不是真檔。
  - G2 的 fixture 放行案例(內聯 `_git_line` 之後讀檔或取名字再 strip)在兩版探針的結果:修前 HIT(誤報)、修後 miss(已修),符合預期。
  - 代價是 F2。
- ③ 同一案例前後:F1 在修前版沒有守衛,修後有守衛但盲;F2 修前 HIT、修後 miss。

未驗範圍:
- `claude plugin test mods/claude/lumos-ledger` 被我的 Bash 守衛擋下(命令含 claude 一詞),所以外掛 TypeScript 測試沒跑,上面 ledger.test.ts 的結論是手算與 Node 模擬。
- 修前版的 `-k` 測試沒跑。
- 事件帳外掛在真引擎裡的行為沒驗。

已刪臨時目錄:`/tmp/lumos-seat-work/code-取git路徑只去一個換行/世界-sonnet`。沒有留下紅測試的 gctl-run-* 現場。

全份最高:major
