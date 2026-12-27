severity: major

# 整合席審查報告(合併指令 r1)

整份 diff 讀完了。重放數字我用結果檔重算過:38 次、紅 2 次(第 438、417 號)、落後 11 次、檔案樹全部相同、各組耗時,都跟驗證筆記一致。我另外用秘密掃描分支的流程檔試讀,讀得懂。

沒有跑 `test_lumos.py`,也沒有對真的合併請求跑指令。臨時目錄已刪。

### 整合1 流程檔將來用到 GitHub 內建環境變數時,試算會誤擋或安靜放行
severity: major
blocking: 是
引句:「env = {"PATH": f"{self.bin}:/usr/bin:/bin", "HOME": str(self.dir / "home"), "TMPDIR": str(self.dir / "tmp"), "LANG": "en_US.UTF-8",」
file: `scripts/merge_pr.py:307`
依據: repro: 見下(用 `Room.run` 跑一步)
```
python3.14 -B -c '(sys.path 指到 repo 的 scripts)
w=tempfile.mkdtemp(); room=merge_pr.Room(Path(w), repo根); room.tree.mkdir()
room.run({"name":"新的一步","env":{},"run":s},{"github.ref":"refs/heads/main","github.sha":"x"})'

'echo ok >> "$GITHUB_STEP_SUMMARY"' (1, 'bash: : No such file or directory\n')
'[ "$GITHUB_EVENT_NAME" != "" ] || echo EVENT_NAME 是空的' (0, 'EVENT_NAME 是空的\n')
```
另外用完整的 `simulate` 在小 repo 上跑過:
- 寫 `$GITHUB_STEP_SUMMARY` 的步驟、`mkdir "$RUNNER_TEMP/x"` 的步驟,都回紅。
- `if [ "$GITHUB_EVENT_NAME" = push ]; then exit 1; fi` 回 `None`(放行),但線上推主線那趟會紅。

敘述:
- **給了什麼:** 步驟環境只給 `CI`、`GITHUB_ACTIONS`、`GITHUB_OUTPUT`、`GITHUB_REF`、`GITHUB_SHA`。
- **缺了什麼:** `GITHUB_EVENT_NAME`、`GITHUB_BASE_REF`、`GITHUB_STEP_SUMMARY`、`GITHUB_ENV`、`RUNNER_TEMP` 等都沒給。
- **為什麼擋不住:** 讀流程檔只查鍵名與 `${{ }}`,不看步驟本文。所以這支不會說「判不出」,`t_merge_pr_reads_real_workflow` 也照綠。
- **誤擋時解不開:** 線上是綠的,本機卻說「現在合進去,主線會紅」。訊息建議「看起來跟這次改動無關(機器太忙、工具沒裝好)就再敲一次」,重敲永遠一樣。引進這一步的那個合併請求,自己就合不進去。
- **放行時:** 依變數走分支的檢查會靜靜走另一條路,違反「判不出一律不合」。
- **目前狀態:** 現在的 `ci.yml` 沒用到這些變數,所以是下一次改流程檔才會發生。

### 整合2 說明叫人「照秘密掃描那樣」做,但這棵樹上沒有那個例子
severity: minor
blocking: 否
引句:「要用新的外部工具,照秘密掃描那樣用裝工具的共用動作」
file: `docs/lumos-toolchain-knowledge/Systems/合併指令.md:48`
依據: file: `.github/actions/test-tools/action.yml:1`
敘述:
- **例子不存在:** 目前的 `action.yml` 沒有 `inputs.only`,`gates` 也沒有秘密掃描步驟。這兩樣只在未合進來的分支 `EnzoHsieh-Android/self-secret-scan`(提交 e15b13fb5)上。
- **照做會怎樣:** 接手的人只寫 `with: only: X`,線上會照舊裝原本那五支,新工具沒裝到。
- **說明沒講的兩件事:** 要在 `action.yml` 加 `inputs.only` 與各步的 `if:`;版本要寫成 `X_VERSION:`,`tool()` 才查得到。
- **版本比對只合部分工具:** `tool()` 固定跑 `<工具> version`。不認這個子命令的工具,只會得到「不明版本」的提醒。

### 整合3 這個提交沒有重簽驗證器,錨定檢查現在是紅的
severity: minor
blocking: 否
引句:「由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。改完要跑 lumos anchor approve」
file: `scripts/lumos_tests/test_merge_pr.py:3`
依據: repro: `python3.14 scripts/lumos anchor verify`(在 d79a1f4a 的複本上)
```
✗ anchor verify 失敗——驗證器(測試/檢查腳本)跟核可過的簽章對不上:
  scripts/hooks/pre-push(期望 ea0de0c4d7cda1af… 實際 61bee5fd2a978669…)
  沒簽過的檔:scripts/lumos_tests/test_merge_pr.py
```
敘述:差異裡沒有 `governance/anchor-baseline.json`。照現在這樣推,推送前檢查與線上的 Anchor verify 都會擋;這支指令試算自己的合併請求時也會紅在同一步。閘本身抓得到,只是推送前要向使用者要簽章。

### 整合4 驗證筆記說「修正後另外重跑過」,結果檔沒有那幾筆
severity: minor
blocking: 否
引句:「會紅的兩次與落後 6 個提交的那次,修正後另外重跑過」
file: `docs/lumos-toolchain-knowledge/Verification/合併指令重放_2026-12-27.md:32`
依據: file: `governance/eval/pr-gate-replay/replay-merge-pr-2026-12-27.jsonl:2`
敘述:第 438、417、422 號(5574b7ebe、f6154fc92、2cf6d02d3)在結果檔裡各只有一筆,標的是「審查前的版本」。接手的人查不到「修正後仍然紅」的紀錄。

## pitfalls 與證據包逐筆
誤報: E2731d5a88ad1 理由:用 `with` 開檔,每筆一次寫入,不會漏關。
誤報: E359a4dfc557b 理由:併發類,依背景屬範圍外。
誤報: Ea79c33f8e3c9, Ec0304f39a6e8 理由:兩處開檔都在 `with` 裡,讀取只取尾端 64 KiB。
- **Efd5da2dd1c6e(事件迴圈):** 不適用,整支是同步命令列程式。
- **E876b46d7022a(外呼逾時):** 成立。`gh`、`git`、工具版本查詢都有逾時,合併沒有盲目重送。
- **Ef346573f6e5f(熱路徑):** 不適用。
- **Eec3e726527a6(記憶體):** 成立,步驟輸出落檔後只讀尾端。
- **Ec13ee3166176(並行):** 執行緒池有上限。表態記的「tension」合理。

## 固定席節點
- **bound-tests-gate(合約):** 不影響。`code-loop check` 沒改,`pre-push` 只多印一行提示。
- **測試假綠形態(合約):** 不影響。新測試改寫流程檔字串前有「★前置★ 有換到」的斷言。
- **授權與歸屬(合約):** 不影響。兩支新檔都有 SPDX 標頭,沒有加進 `_VENDORED_TOOLKIT`。
- **anchor-integrity:** 有牽動,見整合3。
- **code-loop守衛main-direct盲區:** 不影響,判定邏輯沒改。
- **測試執行器、arch-alignment-lens、test-quality-handbook:** 不影響,這些機制沒改。
- **只列名的其餘節點:** 不影響,`scripts/lumos` 沒有改動。

## 文件與接手的其他檢查
- **舊說法:** 我搜到的範圍裡,沒有其他地方還叫人「沒有衝突就不用再接」或直接合。只剩 Issue 裡敘述當時經過的那句。
- **掛鉤改動:** 新增的提示有 `-f scripts/merge_pr.py` 判斷,沒有這支指令的專案看不到。
- **擋下後的步驟:** 落後被擋時印的接主線、重記、提交帳本步驟,是沿用既有訊息,照做接得回來。
