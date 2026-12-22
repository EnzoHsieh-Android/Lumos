severity: major

## F1 決策帳的「解析後要在 repo 內」另寫一份,沒用專案指定的唯一那支

severity: major
blocking: 是

引句:「inside = path.parent.resolve().is_relative_to(Path(repo_root).resolve())」

file: `scripts/lumos:55571`(對照 `scripts/lumos:75457` 的 `_path_resolves_in_root`)

- `_path_resolves_in_root(root, p)` 的說明寫明:「解析後要在某個根底下」用 `is_relative_to` 判的只有這一份。它還逐一列了呼叫端與例外,`finding-rules decide` 兩邊都不在。
- 修補在 `cmd_finding_rules_decide` 裡重寫了同一段,包含 `try/except OSError → False`。今天兩份行為相同,`decide` 只要改呼叫 `_path_resolves_in_root(repo_root, path.parent)` 即可。
- 維護風險:共用那支日後補平台特例或收緊判法,決策帳的寫入不會跟著改。下面的重現把共用那支改成一律回 False,`decide` 照樣寫入成功。
- 歸因:有證據的修復回歸(指做法上的回歸,行為沒有退步)。修前 `34888c5b` 是在 `_escape_log_guard` 裡用 `log.parent.is_symlink()`,沒有這段。兩版各跑一次「`docs` 是指到 repo 外的捷徑」,`finding-rules decide shell-quote --reject …` 都是 rc=2,所以擋外部寫入這個行為兩版都在。

依據: repro: 複製修後的 `scripts/lumos`,在 `_path_resolves_in_root` 開頭插入 `return False`,再跑 `python3.14 <副本> finding-rules decide shell-quote --reject --note "測試用理由文字" --by tester --repo <空 repo>`

```
✓ 記下了:shell-quote 拒絕(憑證 FR-f80b6e0c)
    寫入 …/架構對齊-sonnet56/dec/docs/.finding-rules-log.jsonl
rc=0
```

## F2 列樹一次帶全部路徑、失敗時當成全部正常;符號連結又被算成「檢查過」

severity: major
blocking: 是

引句:「items = _ls_tree_items(top, right, spec=[g[-1] for g in groups], timeout=120)」

file: `scripts/lumos:56110`(對照 `scripts/lumos:70516`、`scripts/lumos:60758`)

- 同一個 `_fr_check_diff` 取差異時按 `_FR_DIFF_BATCH` 分批,但剔除符號連結與超大檔這步,把全部路徑塞進一次 `ls-tree` 的參數。
- 路徑總長超過 ARG_MAX(本機 1048576)時,`ls-tree` 丟 `OSError 7`,`_ls_tree_items` 回 None。
- `_ls_tree_items` 的鄰居呼叫端拿到 None 都當失敗(丟例外或回錯誤訊息)。這裡卻寫成 `ent = … if items is not None else None`,每一支都走 `keep`,不提示也不擋。
- 結果:範圍右端的符號連結 `zz_link.py` 不再列進「沒檢查」,它指向的路徑字串被當 Python 原始碼解析,並計入 `checked`。
- 同一條路徑上,超過單檔上限的檔也不會先剔掉(`ask` 是空的),修補要擋的「整份差異先讀進記憶體」在大範圍下失效。這一點是讀碼推得,沒量記憶體。
- 附帶:`groups` 為空時 `spec=[]` 會被當成沒給,`ls-tree` 列出整棵樹。
- 歸因:有證據的原有漏查(修補只在小範圍修好)。同一批 repo,範圍都是 `4b825dc642cb6eb9a060e54bf8d69288fbee4904..main`,跑 `finding-rules check --diff … --json`:

| 檔數 | 修前 `34888c5b` | 修後 `1fd7951e` |
|---|---|---|
| 100 | checked 101,`zz_link.py` 不在 skipped | checked 100,`zz_link.py` 在 skipped |
| 6000 | checked 6001,`zz_link.py` 不在 skipped | checked 6001,`zz_link.py` 不在 skipped |

依據: repro: 用 `git fast-import` 造一個提交,含 6000 支 `"a"*220+"%06d.py"`、一支超過語法單元上限的 `zz_big.py`、一支模式 120000 的 `zz_link.py`(內容 `target_dir/elsewhere`),再跑 `python3.14 scripts/lumos finding-rules check --diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..main --repo <repo> --json`

```
== n=100
checked 100 skipped [('zz_link.py', '符號連結或子模組,沒讀它指到的內容'), ('zz_big.py', '語法單元超過上限 1500000 個(解析會吃到 GB 級記憶體)')]
== n=6000
checked 6001 skipped [('zz_big.py', '語法單元超過上限 1500000 個(解析會吃到 GB 級記憶體)')]
groups 6002 ls-tree -> None
OSError 7 Argument list too long
```

## F3 取差異的命令自己重組,沒再走 `_ns_diff`

severity: minor
blocking: 否

引句:「part = _ns_git(top, *_FR_DIFF_GIT, "diff", "--no-ext-diff", *_NS_DIFF_ARGS, rng, "--", *paths, timeout=120)」

file: `scripts/lumos:56081`(對照 `scripts/lumos:65016`)

- `_ns_diff` 的本體就是 `_ns_git(repo_root, "diff", "--no-ext-diff", *_NS_DIFF_ARGS, *args)`。修後在呼叫端重抄了一次,只為了在 `diff` 前面插全域選項。
- 日後 `_ns_diff` 在旗標清單以外加東西(例如子命令旗標或全域選項),`finding-rules check` 不會跟到。
- 專案裡這件事本來就不完全一致:`_ns_batch_diffs` 的呼叫端也自己帶 `*_NS_DIFF_ARGS`,回頭重讀另有一套。所以只列 minor。讓 `_ns_diff` 收一個前置全域選項參數(`_nodehome_cat_sizes` 的 `pre=` 是現成寫法),就不必重抄。
- 歸因:有證據的修復回歸(只指做法)。修前 `34888c5b` 這裡呼叫 `_ns_diff(repo_root, rng, "--", …)`,修後改成直接呼叫 `_ns_git`,見 `r5-repair-code.patch`。

依據: file: `scripts/lumos:65020`

## 逐條判定

- **manifest(`scripts/lumos:55140` 的 `open`)**:`_fr_read_head` 用 `with open(...)`,handle 會關,不成立。
- **新增殘留與問答**:範圍內 `governance/residual-index.json` 沒有差異。`docs/.governance-log.jsonl` 新增的 52 行裡沒有含 residual 的列。我沒看到要逐條回答的殘留,所以「換編號重問」與「第二代理是否同一個」沒有對象。
- **圖譜固定席合約**:
  - search 排除 superseded、guard kill 結束碼與 JSON、處置閘第五步、bound-tests 閘、re-inject 保留外文:修補差異沒改到這些路徑,本席沒另外跑它們的測試。
  - 測試假綠形態(翻紅釘要配前置斷言):本席沒逐支做變異,未判定。
- **`_fr_diff_py_paths` 改用 `_nodehome_name_status`、改用 `_git_toplevel`**:兩處都是改回共用函式,對齊。
- **`try_exempt` 的記憶化**:沿用同類別 `index` 的 `self.__dict__.setdefault` 寫法,對齊。
- **SARIF 輸出**:專案裡沒有共用的 SARIF 產生器,`cmd_dart_sarif` 也是手組字典,對齊。
- **`truncated` 計數**:沿用 `stats` 字典的寫法,對齊。

## 三問

**架構一問(分層與依賴方向)**:`_fr_` 這層仍只呼叫底層的 git、樹與批次讀取共用函式,呼叫者仍是 `cmd_finding_rules_*`,沒有跨層直呼(`scripts/lumos:56052` 一帶)。偏離在重用不足:F1(`scripts/lumos:55571` 對 `75457`)與 F3(`56081` 對 `65016`)。

**架構二問(命名與錯誤處理)**:`_fr_` 前綴、rc 0/2、「擋下:」走 stderr 都跟鄰居一致(`scripts/lumos:55573`)。不一致的是 `_ls_tree_items` 回 None 時靜默放過(`56113` 對 `70518`),即 F2。

**架構三問(第二種做法)**:有一處實質的第二份,即 F1 的路徑包含判定;F3 是小規模重抄。原子寫入沿用 `_write_bytes_atomic`,追加帳沿用 `_jsonl_append_verified`(`scripts/lumos:55580`)。

**修補鏡頭①(原問題修好的行為證據)**:我自選案例,兩版各跑同一支腳本。

| 案例 | 修前 | 修後 |
|---|---|---|
| `--repo` 指到子資料夾 | 「範圍裡沒改到 Python 檔」 | 報出 `a.py:4` |
| 環境有 `GIT_LITERAL_PATHSPECS=1` | 同上,漏報 | 報出 `a.py:4` |
| 範圍裡只有刪行 | 「範圍裡沒改到 Python 檔」 | 改講只有刪行、改名或改權限 |
| 符號連結(100 支規模) | 算成檢查過 | 列進沒檢查 |
| 符號連結(6000 支規模) | 算成檢查過 | **仍算成檢查過**(F2) |

`try_exempt` 效能、JSON 重讀、SARIF、截斷計數這幾項沒在修前版本跑同一案例,未判定。

**修補鏡頭②(正常、錯誤、相鄰路徑)**:
- 一般 `--diff`(`--repo` 指 repo 根)兩版都報出同一處 `a.py:4`。
- `docs` 指到 repo 外的捷徑,兩版 `decide` 都是 rc=2。
- 修後版本 `scripts/test_lumos.py -k finding_rules` 得到 275 passed、0 failed。這組沒在修前版本跑。
- `docs` 指到 repo 內照寫,本席沒跑,未判定。
- 以上只涵蓋這幾個案例,不代表整體無回歸。

**修補鏡頭③(新發現在修前、修後的結果)**:
- F1:兩版都擋外部捷徑,修後多了一份重複判定。
- F2:大範圍下兩版結果相同,都是漏列。
- F3:修前走 `_ns_diff`,修後重組,輸出行為沒有觀察到差異。

本席的臨時目錄已刪除。

不對齊共 3 條,其中 major 2 條。

最高等級是 major。
