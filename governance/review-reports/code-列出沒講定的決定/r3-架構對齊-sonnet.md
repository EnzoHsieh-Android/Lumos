severity: minor

## 架構對齊審查(第 3 輪,架構對齊-sonnet)

對照的既有寫法有三處:選擇點判讀收答案的 `_choice_layer_record`、`_choice_layer_list` 一帶(`scripts/lumos:99226`、`:98985`),題目清單與排序,以及全專案共用的改動指紋 `_patch_file_changes`(`scripts/lumos:45384`)。結論是整份修補沒有引入第二種存檔、排序、併題、消毒或路徑限制的做法。下面五條都是命名、落點或依賴方向的不一致,結構本身沒歪。

### 四問

**1. 分層與依賴方向**
- 這份改動大致順著原有方向:`_sd_` 往下呼叫 `_choice_layer_*`、`_ns_diff`、`_lens_*`,例如 `scripts/lumos:20778`、`:20586`、`:21083`。
- 有一處反向:通用的選擇點判讀層 `_choice_layer_str_errs`(`scripts/lumos:99063-99075`)現在引用「列決定」區段的常數 `_SD_BAD_CHAR`(`scripts/lumos:20491`)。原本整個選擇點判讀層沒有任何一處引用 `_SD_` 開頭的東西(見 F1)。
- `_sd_stale` 吸收了「比某個提交時,起點從那個提交算」,推送前提醒因此共用同一條路(`scripts/lumos:21083`)。這是收斂成單一路徑,方向正確。

**2. 命名、錯誤處理、離開碼、輸出方式**
- `except (OSError, ValueError, RecursionError)` 跟 repo 既有寫法一致,例如 `scripts/lumos:28399`、`:21002`。
- 拿掉 `UnicodeDecodeError` 沒有問題,它是 `ValueError` 的子類。
- 退件訊息的格式有兩處不一致(F1、F3)。
- 推送前提醒的 `except Exception` 降級成一行,符合計劃的「只提醒不擋」。

**3. 有沒有引入第二種做法**
- 逐支算指紋這件事,repo 本來就有 `{檔名: 指紋}` 這種形狀的 `_patch_file_changes`,所以新加的 `_sd_sum`、`_sd_sums` 是第二套(F4)。
- 拿掉 `_sd_handed_in` 裡「清單在才讀答案檔」的保護後,跟 `_choice_layer_record` 的順序不同(F2)。
- 測試新增 `_sd_swap` 一個暫時換掉函式的輔助,同檔已有兩種既有做法(F5)。
- 讀檔、消毒、路徑限制、存檔、排序、併題都沒有另起一套。`_SECINV_SURROGATE_RE`、`_choice_layer_work`、`_choice_layer_json`、`_ns_diff`、`_so_late` 都是照用既有的。

**4. 落點**
- 修補同時改了選擇點判讀的收件行為(多一種退件原因、結果檔巢狀太深視為讀不到),但選擇點判讀的家 `Systems/規格閘.md:126` 沒有更新(F6)。
- 新 PITFALL 寫進 `Systems/細節出處檢查.md`,對「不是 UTF-8 的字」那條合理。

### F1 選擇點判讀層反向引用「列決定」的常數,訊息格式也跟同一串退件原因不一致
severity: minor
blocking: no
引句:「errs.append(f"{k}:{_SD_BAD_CHAR}")」
依據: file: `scripts/lumos:99075`
- 輸入:選擇點判讀的結果檔裡,`before`、`after`、`question`、`reason` 四欄之一含 `\ud800` 這類壞字元。
- 走到 `_choice_layer_str_errs` 的新分支,拿 `_SD_BAD_CHAR` 組退件原因。這個常數定義在「沒講定的決定」區段(`scripts/lumos:20491`),通用判讀層因此依賴功能層。日後撤掉或搬動列決定,這一個分支才會 `NameError`。同樣的檢查在列決定那邊(`scripts/lumos:20834`)是另外寫一份,兩邊各一條,常數卻只有一份,應該擺在判讀層、由列決定去用。
- 訊息格式:同一串退件原因是 `before 不能空`、`after 超過長度上限(…)` 這種「欄位名 空白 原因」。新的一條是 `after:有一欄含壞掉的字元(…)`,用冒號,而且欄位名講了兩次(冒號前一次,「有一欄」又一次)。
- 歸因:修補造成的。修前版(`git show 98670ba55982:scripts/lumos`)沒有 `_SD_BAD_CHAR`,判讀層也沒有壞字元檢查;修後有。

### F2 `_sd_handed_in` 拿掉「清單在才讀答案檔」,跟判讀層收答案的順序不同
severity: minor
blocking: no
引句:「items = _choice_layer_load_result(path)」
依據: file: `scripts/lumos:20934`(對照 `scripts/lumos:99233`)
- 對照:`_choice_layer_record` 寫成 `res = _choice_layer_load_result(result) if lst is not None else None`,清單不在就不碰答案檔。
- 修前版 `_sd_handed_in` 也有這道保護:`items = _choice_layer_load_result(path) if lst and lst["plan"] == rel else None`(修前 `scripts/lumos:20913`)。
- 現在清單不在或屬於別份計劃時,還是會先把答案檔整個讀進來解析。`_choice_layer_load_result` 的 `read_text` 沒有大小上限。
- 重現:`_sd_handed_in(repo, rel, 不存在的檔, "0"*12)` 回傳「清單不在了」,但實際已呼叫過一次 `_choice_layer_load_result`(換掉函式計次,記到 1 次)。
- 錯誤訊息跟結果不變,只是拒絕時多讀一遍檔。刪掉的條件在結果上確實多餘,但讀取順序跟判讀層不一致。
- 歸因:修補造成的。修前版清單不在時不讀答案檔,修後會讀。

### F3 純改名的檔名直接抄 git 的原文,帶引號的路徑不還原
severity: minor
blocking: no
引句:「moved = re.search(rb"\nrename from ([^\n]+)\nrename to ([^\n]+)", x)」
依據: repro: 在臨時 git 專案裡 `git mv 'q"t.kt' 'q"u.kt'` 後呼叫 `_sd_split(_ns_diff(d, "-U8", "HEAD", "--"))`
```
[{'file': 'plain name.kt → plain2 name.kt', 'why': '只改了檔名'}, {'file': '"q\\"t.kt" → "q\\"u.kt"', 'why': '只改了檔名'}]
```
- 同一個函式裡,非改名的特殊檔名走 `_diff_git_same_name`(`scripts/lumos:71076`),會把 git 的引號還原。repo 既有的做法也是還原(`_git_unquote_path`,`scripts/lumos:45355`)。
- 新的改名分支自己用正規式抓,沒還原,所以名字含 `"` 或反斜線時,「附不了的清單」顯示的是帶引號與跳脫的原文。
- 影響只在提示文字,檔名是顯示用;含 `"` 的檔名很少見。
- 歸因:修補造成的。修前版改名的檔走 `_diff_git_same_name(head) or head[len("diff --git "):]`,兩半不同時顯示 `a/x b/y` 原樣。修後可讀性變好,但引號的處理跟旁邊那條路不一致。

### F4 逐支改動指紋另寫一套,沒說明為什麼不用既有的 `_patch_file_changes`
severity: minor
blocking: no
引句:「一支檔加減的行的指紋(不含行號與前後文;行尾的 CR 與 BOM 不算)」
依據: file: `scripts/lumos:20555`(對照 `scripts/lumos:45384`)
- repo 已有 `_patch_file_changes`,輸出 `{檔名: sha256}`,是回頭重讀與資安席共用的「改動指紋」。
- `_sd_sum`、`_sd_sums`、`_sd_pieces` 這次把「列決定」的指紋也改成同樣的 `{路徑: 指紋}` 形狀,再合成一個總指紋。
- 兩者算法確實不同:既有那套把上下文行與段落標頭算進去(防資安席被搬同一段 `-check/+allow` 騙過);列決定只算加減的行,合進主線後上下文變了也不誤報。這個差別是計劃明講的取捨(〈用詞〉改動的指紋、`Systems/細節出處檢查.md` 的 WHY「只比這條分支加減了哪些行」)。
- 缺的是回頭條件:計劃的 PRIOR-ART 只借了 git 的 patch-id(計劃第 63、196 行),沒提 repo 內已有的 `_patch_file_changes`,也沒寫為什麼不能改用它的選項。下一個讀的人會以為是疏漏。⚠ 這條判成「有理由的第二套」,不升 major。
- 歸因:原本就有(第一輪已有自己的算法);這份修補只是改成逐支形狀,讓兩套更像。修前版是整份一起算,修後逐支再合併。

### F5 測試新增 `_sd_swap`,同檔已有兩種既有的暫時換掉函式寫法
severity: minor
blocking: no
引句:「把共用模組的幾個名字暫時換掉,離開一定換回(整個程序共用同一份模組)。」
依據: file: `scripts/test_lumos.py:162059`(對照 `scripts/test_lumos.py:15740`)
- 既有寫法一:`_ckp_inproc(root, fake, fn, **patch)` 換掉常數與函式、收尾還原(`scripts/test_lumos.py:162059`)。
- 既有寫法二:`unittest.mock.patch.object`(`scripts/test_lumos.py:11495`、`:15740`)。
- 新增的 `_sd_swap` 是第三種,放在 `scripts/test_lumos.py:212024`,而且同一份修補裡的 `t_spec_decisions_after_material` 另用手寫 try/finally 換回 `m._ns_diff`。
- 影響只在測試維護,功能與覆蓋沒問題。
- 歸因:修補造成的。修前版沒有這類測試。

### F6 選擇點判讀的行為變了,它的家節點沒更新
severity: minor
blocking: no
引句:「elif _SECINV_SURROGATE_RE.search(v):」
依據: file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:126`
- 這份修補讓選擇點判讀多了一種退件原因(壞字元),也讓判讀結果檔、清單檔巢狀太深時改回「讀不到」而不是崩潰,見 `scripts/lumos:99074`、`:99219`、`:98985`。
- `Systems/規格閘.md` 的 WHY 逐條列了判讀記錄驗證規則(第 126 行:鍵、欄位、層數、字數上限、引句等),這次新增的規則沒進去。
- 這份改動的筆記只寫進 `Systems/細節出處檢查.md` 與計劃、驗證兩篇,內容是「不是 UTF-8 的字」那一條。判讀層的新規則在筆記裡找不到,只在測試裡有:`t_choice_layer_partial_record` 的 S9 兩條新檢查。
- 歸因:修補造成的。修前版沒有這個行為,也就沒有需要記的規則。

## 三問

**1. 修補要解的問題真的解了嗎?** 就我讀到的範圍,架構層面的目標達成。
- 逐支算指紋、純改名顯示舊名到新名、非 UTF-8 檔不崩,三項在程式與單元測試裡都有對應。
- 推送前提醒改成共用 `_sd_stale`(`scripts/lumos:21083`、`:21192` 附近),起點的算法收斂成一處。
- 我沒有重跑測試,功能面請看正確性席。

**2. 修補處的正常、錯誤與相鄰路徑還成立嗎?** 讀程式看起來成立。
- 刪掉的條件逐條對過:
  - `_sd_merge_asks` 的 `if d["cover"]`:`cover` 空集合時 `any()` 本來就是 False,等價。
  - `or d is not open_[0]`:沒有存活題目的組只可能有一個決定,等價。
  - `_sd_print_top` 的 `if k in _SO_STATE_ZH`:清單檔讀入時 `_sd_row_ok` 已要求 `state in _SO_STATE_ZH`(`scripts/lumos:20985`),等價。
  - `_sd_record` 的 `old["list"] != lid`:同一編號重交時 `old["made"]` 必然等於 `lst["made"]`,條件不會成立,等價。
  - `_sd_handed_in` 的 `if lst and …`:結果上等價,但失去「清單不在就不讀答案檔」這個順序(F2)。
- `choice-layer` 收判讀結果:`_choice_layer_load_result`、`_choice_layer_json` 改成接 `RecursionError`,`UnicodeDecodeError` 仍屬 `ValueError` 子類,原有的讀不到路徑不受影響。
- 選擇點清單那份:`_sd_points` 呼叫 `_so_report` 時 `tip=` 往下傳到 `_sd_stale`,這條路徑我只讀不跑。

**3. 新發現的同一個案例,修前修後各是什麼結果?**
| 條目 | 修前 | 修後 |
|---|---|---|
| F1 | 判讀層沒有壞字元檢查,也不引用 `_SD_` 常數 | 退一筆、訊息用冒號;判讀層開始依賴列決定的常數 |
| F2 | 清單不在時不讀答案檔 | 清單不在也讀、解析答案檔 |
| F3 | 改名的檔顯示 `a/x b/y` 原樣 | 顯示 `x → y`,帶引號的路徑不還原 |
| F4 | 整份一起算指紋 | 逐支算再合成,仍是另一套 |
| F5 | 無對應測試 | 新增 `_sd_swap` |
| F6 | 判讀層沒有這項規則 | 有,但家節點沒寫 |

## 固定席

對 `r3-fixed-nodes.md` 列的筆記,只針對這份修補(`r2-repair.patch`)回答:
- `Systems/規格閘.md`(未列在固定席清單,但它是選擇點判讀的家)會被影響:判讀記錄驗證多一種退件原因、結果檔巢狀太深改成讀不到,筆記沒更新(F6)。
- `lumos-cli-read.md`、`guard-kill.md`、`pitfalls-code-loop.md`、`bound-tests-gate.md`、`loop-convergence-recording.md`、`design-loop.md`、`lumos-cli-lifecycle.md`、`測試假綠形態.md`:不受影響。這份修補沒動 search 排除、guard kill 的離開碼、代碼審門檻、綁定測試閘、迴圈收斂、設計審處置閘、re-inject,也沒改「還原翻紅釘」的規則。
- `測試假綠形態.md` 還有一點:修補另寫了「逐處改壞仍有三分之一照綠」的新 PITFALL,放在 `Systems/細節出處檢查.md`,沒放進這篇;屬於落點判斷,不算被影響。
- 清單裡標「超出上限,只列名」的那批(`reversibility-governance-ledger`、`測試執行器`、`check-t-sentinel`、`arch-alignment-lens`、`lumos-refcheck` 等):不受影響。這份修補沒改它們描述的機制;`arch-alignment-lens` 的對齊檢查規則也沒變。
- 清單裡的各篇 `Projects/*_計劃`(規格閘不把不做節的詞算進風險、前端知識與風險詞、派工鏡頭可指定目標repo、回頭重讀指紋不因主線前進失效等):不受影響。其中「回頭重讀指紋不因主線前進失效」跟 F4 的 `_patch_file_changes` 有關,但修補沒動它。

最高等級:minor。五條都是命名、落點或維護成本上的不一致,沒有引入第二種存檔、排序、併題、消毒、讀檔或路徑限制的做法,也沒有跨層直呼。

暫存的 `/tmp/lumos-seat-work/code-列出沒講定的決定/架構對齊-sonnet` 已照派工詞刪除,沒有改 repo 裡任何檔。
