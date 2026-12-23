severity: minor

結論:沒有找到可直接利用的洞,5 條都是縱深防禦類,都不擋。都在我的臨時目錄用替身指令實測過,沒有呼叫 claude;臨時目錄已刪。

## F1 沙盒預設全放行,受測者能寫使用者的全域設定
引句:「lines = ["(version 1)", "(allow default)",」
severity: minor
blocking: 否

- **位置**:`/Users/enzo/orca/workspaces/lumos-toolchain/skills-no-regression/governance/eval/skills-no-regression/run.py` 的 `profile()` 與 `launch()`。
- **誰**:受測的 AI 會談,帶 `--dangerously-skip-permissions`,沒人看著。
- **從哪**:它的 Bash 工具。
- **送什麼**:往家目錄寫檔,例如 `git config --global …`,或追加到掛鉤檔。
- **拿到什麼**:改到使用者的全域設定,之後在沙盒外自動執行。
- **重現**:用假的 `HOME` 套同一份 profile,下列都寫得進去:
  - `.zshrc`
  - `.gitconfig`
  - `.claude/hooks/prepush-lint.py`
  - `.claude/settings.local.json`
  - 家目錄下的其他 repo
- **擋得住的**:只有 `.claude/settings.json` 和清單上那幾個目錄。
- **另外**:環境變數只濾掉 `CLAUDE`、`ORCA`、`LUMOS` 開頭的,`GH_TOKEN` 這類會原樣帶進去;網路沒擋。
- **限度**:這批題目全是自製的,沒有外來文字會叫它這樣做,所以實際會不會發生屬推論。
- **建議**:寫入改成預設拒絕,只放行這一場的目錄和必要的暫存位置。

## F2 判分在沙盒外跑受測者可改的目錄,能逃出沙盒
引句:「return subprocess.run(["git", "-c", "core.quotePath=false", *a], cwd=self.d, text=True, capture_output=True, timeout=60).stdout」
severity: minor
blocking: 否

- **位置**:`tasks.py` 的 `Run.git`、`Run.tool`,以及 `cs_gate` 裡的 `dotnet msbuild`。
- **誰**:受測會談,或能控制受測手冊內容的人。
- **從哪**:它自己那一場的目錄。
- **送什麼**:在 `.git/config` 設 `core.fsmonitor` 指向一支腳本。
- **拿到什麼**:判分時 `git status` 在沙盒外執行那支腳本,讀寫得到原本擋掉的主工作區和家目錄技能。`--regrade` 會再跑一次。
- **重現**:臨時 repo 設好後呼叫 `tasks.Run(d, …).git('status','--porcelain')`,腳本寫出了標記檔。
- **同類,只讀程式推論、沒實測**:`cs_gate` 對受測者改過的專案跑 `dotnet msbuild`,目錄裡的 `Directory.Build.rsp` 可能讓它執行目標。CS4 不在正式場,但 `--jobs` 仍叫得到。
- **定級理由**:要受測者刻意布置,屬範圍外的刻意多步。若要補,讓判分用的 git 帶 `-c core.fsmonitor=false`,或判分也進沙盒。

## F3 關掉終端機後,受測會談留著繼續跑
引句:「p = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, start_new_session=True, **kw)」
severity: minor
blocking: 否

- **位置**:`run.py` 的 `run_group()`。
- **誰**:使用者本人。
- **從哪**:跑到一半關掉終端機(SIGHUP),或 `kill` 執行器(SIGTERM)。
- **送什麼**:那個訊號。
- **拿到什麼**:逾時和整組收掉兩道守衛都沒跑到。`claude` 在獨立程序群組裡帶著跳過權限繼續跑,只剩 `--max-turns` 限制。
- **重現**:用 `sleep` 代替 `claude`,SIGTERM 和 SIGHUP 之後兩個子程序都還活著。
- **Ctrl-C 的情況**:沒有留下孤兒,但執行器會等正在跑的場次跑完才退出,真實場次最長 25 分鐘。使用者這時容易直接關視窗,就落到上面的情況。
- **建議**:接住 SIGINT、SIGTERM、SIGHUP,對記下的子程序群組送 kill。

## F4 `--work` 給 `/tmp/…` 時,場次之間的讀寫隔離悄悄失效
引句:「ap.add_argument("--work", type=Path, required=True)」
severity: minor
blocking: 否

- **位置**:`run.py` 的 `main()` 與 `profile()`。
- **誰**:使用者本人,或照常操作的 AI。
- **從哪**:`run.py --work` 這個參數。
- **送什麼**:經捷徑的路徑。macOS 的 `/tmp` 指向 `/private/tmp`。
- **拿到什麼**:沙盒規則比對的是真實路徑,擋 `work` 那條不生效,也不報錯。受測者讀得到另一版手冊和別場資料,也能改結果檔和指紋檔。
- **重現**:同一份 profile,用 `/private/tmp` 時讀別場檔案被拒,改用 `/tmp` 時讀到內容。
- **現況**:`setup_arms.py` 印的是 `/private/tmp`,照它填不會中。
- **建議**:`--work` 和 `--tool` 進來先做 `.resolve()`。

## F5 shell 殘留 `GIT_DIR` 時,佈置題目會提交到別的 repo
引句:「r = subprocess.run(args, cwd=d, env={**os.environ, **ENV}, input=inp, text=True, capture_output=True, timeout=120)」
severity: minor
blocking: 否

- **位置**:`fixtures.py` 的 `sh()`。
- **誰**:使用者本人,或照常操作的 AI。
- **從哪**:帶著 `GIT_DIR` 的環境,例如從 git 掛鉤裡啟動。
- **送什麼**:那個環境變數。
- **拿到什麼**:題目的 `git add -A` 和 `git commit` 打到那個 repo。
- **重現**:設 `GIT_DIR` 指向臨時的受害 repo 再呼叫 `fixtures.commit`,它多出一筆提交,原有檔案記為刪除。
- **限度**:這支工具是手動跑的,平常的 shell 不太會帶這個變數,觸發情境屬推論。
- **建議**:佈置和判分的環境把 `GIT_*` 濾掉,再補上作者那四個。

## 三類其餘項目
- **提示注入**:已看,無。派給受測者的題目和附帶的報告文字全是寫死的自製內容。
- **匯出與解包**:已看,無。`git archive` 解包用了 `filter="data"`,暫存目錄用 `mkdtemp` 建。
- **密鑰與信箱**:已看,無。patch 裡只有 `dev@example.invalid`,結果 JSON 和筆記沒掃到密鑰或本機路徑。
- **掛鉤、CI、下載來源**:已看,無,這批沒動到。
- **表態記錄**:跟資安面無關,沒有要反駁的。

repo 裡我沒有改任何檔案。`git status` 顯示的兩項和開工時的快照相同。
