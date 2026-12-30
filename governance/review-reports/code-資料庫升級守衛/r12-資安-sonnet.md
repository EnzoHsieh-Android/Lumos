severity: minor

沒有可利用的洞,也沒有 blocker 或 major。下面三條是縱深或正確性層級的 minor。

### S1 隔離工作樹改給解開後的路徑,整專案告警的訊息剝路徑漏了同一種寫法
severity: minor
blocking: 否
引句:「隔離工作樹給的是解開後的路徑,工具可能印沒解開的」
file: `scripts/lumos:61182`
依據: repro: 用 `SourceFileLoader` 載入 `scripts/lumos`(不寫 bytecode),分別拿改版前的字面根(`/var/…`)與改版後的解開根呼叫 `_lint_sarif_text`

```
before-root(/var) ('/private/var/folders/…/T', '/var/folders/…/T') -> CS0103 at A.cs not found
after-root(realpath) ('/private/var/folders/…/T',) -> CS0103 at /var/folders/…/T/A.cs not found
```

1. `_isolated_worktree_dir` 現在回傳解開後的路徑。這是分岔點之後本分支 4b30f760 引入的,分岔點還是字面路徑。
2. `_lint_tree_prefixes(root)` 只收 `root` 與 `realpath(root)`。兩者現在相同,所以 `/var/…` 這種寫法剝不掉。
3. 整專案命令的 base 與現在兩邊各用不同的暫存樹。工具若在訊息裡印 `/var/…`,同一條錯誤兩邊訊息不同,會被當成新增。
4. 同一支程式裡 `_lint_slashless_forms` 與 `_xcb_prefixes` 都有補「拿掉 `/private`」,只有訊息剝路徑這條沒有。
5. 哪個實際工具會印 `/var` 寫法,我沒有實跑。上面只證明函式層的行為。

- **攻擊路徑:** 推論,沒有攻擊者。後果是誤報新增告警,暫存路徑也留在訊息裡,屬於擋錯,不是放行。
- **歸因:** 有證據的修復回歸(相對分岔點)。`dfca4493..d72a46f0` 沒有改這個函式,本次只修了 `_kill_mask_paths` 這一處。
- **其他比對點:** 覆蓋分析(`_choice_*`)與 `_kill_run_dir` 兩邊都做 `realpath`,成立。

### S2 三支測試檔在簽章之後又改過,簽章對不上
severity: minor
blocking: 否
引句:「14 支考題檔跟著新清單、七份放行分類、使用者 git 環境與遮簽章改。AI 代簽」
file: `governance/anchors/scripts/lumos_tests/test_ef_guard.py.json:3`
依據: repro: 對 `governance/anchors` 每一筆,比 `sha256(git show d72a46f0:<file>)`

```
MISMATCH governance/anchors/scripts/lumos_tests/test_093_situation_rule.py.json
MISMATCH governance/anchors/scripts/lumos_tests/test_ef_guard.py.json
MISMATCH governance/anchors/scripts/lumos_tests/test_evidence_sparse.py.json
```

1. 這三支在 dfca4493 與 48915b63c 都對得上,27f07019 改了測試之後就對不上。
2. 後果是 pre-push 的 `anchor verify` 會擋下。這是關著失敗,不是守衛被走過。
3. 推之前要重簽,重簽需要那一次的授權紀錄。

- **攻擊路徑:** 推論,沒有。
- **歸因:** 有證據的修復回歸(27f07019)。

### S3 新加的 `/private/tmp` 那一支沒有考題守
severity: minor
blocking: 否
引句:「check("S8 ⑫工作樹是 /private/var 開頭 → /var 那種寫法也換成 <worktree>"」
file: `scripts/lumos_tests/test_093_situation_rule.py:2090`
依據: repro: 在記憶體裡把 `("/private/var/", "/private/tmp/")` 改成只剩 var,再跑 ⑫ 的輸入

```
拿掉 /private/tmp 那一支後,考題 ⑫ 仍過: True
```

1. ⑫ 只給 `/private/var` 開頭的工作樹。
2. 有人拿掉 tmp 那一支,`TMPDIR` 在 `/tmp` 時暫存路徑又會寫進帳本,考題照綠。

- **攻擊路徑:** 推論,沒有攻擊者,只是暫存路徑外漏。
- **歸因:** 未判定(這次新增行的覆蓋缺口)。

## 三類
**① 提示注入:已看,無。** 新增的自由文字是放行理由、回頭重讀判定檔的 `why`、帳本 `note`。這批改動沒有新增把它們接進派工詞或 hook 的路徑。

**② 讀寫與執行越界:已看,無。**
- 遮路徑只做 `re.escape` 後的字串替換,沒有寫檔、執行或 shell 插值。
- 剝掉 `/private` 的寫法沒有左邊界。工作樹名是 `mkdtemp` 的隨機名,誤換到不相干路徑的機會可忽略。
- 只換摘錄文字,不影響判定。

**③ 一步就繞過的守衛:已看,無可成立的繞過。**
- **雲端:** 沒有 .NET 時 `check` 先記 `FAIL`,再丟 `_SrcOnly`。執行器在 `except` 之後仍比對 `FAIL` 增量,離開碼非 0,不會安靜略過。
- **本機全套:** `EXPECTED_SKIP_MAX` 是 0,跳過會判紅。
- **本機 `-k` 子集:** 現在會印 skip 並回 0,之前是紅。這是作者要的跳過語意,而且看得到。
- **樣本守衛:** 只排除 `ef-guard/shop.txt` 一個確切路徑,「15 個檔、8 組」的斷言還在,沒有放太寬。

## 秘密掃描與證據
- **新多出的命中:** 照編號比,r12 的 66 筆編號全部跟 r11 不同。編號含提交號,r11 是 63 筆。改用指紋、檔、行比,只多 3 筆:
  - canary 帳本第 1 行(E205ff6500f10)
  - r11 資安報告第 48 行(Ed64f8ac0577c)
  - `verdict.json` 第 35 行(E1ef723d35265)
- **這 3 筆:** 都是考題用的假帳密。
- **66 筆放行:**
  - 跟命中一一對上,全部是 `origin: ai`、`acked: false`,沒有標成人看過。
  - 舊放行沒有被改或刪。
  - curl 類各行的網址主機只有 `x`。
  - 4 個帳本 token 都查得到是治理帳的 `fix-check` 事件。
- 誤報: E205ff6500f10, Ed64f8ac0577c, E1ef723d35265 理由:假帳密,主機是 x。
- 誤報: Ef73d9886e584, Ea257e8f87943 理由:兩處 `open` 都在 `with` 裡。

## 其他核對
- **指令總目錄:** 縮字後意思沒變。「要過審」比原本的「要過高風險審」更寬,跟三級都走代碼審一致。
- **筆記:** `ef-guard` 改過的幾句跟讀取器的 `loses` 判定式、`_say_lost`、`fresh`/`still` 的分流對得上。`pitfalls-lint` 與 `guard-kill` 的改句沒看到不符。
- **回頭重讀判定檔:** 標的是 AI(sonnet),點名的行都已改。
- **夾帶:** 沒看到無關改動。

## 最後回答
- **原問題的修復效果:**
  - a:⑫ 在修前的邏輯下不會產生 `/var` 形式,所以會紅;修後 `_kill_mask_paths` 實跑兩種寫法都遮到。
  - b:讀執行器程式確認雲端會紅,沒有實跑。
  - c 與 d:只讀程式與文字。
- **相鄰路徑:** 覆蓋分析與執行目錄成立;整專案告警的訊息剝路徑不成立(S1)。
- **新發現在修前修後:**
  - S1:分岔點會剝掉;4b30f760 之後到 d72a46f0 都不剝。
  - S2:dfca4493 對得上;d72a46f0 對不上。
  - S3:修前沒有這一支;修後有,但沒有考題守。
- **沒驗到:**
  - 沒跑 `test_lumos.py`、`dotnet`、任何 lumos 閘。
  - 沒實測雲端跳過。
  - 沒用實際工具確認誰會印 `/var` 寫法。
  - 指令總目錄的 4500 字上限沒有另外量。

沒有改任何檔。

總結:最高等級 minor
