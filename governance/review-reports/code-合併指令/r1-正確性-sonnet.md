severity: major

# 正確性席報告(code-合併指令 r1)

整份凍結材料已讀完。實驗都在席位臨時目錄裡做,用的是複本、假的 gh 和小型 git repo;做完已照指定指令刪掉,沒有留下程序。沒跑 `test_lumos.py`,沒對真的合併請求跑過。

有兩個 major:合併成功後可能回報「沒有合」;某種環境下會刪掉使用者的本機 main。另有兩個 minor。

### C1 合併送出後輸出管道斷掉,已經合進去卻回報「判不出,沒有合」
severity: major
blocking: 是
引句:「_say(f"合進去了:{done}\n接下來等主線的檢查:\n    python3.14 scripts/lumos ci-wait --sha {done}")」
file: `scripts/merge_pr.py:551`
依據: repro: `python3.14 e1.py`(假 gh;合併呼叫回來後,把標準輸出換成讀端已關的管道)
```
只斷標準輸出 rc= 120 merged= True
stderr: 判不出,沒有合:工具出錯 BrokenPipeError: [Errno 32] Broken pipe
Exception ignored while flushing sys.stdout:
BrokenPipeError: [Errno 32] Broken pipe

兩個都斷 rc= 120 merged= True
stderr:
```
敘述:
- **輸入**:`merge_pr.py 7 | head -3` 這類會提早關掉讀端的接法。終端機被關掉也屬同一類(SIGHUP 在這段被忽略,之後寫輸出會失敗),這一種我沒有實測。
- **走到哪**:`do_merge` 裡 `gh pr merge` 成功之後,這句 `_say` 在任何 `try` 之外,丟出 `BrokenPipeError`。
- **壞在哪**:`main` 的 `except Exception` 把它講成「判不出,沒有合」,但合併其實已經完成。離開碼是 120,不在文件列的 0 到 3 裡。
- **違反**:計劃的「送出之後,只有 GitHub 明講拒絕才說『沒有合』」。核對兩個母與檔案樹那段也整段沒跑。
- **測試**:S4 與 S5 沒有「送出後寫輸出失敗」這一種。

### C2 環境帶著 `GIT_DIR` 時,暫存用的 git 指令打到使用者的 repo:本機 main 被刪、連結工作區被弄壞(`--check` 也一樣)
severity: major
blocking: 是
引句:「git(room.tree, "branch", "-q", "-D", mainline, ok=(0, 1))    # 線上取出合併請求時沒有本機主線,流程檔自己會補」
file: `scripts/merge_pr.py:379`
依據: repro: `python3.14 e2.py`(在連結工作區裡用 git alias `!python3.14 …/merge_pr.py 7 --check` 叫指令)
```
alias 環境: GIT_DIR=…/work/.git/worktrees/lt
==== ('--check',) rc= 1 merged= False
擋下,沒有合:現在合進去,主線會紅在「跟上主線」。(說明段是空的)
-- 之前
refs/heads/feat d143838
refs/heads/main b267681      ← 本機 main,帶一個沒推的提交
refs/heads/wip 461d2c4
refs/heads/wt 461d2c4
-- 之後
refs/heads/feat d143838
refs/heads/wip 461d2c4
refs/heads/wt 461d2c4
refs/pr/head d143838         ← 多出來的參照
-- 連結工作區之前
## wt
-- 之後
## HEAD (no branch)
 D app.py
```
敘述:
- **輸入**:`GIT_DIR` 已經在環境裡。在連結工作區用 `!` 開頭的 git alias 叫指令時,git 自己就會帶(上面第一行實測);從 git 掛鉤裡叫也會帶。
- **走到哪**:`cloud_run.git` 沿用整份 `os.environ`,而 `git -C <暫存>` 蓋不過 `GIT_DIR`。所以 `judge` 的 `fetch --force +refs/heads/*`、`checkout` 的 `symbolic-ref`/`checkout -f`、`simulate` 的 `branch -D main` 全打在使用者的 repo 上。
- **壞在哪**:本機 `main` 連同沒推的提交被刪(只能靠提交編號救),工作區變成游離 HEAD、檔案顯示被刪。結論還是假的「主線會紅」。
- **違反**:「不動使用者的工作區與參照」。
- **測試**:`_MprWorld.env()` 把 `GIT_*` 全濾掉,所以 S7 抓不到。
- **限定**:直接照文件敲 `python3.14 scripts/merge_pr.py` 不會觸發。

### C3 步驟用到這裡沒提供的 GitHub 變數時,判成「主線會紅」而不是「判不出」
severity: minor
blocking: 否
引句:「"CI": "true", "GITHUB_ACTIONS": "true", "GITHUB_OUTPUT": str(out)」
file: `scripts/merge_pr.py:308`
依據: repro: `bash -ec 'unset GITHUB_STEP_SUMMARY; echo x >> "$GITHUB_STEP_SUMMARY"'`
```
bash: line 1: : No such file or directory
rc=1
```
敘述:
- 流程檔的 `gates` 步驟若寫 `>> "$GITHUB_STEP_SUMMARY"` 或 `>> "$GITHUB_ENV"`,線上是綠的。
- 這裡那兩個變數是空的,步驟回 1,被當成檢查紅了:離開碼 1,訊息叫人照那道檢查的說明補。
- 讀流程檔時不會先認出來。現在的 `ci.yml` 沒用到,結果是誤擋,不是誤合。

### C4 `- run: |` 開頭的步驟,後面同一步的其他鍵被當成區塊內容,註解沒拿掉
severity: minor
blocking: 否
引句:「if re.search(r":\s+\|$", bare):」
file: `scripts/merge_pr.py:92`
依據: repro: `python3.14 e3.py`(同一份 `env`,分別放在 `- run: |` 之後與之前)
```
{'A': 'x   # 註解'}
{'A': 'x'}
```
敘述:
- 區塊的基準縮排取的是 `-` 那一欄,不是 `run` 鍵那一欄,所以後面的 `env:`、`if:`、`name:` 都被原樣收進來。
- 行尾註解因此留在 `env` 的值裡,安靜地帶進步驟。
- 同一塊裡若 `env` 後面接一個空行,會變成「認不得的寫法」而判不出。
- 現在的 `ci.yml` 步驟都以 `- name:` 或 `- uses:` 開頭,沒踩到。

## pitfalls 與證據包
- 誤報: E2731d5a88ad1 理由:`with` 開檔會關;多執行緒各自以附加模式開檔、一次寫一行。
- 誤報: E359a4dfc557b 理由:只是判斷是否在主執行緒,沒有共享狀態。
- 誤報: Ea79c33f8e3c9, Ec0304f39a6e8 理由:兩處都用 `with` 開檔。
- Efd5da2dd1c6e(事件迴圈):不適用,沒有 async。
- Ec13ee3166176(並行):重放腳本用有上限的執行緒池,`Room` 各自獨立。`_no_stop` 在非主執行緒直接放過,沒問題。
- E876b46d7022a(外呼):gh 與 git 呼叫都有逾時,合併不重試。表態寫 satisfied 就外呼本身成立,但它引的測試沒涵蓋 C1。
- Eec3e726527a6(記憶體):步驟輸出只讀尾端 64 KiB,成立。
- Ef346573f6e5f(熱路徑):不適用。

## 固定席筆記
- **bound-tests-gate**:不影響。推送前掛鉤只多印一行;試算沿用流程檔裡的 `LUMOS_SKIP_BOUND_TESTS`,指令本身沒有另設跳過。
- **測試假綠形態**:S4 的字串替換有前置斷言。C2 屬於「測試環境把現場濾掉了」。
- **授權與歸屬**:不影響。兩支新檔有 SPDX 標頭,沒有改自裝檔白名單。
- **anchor-integrity**:改到掛鉤與新測試檔,現況見下面的附記。
- **code-loop 守衛 main-direct 盲區**:不影響,掛鉤的判斷邏輯沒改。
- **測試執行器、arch-alignment-lens、test-quality-handbook 與只列名的各篇**:這份 diff 沒改它們描述的行為。

## 角色鏡頭
- **be-api-compat**:沒有對外 API 變更。合併提交的記號是新增格式,沒記號的舊提交在指令上線前不列。
- **be-authz**:沒有新端點。外來倉庫的分支在執行前就擋下,合併權限由 GitHub 判。

## 附記(不是發現,給編排者)
在 `d79a1f4a` 的複本跑 `lumos anchor verify` 是紅的:`scripts/hooks/pre-push` 指紋不符,`scripts/lumos_tests/test_merge_pr.py` 沒簽過。推送前要核可簽章,這需要使用者同意。
