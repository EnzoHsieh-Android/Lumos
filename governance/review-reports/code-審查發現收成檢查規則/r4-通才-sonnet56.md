severity: major

## F1 `--diff` 改成只取 Python 檔後,有些情況整批差異變成空的,並回報「沒改到 Python 檔」

severity: major
blocking: 是
引句:「part = _ns_diff(repo_root, rng, "--", *[":(literal)" + x for g in groups[k:k + 200] for x in g], timeout=120)」
file: `scripts/lumos:55739`

- **原因**:`_fr_diff_py_paths` 拿到的是「從版本庫根算起」的路徑,再用 `:(literal)` 當路徑限制傳回 git。`:(literal)` 是相對於 `git -C` 的目錄解讀,不是相對於根。專案裡其他地方用的是 `:(top,…)` 或 `--literal-pathspecs`,後者另有需要時帶 `core.precomposeunicode=false`。
- **情境 A**:`--repo` 指到子目錄。git 找的是 `sub/sub/b.py`,差異為空。
- **情境 B**:環境有 `GIT_LITERAL_PATHSPECS=1`。`:(literal)` 被當成檔名的一部分,差異為空。
- **情境 C**:macOS 上,版本庫裡的檔名是分解形式(NFD),例如在別的系統提交的 `café.py`,而 `core.precomposeunicode=true`。傳進去的路徑被轉成合成形式,對不上。
- **結果**:三種情況都是 rc 0,印「沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔)」,也沒列進「沒檢查」。修前版本三種都報得出命中。派審前置紀錄會把沒檢查的範圍讀成沒改 Python。
- **歸因**:有證據的修復回歸。
  - 修前 214c70c5 與修後 34888c5b 用同一個臨時 repo 跑 `finding-rules check --diff HEAD~1..HEAD`。
  - 情境 A、B、C:修前都報 1 處,修後都印上述訊息。
  - 不帶這些條件、`--repo` 指根目錄:修後正常報 1 處。
- **測試缺口**:`-k finding_rules` 修後 260 過、0 敗,沒抓到這件事。

依據: repro: `python3.14 <修前或修後副本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <臨時 repo>/sub`(第 3 個提交只新增 `sub/b.py`,內容是 `return json.loads(s)`)
```
== before --repo sub
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  sub/b.py:4  fr/json-shape-unchecked  JSON 讀進來沒驗形狀就直接回傳(…)
== after --repo sub
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
== after --repo root
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  sub/b.py:4  fr/json-shape-unchecked  …
```

## F2 `docs` 是指向版本庫內的捷徑時,原本能用的手動逃逸記帳現在被擋

severity: major
blocking: 是
引句:「if log.is_symlink() or log.parent.is_symlink():」
file: `scripts/lumos:24383`

- **輸入**:版本庫裡 `docs -> docs-real`,目標仍在版本庫內。從專案目錄跑 `lumos loop escape <迴圈> --stage prod --severity minor …`。
- **走到哪**:圖譜路徑是 `<根>/docs/<名>-knowledge`,所以帳檔的上一層就是捷徑 `docs`。
- **壞在哪**:共用的 `_escape_log_guard` 回 2,逃逸事件記不下來。撤回走同一道檢查,`finding-rules decide` 也一樣。這道檢查沒有分辨捷徑指到版本庫內還是版本庫外。
- **不一致**:`_auto_escape` 不經過這道檢查(呼叫點只有手動記帳、撤回、決策帳三處),所以自動記帳照寫,手動記帳被擋。
- **歸因**:有證據的修復回歸。同一個臨時 repo、同一指令,修前 rc 0 並寫入帳本,修後 rc 2。

依據: repro: `cd <docs 是捷徑的臨時 repo> && python3.14 <副本>/scripts/lumos loop escape code-abc --stage prod --severity minor --desc "symlinked docs test case" --missing-defect-ref "沒有任何佐證可以附上"`
```
== before
✓ 逃逸入帳:迴圈 code-abc 放行的東西在「prod」被抓到 minor 級缺陷。
rc=0
== after
擋下:逃逸帳檔或它所在的資料夾是一個符號連結,不往裡寫(帳本必須是普通資料夾裡的普通檔案):
    …/sym/docs/.escape-log.jsonl
rc=2
```

## F3 只刪行的 Python 改動被說成「範圍裡沒改到 Python 檔」

severity: minor
blocking: 否
引句:「_fr_out("沒有可檢查的 Python 檔" + ("(範圍裡沒改到 Python 檔)" if diff and not skipped else "") + ",三條規則都沒跑。")」
file: `scripts/lumos:55900`

- **輸入**:範圍裡只對 `a.py` 刪行,例如刪掉 `if not isinstance(d, dict): return None` 這兩行。
- **走到哪**:`_fr_diff_targets` 對沒有新增行的檔直接略過,所以 `done` 與 `skipped` 都是空的。
- **壞在哪**:訊息說範圍裡沒改到 Python 檔,實際上改了,而且刪掉的正是 JSON 形狀檢查。前置紀錄照抄就是錯的敘述。純改名、只改權限的情況走同一條路。
- **歸因**:有證據的原有漏查(漏檢本身修前就有);這句錯誤敘述是修補新增的文字。修前印「三條規則都沒有命中(只看範圍裡改到的行)」,修後印上面那句。

依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <臨時 repo>`
```
== before
三條規則都沒有命中(只看範圍裡改到的行)。
== after
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
```

## 逐條判定

**pitfalls 清單**
- `open(` 資源題(manifest 第 54802 行;證據包 `Ecc29e1834fae`,第 54855 行):誤報。`_fr_read_head` 用 `with open(...)`。
- 併發類(鎖、交易):依派工指示判範圍外,誤報。
- 證據包的 secret-scan 是「沒掃到(off)」,不能當成已檢查。

**圖譜固定席**
- `lumos-cli-read`(search 排除規則):不影響,這次沒動 search。
- `guard-kill`(結束碼與 JSON 純度):不影響,沒動 guard kill。
- `pitfalls-code-loop`:簿記白名單多了決策帳,只讓該帳的提交不使留痕失效,沒看到破壞。
- `design-loop`(處置閘第五步):不影響,沒動處置閘。
- `bound-tests-gate`:不影響,沒動合約測試的執行路徑。
- `lumos-cli-lifecycle`(re-inject):不影響。
- `測試假綠形態`:與合約行無直接牽連。
- `loop-convergence-recording`:不影響記帳寫法。
- 逃逸帳相關行為:受 F2 影響。
- 其餘只列名的節點:沒有逐篇打開,未判定。

**新增殘留**:`governance/residual-index.json` 在此範圍沒有改動,`docs/.governance-log.jsonl` 新增行裡沒有 `residual` 字樣。據此判沒有新殘留,所以沒有換編號重問或換代理的對象。

## 三問

**① 原問題的修復效果有何行為證據**(同一支探針對兩版跑)

| 案例 | 修前 214c70c5 | 修後 34888c5b | 判定 |
|---|---|---|---|
| if/else 兩邊都 `json.loads`,之後取值 | 只報第 6 行 | 報第 4、6 行 | 已修復 |
| 標記寫成粗體清單、引用加勾選框、表格列 | 三種都不認 | 三種都認 | 已修復 |
| 句中引述的標記 | 不認 | 不認 | 維持 |

`docs` 捷徑指到版本庫外的擋下行為:修後 `t_finding_rules_log_dir_symlink` 通過;修前版本我沒跑這個外部情境,未判定。分批讀檔的記憶體改善:兩版我都沒量,未判定。

**② 正常、錯誤與相鄰路徑是否仍成立**
- `--repo` 指根目錄的 `--diff`:兩版都報同一處。
- JSON 取值前改設成 `{}`、以及有 `isinstance` 檢查的案例:兩版結果相同。
- 同一行兩次 `json.loads`:修前報兩筆,修後報一筆。第二次讀到的值之後沒被取用,修後結果合理。
- 2MB 級的空白、引用、清單記號長行:新的標記正規式兩版都在 0.2 秒以內。
- `--repo` 子目錄、`docs` 是版本庫內捷徑:不成立,見 F1、F2。
- 超大檔改成整支略過、`--diff A...B` 改成拒收:我只讀了程式,沒有跑兩版對照,未判定。

**③ 新發現在修前、修後的結果**:F1、F2 修前正常、修後壞;F3 漏檢兩版都在,錯誤敘述只在修後出現。以上不代表整體沒有其他回歸。

臨時目錄已用指定的那行指令刪除,repo 沒有改動。

最高等級是 major。
