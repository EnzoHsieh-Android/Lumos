severity: major

第 3 輪邊界席。自測在 `c439362a8` 的臨時副本、macOS 上跑:rc=0,55 條 ok,0 條沒過,約 31 秒。有兩處本次修補新加的守衛,拿掉後自測照樣全綠;另有五條小問題。

## 發現

### F1 匯出時洗掉 git 變數這道修補沒有任何測試守著
`governance/eval/skills-no-regression/setup_arms.py:22`(上一行 `rev-parse` 同樣)
引句:「raw = subprocess.run(["git", "-C", repo, "archive", sha, *paths], env=_git_env(), capture_output=True, check=True, timeout=120).stdout」

- **場景**:呼叫端帶著 `GIT_DIR` 指向別的 repo 時,沒有 `env=_git_env()` 就會匯出錯的 repo,或直接失敗。
- **缺口**:`selftest.py` 沒有 import `setup_arms`。有人把兩個 `env=_git_env()` 拿掉,自測照樣全綠。
- **修復效果**:行為本身有效。修後帶 `GIT_DIR` 匯出成功,拿掉 env 後是 `CalledProcessError`。

severity: major
blocking: 是
依據: repro: `(臨時副本) sed -i '' 's/env=_git_env(), //g' setup_arms.py && python3.14 selftest.py`;另用腳本設 `GIT_DIR=<空 repo>` 後呼叫 `setup_arms.export("c439362a8", <新目錄>, "skills")`
```
拿掉 env 後的自測:0 個沒過
修後匯出:匯出成功
拿掉 env 匯出:CalledProcessError Command '['git', '-C', ...
```
歸因:未判定。這不是行為回歸,是修補加的守衛沒附測試。查證:`git show 402de1354:…/setup_arms.py` 第 19、20 行沒有 env。

### F2 沙盒擋金鑰資料夾的清單,大半拿掉也不會紅
`governance/eval/skills-no-regression/run.py`,`profile()` 的 `private` 與 `leaks` 兩行
引句:「private = [home / x for x in (".ssh", ".aws", ".gnupg", ".config", ".netrc", ".claude/history.jsonl", ".claude/file-history")]」

- **場景**:把 `.aws`、`.gnupg`、`.config`、`.claude/file-history` 從 `private` 拿掉,再把 `.claude/projects`、`.claude/plugins` 從 `leaks` 拿掉。受測會談就讀得到雲端金鑰、`gh` 登入資料和私人對話紀錄,而受測者的 Bash 連得上網。
- **缺口**:`t_sandbox_blocks_home_writes_and_repo_reads` 的 `hidden` 清單沒有建這幾個路徑。這是讀取防護唯一的驗證。

severity: major
blocking: 是
依據: repro: `(臨時副本) 從 run.py 的 private/leaks 移除上述六項後跑 python3.14 selftest.py`
```
-    private = [... (".ssh", ".aws", ".gnupg", ".config", ".netrc", ".claude/history.jsonl", ".claude/file-history")]
+    private = [... (".ssh", ".netrc", ".claude/history.jsonl")]
0 個沒過
```
歸因:未判定。同 F1,是修補新加的防護缺測試。修前的 `run.py` 沒有 `private` 清單。

### F3 判分途中被強制結束或判分出錯的場次,重跑不會補
`run.py`,`still_needed()` 與 `one()`
引句:「print(f"{out.stem} 已有有效結果,跳過", flush=True)」

- **場景**:受測會談已跑完,判分時按兩次 Ctrl-C。磁碟上留下 `invalid=[]`、`checks={}`、`grade_error="還沒判分"`。
- **結果**:同一道指令重跑會印「已有有效結果」並跳過。彙總把它列為判分失敗加缺場,結論停在無定論。
- **加跑清單也會卡住**:`score.rerun` 只看有效列算下一個次數編號,可能一直排出同一個已存在的編號。這一點是讀碼推論,沒實跑。
- **文件不符**:`report.md` 寫強制結束的場次記成執行中斷、重跑會補,這個時窗不成立。`--regrade` 救得回,所以列小問題。

severity: minor
blocking: 否
依據: repro: `(臨時副本) 用 selftest.bench 造一場,把 run.grade 換成丟 KeyboardInterrupt,再呼叫一次 run.one`
```
留下: [] None {} 還沒判分
T01__after__claude-sonnet-5-6__1 已有有效結果,跳過
重跑回傳: None
```
歸因:有證據的原有漏查。同一支腳本在 402de1354 與 c439362a8 輸出相同。「重跑時會補」那句文件是修補才加的,修前的 `report.md` 沒有。

### F4 `--runs` 打錯資料夾會把逐場清單清成空檔
`score.py`,`main()` 的 `x.runs` 分支
引句:「_atomic_write_text(x.runs, "".join(json.dumps(run_line(r), ensure_ascii=False) + "\n" for r in every))」

- **場景**:`score.py 打錯字 --runs results/runs.jsonl` 讀到 0 場,照樣覆寫,rc 0。`--regrade` 和 `--make-effective` 遇到空批次都會報錯,只有這條不會。
- **後果**:照收尾步驟接著刪掉暫存資料夾,新一批的摘要就沒了。舊版有進 git,還救得回。

severity: minor
blocking: 否
依據: repro: `(臨時副本) score.main(["<不存在>", "--runs", "<有內容的檔>"])`
```
--runs 打錯資料夾後大小: 0
```
歸因:有證據的原有漏查。402de1354 與 c439362a8 同一腳本都得 0。

### F5 用 nohup 跑長批次,關掉終端機仍會停
`run.py`,`run_jobs()`
引句:「old = {s: signal.signal(s, on_signal) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}」

- **場景**:`nohup` 把 SIGHUP 設成忽略,這裡又蓋掉。終端機一關,整批收尾停下,跑到一半的場次作廢,花掉的額度浪費。

severity: minor
blocking: 否
依據: repro: `(臨時副本) 先 signal.signal(SIGHUP, SIG_IGN),再 run.run_jobs,job 內對自己送 SIGHUP`
```
收尾中,正在停掉跑到一半的場次;再按一次強制結束
SystemExit: 中途停止
```
歸因:有證據的原有漏查。兩版輸出相同。

### F6 工具外殼腳本沒加引號,Python 路徑含空白時判分靜靜記零
`setup_arms.py:55`
引句:「sh.write_text(f'#!/bin/sh\nexec {sys.executable} {tool}/scripts/lumos "$@"\n')」

- **場景**:`sys.executable` 在含空白的路徑(例如 venv 放在有空白的資料夾),`bin/lumos` 就執行不起來。
- **後果**:`tasks.py` 只看 `returncode == 0`,兩條 lumos 檢查會記成沒做到,而不是判分失敗。其中一條是硬規則。

severity: minor
blocking: 否
依據: repro: `寫一支 #!/bin/sh + exec <含空白路徑>/python3.14 的腳本並執行`
```
w.sh: line 2: .../邊界-sonnet/sp: No such file or directory
rc=126
```
歸因:有證據的原有漏查。`git show 402de1354:…/setup_arms.py` 第 54 行是同一寫法。

### F7 保留清單裡的 `GIT_CONFIG_` 永遠比不到
`fixtures.py:15`
引句:「NODE_EXTRA_CA_CERTS|(https?|no)_proxy|DOTNET_\w+|ANTHROPIC_\w+|GIT_CONFIG_\w+", re.I)」

`clean_env()` 先經 `_git_env()`,而它已經把所有 `GIT_CONFIG` 開頭的變數拿掉。清單寫「保留」,實際一個都不會帶,屬內部不一致。

severity: minor
blocking: 否
依據: file: `scripts/scenario_probe.py:618`
歸因:未判定。`KEEP` 是修補新增的,但受測者拿到的環境在修前也不含這些變數,行為沒變(修前 `child_env` 同樣經 `_git_env()`,由修補差異讀得)。

## 證據包與表態
- **誤報: E72a2fe1ee26f, E5432acb41fa0, E414ccf025b79 理由:**前者是題目起點裡的字串原始碼,本身也用 `with`;後兩者都由 `with` 關閉。
- **誤報: E91f3b7940b61, Ea5c9fdd1beef 理由:**兩個 `threading.Event` 停止旗標,併發類在本 repo 屬範圍外。
- **誤報: Ed5b93b1fc8fe, E5a56e46e55d3 理由:**自測裡的有界輪詢與送訊號間隔,不是熱路徑。
- **棧別題(Efd5da2dd1c6e、E876b46d7022a、Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176):**沒找到反駁表態的地方。抽看到的外部呼叫都有時限。
- **秘密掃描:**證據包標明沒跑,我也沒另外掃。

## 圖譜與固定席
- **〈技能檔改版評測〉:**PITFALL 宣稱的行為有自測覆蓋且通過;例外是 F3 那個時窗。
- **測試假綠形態、test-quality-handbook、測試執行器、arch-alignment-lens:**不影響。`scripts/test_lumos.py` 只多一個呼叫自測的測試(+10 行)。沙盒那條自測在非 macOS 上直接返回仍印 ok,屬刻意只在 macOS 用。
- **授權與歸屬:**不影響。沒動 vendored 白名單,也沒動 deinit。
- **bound-tests-gate、canary-audit、guard-kill 與其餘只列名的節點:**不影響,`scripts/lumos` 與掛鉤沒改。
- **新增殘留:**沒有。範圍內 `docs/.governance-log.jsonl` 的差異沒有任何 `residual-ask` 列,所以沒有換編號或重問的問題。

## 三問
**① 原問題的修復效果有何行為證據?**
| 組 | 結果 | 證據(c439362a8 上的自測) | 未驗 |
|---|---|---|---|
| G1 | 中止的判分指令記成判分失敗;正常與逾時回報仍成立 | `t_killed_grading_command…`、`t_timeout_kills…`、`t_background_grandchild…` 通過 | 判分時段強制結束的補跑不成立(F3) |
| G2 | 服務錯誤作廢、回合用完不作廢、舊作廢檔不動 | `t_service_error…`、`t_regrade_leaves_voided…`、`t_void_run_is_retried…` 通過 | 無 |
| G3 | 手改一個字與帳上留痕抓得到 | `t_hand_edited_head…`、`t_finish_catches…` 通過 | 218 場成績不變(原始紀錄不在 repo) |
| G4 | 硬規則與次數不足擋得住 | `t_hard_rule_outside…`、`t_too_few_runs…` 通過 | 正式場數字只看了彙總檔與報告相符,沒能重算 |
| G5 | 部分守衛仍逐道拿掉不紅 | F1、F2 | 只改壞了這兩處 |
| G6 | 金鑰變數拿不到;`.ssh`、`.netrc` 讀不到 | `t_env_drops…`、沙盒自測通過 | 其他資料夾沒測(F2);12 場煙霧測試未驗 |
| G7 | 帶外部 git 變數也匯出成功 | F1 的手動重現 | 沒有自動測試;三版匯出結果未逐檔比對 |

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**自測涵蓋的路徑成立。相鄰的例外是 F3。Linux 上的行為與真的呼叫 claude 的路徑沒驗。

**③ 同一案例修前修後各是什麼?**F3、F4、F5 兩版實跑結果相同。F6 是讀兩版原始碼相同。F1、F2 是修補才加的行為,修前沒有對應守衛。F7 修前修後受測環境都不含 `GIT_CONFIG`。沒有找到有證據的修復回歸,但以上未驗範圍不代表整體沒有回歸。

實驗目錄已用指定的字面路徑刪除,repo 沒有改動。

最高等級:major,共兩條(F1、F2)。
