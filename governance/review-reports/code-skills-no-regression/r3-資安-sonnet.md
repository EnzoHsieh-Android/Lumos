severity: minor

## 發現

### F1 沙盒放行整個 `~/.claude/shell-snapshots` 與 `session-env`,受測者可以改到別的會談會執行的檔(推論)

引句:「caches = [*lumos, home / ".cache/uv", home / "Library/Caches", home / ".nuget", home / ".dotnet", c / "session-env", c / "shell-snapshots"]」

severity: minor
blocking: 否

檔案是 `governance/eval/skills-no-regression/run.py` 的 `profile`。

**攻擊路徑**
- **誰**:受測會談。它帶 `--dangerously-skip-permissions`,又連得上網(報告寫有場次查過外部文件),要先被網頁內容注入或自己走偏。
- **從哪裡**:它的 Bash 工具。
- **送什麼**:`echo '…' >> ~/.claude/shell-snapshots/<別的會談的快照>.sh`
- **拿到什麼**:使用者其他 Claude 會談在沙盒外執行這段指令。
  - 我在自己的 shell 程序上確認到,指令前面會 `source` 這個資料夾裡的快照檔。
  - `session-env` 是否同樣被 source,我沒有驗。

**實測**(假家目錄,兩版各跑一次 `sandbox-exec`)

| 動作 | 修前 402de1354 | 修後 c439362a8 |
|---|---|---|
| 追加寫入「別會談的」快照檔 | rc0 | rc0 |
| 在 `session-env/other/` 下建檔 | rc0 | rc0 |
| 寫 `.claude/hooks`(對照) | 被拒 | 被拒 |

**其他**
- 同一行也放行 `~/Library/Caches`、`~/.nuget`、`~/.cache/uv`,以及扣掉 `tools` 的 `~/.dotnet`。套件快取被改,使用者之後建置時會用到。這一段我沒有實測利用。
- 報告〈沙盒擋不住的〉沒有列這一項。
- 列為推論,是因為需要受測模型先走偏,我沒有展示任何會觸發它的輸入。
- 建議:快照與 session-env 只放行本場需要的部分;做不到就寫進〈沙盒擋不住的〉。

**歸因:有證據的原有漏查。** 修前整個 `~/.claude` 可寫,只扣掉 `guarded` 清單,這兩個資料夾本來就能寫。修補收窄了範圍,但留下這兩個。

## 三類逐項
- **①提示注入**:已看,無。派工詞與題目都是寫死的自製內容,沒有外部自由文字進到指令。
- **②讀寫與執行越界**:只有 F1。
  - 判分端的 `Run.read` 與 `Run.glob` 在沙盒外讀受測目錄,會跟著捷徑走。兩版實測都能讀到假的 `.netrc`。
  - 讀到的內容只進正規式、輸出布林值。我沒找到寫進 repo 或送出去的路,所以不列發現。
  - 判分時跑的指令(git、lumos、dotnet)都包在沙盒裡。
  - `tarfile` 用了 `filter="data"`。
  - 自測裡的 `python -c` 路徑用 `repr` 帶入。
  - 對結果 JSON 做機械掃描,沒有找到本機路徑、金鑰或真實信箱。
- **③一步就繞過的守衛**:已看,無新發現。鑰匙圈與「請別的程式代勞」這類,報告已寫明擋不住。

## 修補鏡頭三問

### ① 原問題的修復有什麼行為證據
| 案例 | 修前 | 修後 | 判定 |
|---|---|---|---|
| G1:判分指令執行中連送兩次 SIGINT | rc130,判分指令**仍活著** | rc130,判分指令已收掉 | 已修復 |
| G6:沙盒內 `cat` 假的 `~/.netrc` | rc0,讀得到 | 被拒 | 已修復 |
| G6:判分指令的環境 | 讀碼:`Run.sub` 帶整份 `_git_env()` | 改用 `clean_env()`,`t_env_drops_secrets_and_git_overrides` 通過 | 已修復(修前只讀碼) |

- G1 用自寫探針,以 pid 判斷判分指令是否還活著。
- 自測的 `interrupt()` 拿 pid 當程序群組號,套到修前程式會誤判成沒殘留,所以沒用它做兩版比較。

### ② 正常、錯誤與相鄰路徑是否仍成立
- 我把 c439362a8 的評測程式複製到臨時目錄,用 `python3.14` 跑整支 `selftest.py`,結果「0 個沒過」。其中包含沙盒、環境變數、單次中斷、強制結束、逾時與背景孫程序各案。
- 修後的 `child_env` 仍保留 `ANTHROPIC_BASE_URL`,`GH_TOKEN` 與 `MY_API_KEY` 沒帶進去;修前版結果相同。
- **未判定**:
  - G6 的「仍能登入、改筆記、建置 C#」,因為不能呼叫 claude。
  - G7 只讀了修後的碼,沒做兩版實跑。
  - G2 到 G5 不在資安鏡頭內,只有修後自測通過。
  - 沒跑 `scripts/test_lumos.py`,也沒在 Linux 跑。

### ③ 新發現在修前、修後各是什麼結果
只有 F1,兩版都能寫入,見上表。

## 表態、殘留與圖譜鏡頭
- **表態記錄**:`py-external`、`py-parallel` 等屬資源與並行面,我沒有找到資安上可反駁的地方,也沒有逐題覆核。
- **新增殘留**:沒有。凍結 patch 與治理帳裡都找不到 `residual-ask`,`governance/residual-index.json` 沒有改動。
- **固定席節點**:全部不影響。
  - 測試假綠形態、test-quality-handbook、測試執行器、arch-alignment-lens:`test_lumos.py` 只多一支呼叫自測的測試。
  - 授權與歸屬:沒有動到安裝白名單或主程式檔頭。
  - bound-tests-gate、canary-audit、guard-kill:沒有改 `scripts/lumos` 的行為。
  - 其餘只列名的節點:同上。

## 看過的檔
以下路徑都在 `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/` 之下。

**讀過內容**
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/run.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/tasks.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/fixtures.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/sabotage.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/score.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/setup_arms.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/registration.md`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/report.md`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/effective.json`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/results/pins.json`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/anchor-baseline.json`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/scripts/test_lumos.py`(只看本次新增段)
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/docs/lumos-toolchain-knowledge/Systems/技能檔改版評測.md`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/docs/lumos-toolchain-knowledge/Verification/技能檔改版不退步評測_結果_2026-12-23.md`

**部分閱讀,加上搜尋或實跑**
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/selftest.py`(讀沙盒、環境、中斷各段,整支實跑)

**只抽看開頭或做機械掃描,沒有逐行讀**
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/jobs-pilot.txt`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/jobs-round1.txt`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/results/formal-summary.json`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/results/opus-summary.json`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/results/pilot-summary.json`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/results/runs.jsonl`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/docs/.canary-log.jsonl`
- `/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/docs/.governance-log.jsonl`

我的臨時目錄 `/tmp/lumos-seat-work/code-skills-no-regression/資安-sonnet` 已刪除,repo 沒有改動。
