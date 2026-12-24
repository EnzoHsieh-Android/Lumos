severity: minor

## F1 掛鉤處置提示改成比對訊息字串來決定印不印

severity: minor
blocking: 否
依據: 命名與錯誤處理
引句:「if any("支沒登記的檔" in x for x in msgs):」

`_anchor_verify_split` 用人看的中文訊息子字串反推「名單檢查抓到新掛鉤」(``file: `scripts/lumos:48069` ``)。這個字串的來源在另一支函式 `_anchor_hook_roster`(``file: `scripts/lumos:50660` ``)。

鄰居的單檔模式是直接看名單清單空不空(``file: `scripts/lumos:50692` `` 到 50698),沒有比對文字。我在 `scripts/lumos` 搜同型寫法(`any("中文" in … for …)`),只找到這一處。

失敗場景:改了 `_anchor_hook_roster` 那句措辭,分檔模式的處置提示就不印了,單檔模式照印。現有案例有斷言 `ANCHOR_FILES`,會抓到,所以只算一致性問題。

建議:`_anchor_split_problems` 把名單檢查的結果單獨回傳,印出端看它空不空。

歸因:有證據的修復回歸(僅指寫法一致性,行為本身是修好的)。
- 修前:`git show 646ff807d:scripts/lumos` 的寫法是 `if extra`,看清單空不空,不比字串。
- 修後:第 48069 行改成比字串。
- 同一案例 `-k t_tsplit_known_hook_message`(修前版本套修後的測試檔):修前 1 過 3 紅,紅的含機讀輸出混進提示;修後 4 過 0 紅。

## F2 推送掛鉤為了拿 git 的錯誤訊息,把同一個指令再跑一次

severity: minor
blocking: 否
依據: 命名與錯誤處理
引句:「git -C "$REPO_ROOT" status --porcelain --untracked-files=all -- $_BASELINE 2>&1 >/dev/null || true」

同一支掛鉤的鄰居寫法有兩種,都只呼叫一次:
- 不重導錯誤輸出,讓它直接印到終端(``file: `scripts/hooks/pre-push:468` `` 的 `anchor verify`)。
- 用 `2>&1` 一次接住(``file: `scripts/hooks/pre-push:766` ``、831)。

修後這段先用 `2>/dev/null` 丟掉錯誤訊息,失敗時再跑第二次 git 去拿(``file: `scripts/hooks/pre-push:511` ``)。第二次若成功,「git 說:」後面是空的,第一次失敗的原因就遺失了。

要做到「判斷只看標準輸出」,拿掉 `2>/dev/null` 就夠:命令替換本來只接標準輸出,錯誤訊息會直接印出來,第二次呼叫也不需要。

重現:用假 git 讓第一次 `status` 失敗並印 `fatal: index.lock 暫時失敗`,第二次成功,抽出這一段用 bash 跑。

歸因:有證據的修復回歸。
- 修前(646ff807d):「git 說:」下面有 `fatal: index.lock 暫時失敗`;同時多記了一筆 passed,那是修前原有的問題。
- 修後(2c4d90c8e):只記擋下,但「git 說:」下面是空的。
- 同一案例 `-k t_tsplit_prepush_unsaved_signature`(修前版本套修後的測試檔):修前 5 過 2 紅,修後 7 過 0 紅。案例裡的假 git 每次都失敗,所以照不到這個情形。

## 三問

**1. 分層與依賴方向:對齊。**
- `suite_split._part_rels` 載入主程式、重用它的收檔規則,載入手法同 ``file: `scripts/push_queue.py:43` `` 到 45。新增的 `SyntaxError` 轉成本檔自己的 `SplitError`(``file: `scripts/suite_split.py:173` ``)。
- `_anchor_is_split` 透過新的 `_suite_has_parts` 走同一支 `_suite_part_rels`。
- `_entry_strays` 改用本檔的 `units` 加 `test_names`,不再另寫正規式。
- 沒看到跨層直呼。

**2. 命名與錯誤處理:不對齊兩處(F1、F2)。**
- 其餘對齊:`_anchor_write_sig` 照用 `SuitePartsError`。
- `merge_replay.git(ok=…)` 把原本兩支合成一支,失敗丟 `SystemExit` 帶原因,跟 `suite_split._git(check=…)` 同一路數(``file: `scripts/suite_split.py:160` ``)。

**3. 第二種做法:對齊,沒有要列的。**
- `_anchor_name_unsafe` 仍以既有的 `_repo_ref_token_unsafe` 打底(``file: `scripts/lumos:50809` ``),只加兩個條件。
- 代理字元的正規式跟 `_SECINV_SURROGATE_RE`(``file: `scripts/lumos:9667` ``)內容相同。主程式另有別處也就地寫這個範圍(第 63431 行),鄰居本身不一致,所以不列。
- `units` 掛 `functools.cache`:主程式多用模組層字典做快取。這裡是獨立小腳本、用標準庫裝飾器,我判不算第二套做法。

不對齊共 2 條,其中 major 0 條。

## 三項核對與未驗範圍

- **修復效果**:只驗了上面兩支配對案例,修前紅、修後綠(修前版本套用修後的測試檔)。涵蓋 `r2-fix.json` 的 G1 與 G3。
- **正常路徑仍成立**:只限這兩支案例內的路徑,例如簽章都提交了就不擋、git 成功但印警告不擋、真的多一支掛鉤照樣有提示。
- **未判定**:G2、G4、G5 的案例本席沒跑(本席只判一致性),修復效果與相鄰路徑都未判定。沒跑整套測試。
- **新發現**:F1、F2 的修前修後結果寫在各條裡。

## 固定席

以下「修補沒碰到」是指 `r3-repair.patch` 的檔案與段落範圍。

- **Issues/code-loop守衛main-direct盲區**:它講的是 `pre-push` 依 `merge-base..HEAD` 判級的那段。修補只改簽章有沒有提交那一段,沒碰到。
- **Systems/anchor-integrity**:修補改的就是它管的驗簽與掛鉤段,筆記同批有更新。一致性只有 F1、F2。
- **Systems/bound-tests-gate**(合約):修補沒改 `code-loop check` 跑綁定測試的邏輯,也沒改 `ci.yml`。合約測試本席沒跑。
- **Systems/lumos-cli-lifecycle**(合約):修補沒碰 re-inject,合約測試沒跑。
- **Systems/測試執行器**:`test_lumos.py` 的改動都在 `t_tsplit_*` 案例內,沒改執行器。
- **Systems/guard-kill**(合約):修補沒碰 `guard kill` 的離開碼與 JSON 輸出,合約測試沒跑。
- **Systems/pitfalls-code-loop**:修補沒改判級與代碼審邏輯。
- **Systems/lumos-cli-read**(合約):修補沒碰 `search`,合約測試沒跑。
- **只列名的其餘節點**(測試假綠形態、loop-convergence-recording、design-loop 等):本席沒逐篇開,是否受影響未判定。
- **新增殘留的合約問題**:沒有。審查範圍內 `governance/residual-index.json` 與 `docs/.ledger` 的新增行搜 `residual` 是 0 筆,所以沒有問答被換編號或改字重問,也沒有第二個代理可比對。派工詞列的舊路徑 `docs/.governance-log.jsonl` 在這個範圍內沒有改動。

實驗都在我自己那層臨時目錄做,做完已用指定的字面指令刪掉。repo 內沒有改任何檔。
