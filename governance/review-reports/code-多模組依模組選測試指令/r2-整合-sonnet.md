severity: major

審查範圍:修補差異 `4f8a22b5..503e2e8d` 的文件包與程式包,對照 repo 現況。全程只讀,探針與測試暫存已刪。下面 n1 到 n8 是本席的 8 條 finding。

### n1 預期值表改了、簽核還停在舊表,推送前會被擋
severity: major
blocking: 是
依據: repro: 對三個版本各算一次預期值表指紋(`_expected_table_sha`,表由 `_expected_table_lines` 取出)
```
a0209457 106 ea97710bcc71   (簽核當時)
4f8a22b5 106 ea97710bcc71
503e2e8d 118 2cec616c5789   (本輪修後)
```
治理帳裡這份計劃只有一筆 `expected-signed`:`table_sha` 是 `ea97710bcc71...`,`row_count` 是 106。本輪帳只多了 `anchor-approve`,沒有新的 `expected-signed`。
file: `docs/.governance-log.jsonl` 裡 `ts` 為 2026-12-15T19:07:02 那一筆 `expected-signed`(原文:「AI 代簽:106 列預期值逐列對過計劃」)。
引句:「呼叫端直接給的設定字典,表的鍵混了字串 `core/money` 與數字 `1`」
失敗場景:本輪新增 12 列、改了 1 列(CAFÉ 那列的理由欄),表指紋已變。推送前掛鉤 `_expected_push_one` 查不到對應指紋的簽核,會回「預期值表(指紋 …)還沒簽,或簽完又改過表」並擋推送。接手的人從計劃的〈實作紀錄〉讀不到「還要重簽」。
⚠ 重簽(`lumos signoff --expected`)可能打算留到收尾,但卷證與筆記都沒寫。
歸因:有證據的修復回歸。修前 4f8a22b5 與簽核時指紋相同,修後指紋變了。

### n2 計劃〈做法〉還寫「這份不另加提醒」,跟本輪改成「提醒一次」矛盾
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md:112`
引句:「所以改成載入設定時在標準錯誤提醒一次(不擋、不記成表的錯誤)」
該檔第 112 行(本輪沒改到)寫著「`test.module_cmds` 也一樣;這份不另加提醒(見〈不做〉)」。同一份計劃的〈不做〉、S1 條款、預期值表、`scripts/lumos` 的 `_module_cmds_top_ignored_warn` 都已是「提醒」。
失敗場景:接手的人讀到〈設定與載入〉這一條,會以為沒有提醒、把那段程式當成多餘,或以為 `test.run_cmd` 與 `test.module_cmds` 的提醒是不對稱的。
歸因:有證據的修復回歸。修前〈做法〉與〈不做〉都寫「不提醒」,是一致的;修後只改了〈不做〉。

### n3 共用查法的快取說明沒跟上「索引鍵多了平台根、由最外層共用」
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md:120`
引句:`ik = (str(p.get("root")), plat)`
計劃〈共用查法〉第 3 步仍寫「用 cache(每個呼叫端自己的一份,一個平台只建一次)」和「索引一本(鍵是平台名)」。另外,`docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:48` 的 WHY 還寫 `[代價:有表的平台每個呼叫端要建一份測試名對測試檔的索引`。程式碼註解與同檔第 58、167 行已是「最外層建一份往下傳、鍵是 (平台根, 平台名)」。
失敗場景:接手的人照〈共用查法〉去找「每個呼叫端自己建」的程式會找不到;照「鍵是平台名」寫測試或改程式,同名不同根的平台會互拿索引。
歸因:有證據的修復回歸。修前文件與程式一致,修後程式變了而這兩處沒跟。

### n4 同一段訊息長度上限,一句說每段 480 字、同一段末又說各 80 字
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md:101`
引句:「轉寫後一個字最多變成六個字,所以每段的上限是 480 個字加」
同一行後半沒改,仍寫「整句訊息因此有長度上限(固定字數加最多三段各 80 個字)」。
失敗場景:接手的人依這句算整句上限,會得出 80 字的結論。含零寬字元的鍵實際可印到 480 字(我用 81 個 U+200B 實測輸出 481 字)。
歸因:有證據的修復回歸。「80 字」是舊句,本輪只在同一段中間插了「480」那一句。

### n5 「一次修正關卡各只建一次索引」講過頭
severity: minor
blocking: 否
依據: file: `scripts/lumos:26690`(`cmd_loop_fix_check` 第 5 項,`bt = _bound_tests_check(tree, f"{base}..{head}")`)
引句:「所以一次合約測試閘、一次規格閘、一次修正關卡各只建一次」
這句在 `Systems/test-profile-multiplatform.md` 的〈成本〉。計劃〈做法〉也寫「`cmd_loop_fix_check` 一次執行……傳給它叫的每一處」。
程式實際只把 `_mc_cache` 傳給第 4 項(`_spec_gate_judge_items(..., _mc_cache)`)。第 5 項的 `_bound_tests_check` 沒有收快取參數,自己建一份。有表又有受波及合約時,一次修正關卡會建兩份。計劃〈實務隱患〉的成本條寫「判紀錄裡的測試那一段一份」是準的,所以三處講法互相不一致。
預期值表 S4 只有修正關卡第 4 項的計數案例,第 5 項沒有案例。
失敗場景:接手的人拿「修正關卡只建一次」當效能基準,量到兩次會以為退步。
歸因:有證據的修復回歸。新寫的句子過度概括。

### n6 「實驗專案實跑待補」沒有回頭條件
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Issues/多模組專案只能設一條測試指令.md:57`(第 62 行同)
引句:「目前的依據只有假專案的單元測試;在三模組實驗專案上實跑這兩道(計劃的條款 S9)排在代碼審通過之後、推送之前,跑完才能改成已達成」
計劃〈實作紀錄〉另有「條款 S9(實驗專案實跑)還沒做」。Issue 與計劃都沒有 `REVISIT:` 行。計劃〈回退〉有一句 S9 排在代碼審通過之後,但那是順序說明,不是回頭條件。S9 只是 `[manual:]` 條款。照專案鐵則 4,「還沒有 X」要搬成獨立的回頭條件行。
失敗場景:代碼審通過、推送完成後沒有人被提醒補 S9,Issue 永遠停在「待補」。
歸因:有證據的修復回歸。「待補」是本輪新寫的說法。

### n7 計劃同步清單與 S8 預期列還寫「逐條標已達成或等後半」
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md:360`(第 210 行同)
引句:「程式已做、實驗專案實跑待補(合約測試閘、一般殺傷力驗證)」
第 360 行的 S8 列寫「Issue 的〈什麼條件算修好〉逐條標了已達成或等後半」。Issue 本輪新增第三種狀態「程式已做、實驗專案實跑待補」,這兩處沒補。
失敗場景:照 S8 逐項核對 Issue,會把第三種狀態當成沒做完同步。
歸因:有證據的修復回歸。

### n8 「不是假綠」在表內指令不帶 `{method}` 時不成立
severity: minor
blocking: 否
依據: repro: 假專案 `core` 有 `build.gradle.kts`、`core/sub` 只有 `sub.gradle.kts`,表只列 `core: "RUN core"`(不帶 `{method}`)。用同一份 `scripts/lumos` 載入並查共用查法:
```
None
([('core', 'RUN core', True)], None)
```
引句:「結果是建置工具回找不到測試而紅,不是假綠」
這句出現在計劃〈實務隱患〉、`Systems/test-profile-multiplatform.md` 第 133 行、`skills/lumos-project-notes/reference.md:557` 三處。
失敗場景:`sub` 的測試被歸給 `core`,用 `core` 的整套指令跑。結束碼 0 時合約測試閘判綠(整套跑,過濾探針放行),那支測試其實沒被跑到。表值不帶 `{method}` 是文件明說允許的。接手的人讀到「不是假綠」會放心不查。
歸因:有證據的修復回歸。這是本輪新寫的句子,無條件地說了不假綠。

---

## 六項查核結果

**1. 行為改動的說法有沒有全部跟上。** 搜了 docs 全部筆記與計劃、skills、README、README.en、`scripts/lumos` 的註解與 help。
- 這些詞沒有矛盾的舊說法:「不會提醒」「casefold」「正規化再去大小寫」「nfc」「讀不到資料夾」「零寬」「看不見」「歸到上層」「認不到」「S9」。
- 「不生效」只有計劃第 112 行過期(n2)。
- 快取相關說法過期:計劃第 120 行、`test-profile-multiplatform.md` 第 48 行(n3),修正關卡的講法過頭(n5)。
- 上限相關過期:計劃第 101 行(n4)。
- 「已達成」:S8 列與同步清單(n7)。
- `README.md` 與 `README.en.md` 本輪沒改,內容與現況一致。
- skills 參考檔與 `scripts/lumos` 的註解、help 沒有舊說法。
- 回頭條件:`when-status:Projects/Android多模組支援總路線_計劃=done` 只剩另外兩行(版型語料、同名測試問使用者),講的是另一件事,沒有遺留的同事件舊綁法。

**2. 文件對程式。** 我寫了小探針載入 `scripts/lumos` 實跑,八句以上都對上,沒有方向講反:
- `chmod` 0、0o300、0o400 三種權限的鍵,都講「讀不到資料夾」。
- 資料夾不存在、路徑中間是檔、300 字名字,都講「沒有 Gradle 建置檔」。
- 鍵含 U+200B,訊息與警告印成 `\u200b`。
- 鍵混了整數 `1`,訊息含「鍵要是字串」。
- 多平台設定且最上層 `test.module_cmds` 有表,印恰好一行「⚠ config 同時有 platforms 與 test.module_cmds——多平台模式下 test.module_cmds 不生效(…)」。表是空物件 `{}`、沒寫、或 `test` 是清單時都不印。這行跟計劃預期值表引的字串一致。
- 單平台寫法的 `test.module_cmds` 有測試案例守著。
- U+1E69 與 U+1E9B U+0323 兩個方向都找得到磁碟名,訊息不含「找不到同名」也不含「Unicode」那一句。
- NFD 的 café、中文名、一般 emoji 的處理與修前相同;含零寬連字的 emoji 會被印成 `\u200d`。
- 三百個同名模組的項數上限、「等 295 處」、紅的排最前,測試斷言與預期值表一致。殺傷力的三種錯誤說明都以「模組指令表:」開頭。
- `python3.14 scripts/test_lumos.py --serial -k module_cmd` 全數通過(238 passed,0 failed)。
- 驗收條款 S1 新增的兩句與程式一致。
- Unicode 16 全部碼位上,最外層那一次分解不改變結果,與依據來源那句相符。
- 唯一落差是 n8。

**3. 回頭條件。**
- 三行(`Systems/test-profile-multiplatform.md`、`Systems/guard-kill.md`、`Systems/棧別提問表態閘.md`)都綁 `[when-test:scripts/test_lumos.py::t_choice_kill_module_cmd]`,到期日 2027-01-31。
- 總路線計劃第 93 行有對應的一句,講明測試名固定、放測試總檔、換名要同次改三行。
- `lumos drift scan` 沒把這三行列成有問題,也沒列進「判不了」(那一節只有兩個不相干的節點)。
- 到期日合理,同時有按日期兜底的 REVISIT(計劃第 430 行)。
- 沒有別的回頭條件行還綁舊事件講同一件事。
- 剩餘問題是 n6(S9 沒有回頭條件)。

**4. 「還沒做」。** S9 見 n6。其餘新句子都有對應的回頭條件或決策出處:選擇點與人裁的空窗期有 REVISIT(三行),同名測試的用法問使用者那一條有 REVISIT。

**5. 計劃自身一致性。** 矛盾見 n2、n3、n4、n5、n7。S1 預期值列的理由欄已改成 Unicode 比對的新說法。〈做法〉第 86 行「整張表的三條」沒有補第四條(鍵要是字串),但〈實作紀錄〉已逐條記為「以程式為準」,不另報。

**6. lint(唯讀)。** 十篇被改的筆記都是「0 問題」:`Issues/多模組專案只能設一條測試指令`、`Projects/Android多模組支援總路線_計劃`、`Projects/多模組依模組選測試指令_計劃`、`Systems/bound-tests-gate`、`Systems/gradle模組認法`、`Systems/guard-kill`、`Systems/test-profile-multiplatform`、`Systems/代碼審修正關卡`、`Systems/棧別提問表態閘`、`Systems/規格閘`。`skills/lumos-project-notes/reference.md` 不是筆記節點,不跑 lint。`governance/anchor-baseline.json` 的 `scripts/test_lumos.py` 指紋與檔案實際 sha256 一致。

## 固定席逐條判定
沒附到。派工詞說明鏡頭計算超時,沒有固定席節點可判,略過。

## 三問
1. **原問題的修復效果有證據嗎?** 有。權限、鍵不是字串、零寬字元、多平台提醒、U+1E69 比對、項數上限、快取、錯誤說明開頭,我都實跑或讀程式確認行為成立,對應測試全綠。文件面的證據缺口在 n1 到 n8,主要是說法沒跟上,不是行為錯。
2. **修補處相鄰的說法是否仍成立?** 部分不成立,見 n2、n3、n4、n5、n7、n8。
3. **新發現的同一處,修前、修後各是什麼樣子?**
   - n1:修前表指紋 `ea97710bcc71` 與簽核相符;修後指紋 `2cec616c5789`、118 列,簽核停在 106 列。
   - n2:修前〈做法〉與〈不做〉都寫「不提醒」;修後只有〈做法〉那一句沒改。
   - n3:修前索引鍵是平台名、各呼叫端自己建一份,文件吻合;修後鍵是 (平台根, 平台名)、最外層共用,文件沒改。
   - n4:修前只有「各 80 個字」;修後同段新增「每段 480 個字」,舊句沒刪。
   - n5:修前文件寫「每個呼叫端各建一份」,講法準;修後新句子說「各只建一次」,講過頭。

總結:最高等級 major,共 8 條
