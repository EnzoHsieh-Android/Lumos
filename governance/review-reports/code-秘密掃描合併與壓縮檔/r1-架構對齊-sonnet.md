severity: major

## F1 新寫的 git 路徑取法繞過 `_git_line` 與 `_ss_shallow_file`,既有守衛測試已經紅了

severity: major

blocking: 是

引句:「paths = at.stdout.splitlines() if at is not None and at.returncode == 0 else []」

依據: repro: `/private/tmp/sss-seats/run.sh t_git_toplevel_keeps_dir_name_trailing_newline`
```
✗ scripts/lumos 與 Claude 掛鉤檔每個 git 路徑旗標的輸出都只去一個換行,不用 strip/rstrip/splitlines/split  lumos:73334: at.stdout.splitlines()
11 passed, 1 failed
```

`_SsBox.__init__` 一次問 `--git-path objects --git-path shallow`,用 `splitlines()` 切,再自己 `os.path.abspath(os.path.join(...))`。

專案的既定寫法是:
- git 路徑一律過 `_git_line`(file: `scripts/lumos:44879`),這由上面那支語法樹測試守著。
- 相對路徑接 repo 根走 `_under_root`(file: `scripts/lumos:19984`)。
- 淺層邊界檔這一家已經有 `_ss_shallow_file`(file: `scripts/lumos:72588`),兩條規則都照做了。

實際後果:主倉庫資料夾名帶換行、從連結工作樹跑時,`_SsBox` 丟「git 問不出物件放在哪裡」,整道判沒掃;同一個目錄下 `_ss_shallow_file` 正常回出路徑。這支守衛測試紅著,推送的閘或 CI 也會擋。

## F2 部分複製的判法另寫了一套,沒用 `_git_partial_clone`

severity: major

blocking: 是

引句:「self.partial = os.path.isdir(packs) and any(n.endswith(".promisor") for n in os.listdir(packs))」

依據: repro: 暫存 repo 只設 `remote.origin.url` 與 `remote.origin.partialclonefilter=blob:none`,分別呼叫兩邊
```
B _git_partial_clone: True  _SsBox.partial: False
```

專案既有 `_git_partial_clone`(file: `scripts/lumos:14677`)。它照 git 的三個設定認定,註解寫明只看一種訊號會漏,漂移檢查與規格閘都走它(file: `scripts/lumos:18403`、`scripts/lumos:86272`)。這裡改成看 `objects/pack` 裡有沒有 `*.promisor` 檔,同一個問題在專案裡有了兩個可能不同的答案。

影響範圍:重現只證明兩邊答案不同,沒有證明會漏掃。照讀碼,`partial` 為假時,缺物件仍會在重做失敗後由 `_need_objects` 接住。

## F3 模組把「git 指令失敗」包成 `OSError`

severity: minor

blocking: 否

引句:「raise OSError(f"git fast-import 失敗({rc})")」

依據: file: `scripts/lumos:73360`

同一個模組其他情況都有自己的例外類別(`GitTooOld`、`MissingObjects`、`Unmatched`、`ProbeFailed`),鄰居的 git 失敗一律轉成 `_SsNotScanned("git …")`。這裡借用 `OSError`,兩個呼叫端的結果不一樣:
- `_ss_redo` 只接 `GitTooOld`、`MissingObjects`、`OutOfTime`,所以重做合併時 fast-import 失敗會一路掉到外層,印成「lumos 內部錯誤(OSError)」。
- `_SsSecond.run` 把它講成「寫不進一次性倉庫……看磁碟滿了沒有」。

## 三問結論

**1. 分層與依賴方向:對齊。**
- `leak_scan_guard` 只匯入標準庫(`collections`、`io`、`os`,函式內 `zipfile`、`tarfile`、`zlib`),沒有匯入主程式。
- git 執行器、xz 解壓、`scan`、`found`、`late` 都由主程式傳入,跟 `evidence_sparse` 收 `git` 函式的做法一樣(file: `scripts/lumos:121143` 起的 `_evidence_tree`)。
- 模組照舊走 `_sibling_module` 核對指紋載入(file: `scripts/lumos:121125`)。
- 模組現在自己下 git 子命令字串並寫倉庫檔,檔頭說明已跟著改。

**2. 命名與錯誤處理:大致對齊,一處不一致(F3)。**
- `_Ss*` 類別與 `_ss_*` 函式命名跟鄰居一致。
- 模組的例外在主程式轉成 `_SsNotScanned`,跟原本 `ProbeFailed` 的接法相同(舊 `_ss_skipped`,現 `_SsSecond.run`)。

**3. 第二種做法:不對齊(F1、F2)。** 其餘查過、對齊或有成立的理由:
- **解壓:** xz 沿用 `_evidence_xz_stream` 加參數(file: `scripts/lumos:49428`),沒有另寫。gz、zip、tar 專案原本沒有對應函式。
- **暫存:** 全部放在 `_ss_workdir` 底下(file: `scripts/lumos:72626`)。
- **git 子程序:** `_SsBox.git` 走 `_ss_git_stream` 而不是 `_lens_git`。計劃寫明這些 git 要登記收尾,而且 batch 檔要直接當標準輸入,`_lens_git` 兩樣都做不到。
- **清環境變數:** 不用 `_git_foreign_env` 的理由屬實,它確實保留那兩個帶設定的變數(file: `scripts/lumos:94180`)。計劃文字寫的是拿掉 `--local-env-vars` 列的變數,程式拿掉的是所有 `GIT_` 開頭(除 `GIT_EXEC_PATH`),範圍比文字寬,不另開一條。
- **不沿用 `_nodehome_merge_own_changes`:** 理由成立。它在有自訂合併程式時回 None,靠 `--remerge-diff`,給不出可以掃的提交(file: `scripts/lumos:67535`)。計劃說它「給的是差異文字」不精確,它回的是路徑集合,結論不受影響。
- **雜湊、上限、檔名消毒:** 雜湊照 `_ss_fp` 的 `hashlib` 寫法;上限放在敏感路徑的模組裡,檔頭有說明;訊息裡的外來檔名仍過 `_out_clean`。

**不對齊共 3 條,其中 major 2 條。**

補充:跑那支守衛測試(兩次)因為紅燈留下了暫存現場,派工只准我刪自己那一層,所以沒動,請編排者處理:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-6jr1sqc1`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-3rk1i6sy`

我自己的 `/tmp/lumos-seat-work/code-秘密掃描合併與壓縮檔/架構對齊-sonnet` 已刪。

claude-sonnet-5-6:分層守得住,但新增了兩處繞過既有 git 輔助函式的寫法,其中一處讓既有守衛測試變紅,必須先修。
