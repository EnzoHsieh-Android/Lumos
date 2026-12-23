severity: major

這次修補有一條重大回歸。靠 `GIT_DIR`、`GIT_WORK_TREE` 兩個絕對路徑指到儲存庫的專案,在 git 掛鉤裡少了分段時,修前會擋下,修後安靜放行。原因是 git 進掛鉤前會把 `GIT_WORK_TREE` 改寫成 `.`,而修補把相對路徑一律當成掛鉤帶來的。上一輪的三條本身修好了。

### F1 掛鉤裡 `GIT_WORK_TREE` 變成相對路徑,專案自己指定的儲存庫被清掉,少分段放行
severity: major
blocking: 是
引句:「if tree and os.path.isabs(tree) and os.environ.get("GIT_DIR") and not os.path.lexists(Path(root) / ".git") and os.path.realpath(tree) == os.path.realpath(root):」
依據: repro: bash exp.sh before;bash exp.sh after(腳本要點與輸出如下)

```
# 在臨時目錄;L = 該版的 scripts/lumos
git -c init.defaultBranch=main init -q --separate-git-dir="$T/store" "$T/wt"; rm -f "$T/wt/.git"
export GIT_DIR="$T/store" GIT_WORK_TREE="$T/wt"        # 兩個都是絕對路徑
# 建 docs/kg-knowledge、舊審查帳 → ledger enable → 提交一個 canary 分段 → 刪掉磁碟上那個分段
python3.14 $L ledger cat canary --repo "$T/wt"         # shell 直接跑
# pre-commit 掛鉤內容:印出兩個變數,再跑同一行;然後 git commit -qm x -- f

== before 8d856d1e7
shell:  擋下:帳讀不到:git 裡有、磁碟上沒有 1 個分段 …  rc=2
hook env: GIT_DIR=…/p-before/store GIT_WORK_TREE=.
        擋下:帳讀不到:git 裡有、磁碟上沒有 1 個分段 …  rc=2
== after 92939a288
shell:  擋下 …  rc=2
hook env: GIT_DIR=…/p-after/store GIT_WORK_TREE=.
        {"ts":"2026-01-01T00:00:00","tag":"old"}
        rc=0
```

- **輸入**:使用者給的是兩個絕對路徑,git(本機實跑)在掛鉤裡交給子程序的是 `GIT_WORK_TREE=.`。從根目錄提交、從子資料夾提交、帶路徑提交三種都一樣。
- **走到哪**:`scripts/lumos` 的 `_ledger_inherited` 因 `isabs(".")` 為假,走到全部清掉那條。根目錄沒有 `.git`,`_ledger_index` 回 `nogit`,少了的分段沒人講,帳只讀到舊檔。
- **後果**:掛鉤正是各道閘跑的地方。少讀紀錄而放行,是派工詞列的最該防的事。
- **不屬於已接受的限制**:筆記接受的是「只設 `GIT_DIR` 或給相對路徑」。這個使用者給的是絕對路徑,筆記〈分段帳〉的「不適用」那句在掛鉤裡不成立。派工詞「要維持」第三項因此沒守住。
- **測試為何沒抓到**:S20 最後一條是從 shell 直接帶絕對路徑跑,沒經過真的掛鉤。
- **實跑範圍**:只驗了 pre-commit。pre-push 因審查席的指令限制沒有跑。
- **修法方向**:相對的 `GIT_WORK_TREE` 改成照目前資料夾解開再跟 root 比(`os.path.realpath(tree) == os.path.realpath(root)`)。git 寫 `.` 時目前資料夾就是工作樹頂端;別的 repo 掛鉤帶 `--repo` 指到別處時兩者不相等。新增的「工作樹是相對路徑」那條測試是 cwd 等於 root,要跟著調整。最好再加一條真的經過掛鉤的案例。
- 歸因:有證據的修復回歸(修前 rc=2,修後 rc=0)。

### F2 掃描守衛只認三個函式名,換一種寫法漏帶清除照樣綠
severity: minor
blocking: 否
引句:「calls = [x.strip() for x in zone.splitlines() if re.search(r"_(lens_git(_dl)?|gov_ledger_ignored)\(", x)]」
依據: repro: 在 `_ledger_enable_blocked` 插入 `subprocess.run(["git","-C",str(root),"rev-parse","--show-toplevel"])` 與 `_lens_full_sha(root,"HEAD")`,再跑 `python3.14 scripts/test_lumos.py -k t_lsplit_foreign_git_env`

```
✓ 帳本區每個問 git 的地方都帶清除(少一處就是上面某一條的翻版)
14 passed, 0 failed
```

- 帳本區現有的 `_range_start_sha`、`_lens_full_sha`、`_nodehome_cat_blobs` 呼叫也沒帶清除、也沒被掃到。其中比對兩個提交那幾支不自己清,筆記有寫,指令入口會清。所以測試說的「每個問 git 的地方」比實際掃的範圍大。
- 判 minor:現有要清的幾處各有行為測試,缺口只在以後新增的呼叫。
- 歸因:未判定(這條守衛是本次修補新增的,修前沒有)。

### 修補的其他部分
- **上一輪三條**:把新測試搭修前的 `scripts/lumos` 跑,結果 4 紅 10 綠,紅的包含相對路徑、子資料夾 `init` 與掃描守衛;修後 14 綠。
- **正常環境**:在全新 git repo 跑 `init --no-hooks`,分段帳照樣啟用。`ledger enable` 由測試的 S12 覆蓋。
- **筆記改動**:`FORMAT` 與 `.gitattributes` 實際是 2 與 8 位元組,符合。`_codeloop_dispositions_gov_log` 經 `_codeloop_gov_append` 有帳尾檢查與編碼例外,符合。〈分段帳〉那句不成立,見 F1。

### 證據包逐筆
- 誤報: E01a430066818, E059cf8d90305 理由:位置是 docstring 與 `def open` 定義行,不是開檔。
- 誤報: E72570d85322f, E74aadb0e0ff9, Ed82b1141d8bb, E1ebcbf6a28aa, E043be73f14c5 理由:分別是開完立刻 `os.close`,或用 `with` 包住。
- 誤報: Ec8307d13b810 理由:檔案把手交回呼叫端持有,且分段先讀完才開舊帳。
- 誤報: Eee6becb175fb 理由:斷管時把標準輸出改指空裝置,本來就要留到程序結束。
- Efd5da2dd1c6e(事件迴圈):這次修補沒有 async 程式,不適用。
- E876b46d7022a(對外呼叫):修補只改 git 子程序的環境,`_lens_git` 仍有逾時,沒有對外寫入或重試。

### 角色鏡頭
- be-api-compat:沒有欄位、指令參數或帳格式改動。唯一的行為改變是 F1。
- be-authz:沒有端點,不適用。

### 圖譜固定席
以下是依修補差異的範圍判的,只動帳本區的環境清除與啟用時兩個 git 呼叫;我沒有逐篇打開筆記全文。

- **受 F1 影響**(分段帳專案靠環境變數指到儲存庫、又在掛鉤裡讀帳時,可能少讀):
  - bound-tests-gate、guard-kill、pitfalls-code-loop、reversibility-governance-ledger。
  - loop-convergence-recording、canary-audit、design-loop、judge-severity-gate、cross-family-audit。
  - `Issues/code-loop守衛main-direct盲區`,以及逃逸自動記、推送前一次列出全部擋下原因、雙向門放行、末輪修補複看這幾份計劃。
  - 一般有 `.git` 的專案(含本 repo)走不到 F1。
- **不受影響:讀指令與生命週期類**。lumos-cli-read、lumos-cli-lifecycle、lumos-deinit、slim 三篇、授權與歸屬:修補沒動安裝、移除、授權,讀指令只有 F1 那個情境有差。
- **不受影響:測試類**。測試假綠形態、測試執行器、test-quality-handbook、arch-alignment-lens:只加了測試案例,守衛範圍問題見 F2。
- **不受影響:其餘守衛與統計**。autonomous-iteration-loop、審查帳離線統計、risk-tiered-review、anchor-integrity、lumos-refcheck、cochange-guard、check-r-guard、check-t-sentinel、節點範圍與索引守衛、doctor-irreversible-hint、core-invariant-baseline:修補沒碰它們的判定碼。
- **不受影響:其餘固定席計劃**。回頭重讀指紋、派工鏡頭指定 repo、規格閘不算不做節、審查收斂規則、前端知識與風險詞、規格落成驗收條件、撤掉不做清單、推播附重點、引用座標換行、異常派工單:各自的行為不在這次修補的差異裡。

### 三問
1. **原問題修好的行為證據**:新測試在修前紅 4 條、修後全綠。
2. **正常、錯誤、相鄰路徑**:一般環境的啟用、不在 git 根時拒絕啟用、指到別人 repo 的掛鉤環境都成立。「專案自己指定儲存庫」這條在 shell 裡成立,在掛鉤裡不成立(F1)。
3. **新發現在兩版的結果**:F1 修前 rc=2、修後 rc=0。F2 的守衛是修後才有的。

### 審查過程中要讓編排者知道的事
- **我的一次失誤**:第一次建臨時目錄的指令整段被守衛擋下,下一段 `cd` 失敗後仍在本工作樹根目錄執行,建出了 `store2/` 與 `wt2/`。它們是獨立的臨時 git 儲存庫,提交都寫在 `store2` 裡。我確認後已用字面絕對路徑刪除。
- **主 checkout 的設定異常**:`/Users/enzo/harness/lumos-toolchain/.git/config` 目前是 `core.bare=true`。檔案修改時間是 12-24 01:37,早於我的實驗,我沒有改它。這通常會讓主目錄的 `git status` 失敗,建議查一下是誰寫的。
- **審查中途出現的改動**:本工作樹多了兩篇 Systems 筆記的修改與 `governance/reread-verdicts/` 三支檔。我的實驗都在臨時目錄,這些不是我造成的,我沒有動。
- **清理**:我自己的臨時目錄與那次紅測試留下的 `gctl-run-lkhkrvb_` 都已刪除。

模型 ID:claude-sonnet-5-6
