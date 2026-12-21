severity: minor

整合本身我沒找到會擋錯、放錯或弄丟任一邊內容的地方。下面五條都是小問題，全部不擋合併。

### F1 `profile` 寫成清單時，另外三條路照樣當掉
severity: minor
blocking: 否
引句:「TypeError、RecursionError:設定檔形狀壞掉(同 _platform_declares);這裡丟例外會連放行都做不了」
依據: repro: 在合併後與主線兩個版本各建一個純 Kotlin 暫存專案，`.lumos/config.json` 寫 `{"platforms":{"api":{"profile":["kotlin-junit"]}}}`，逐一叫六個選擇點入口
```
(合併後 64f5bbd30 與主線 71ccd726 輸出相同)
列出選擇點   BOOM TypeError  [... _choice_guard, _platform_test_index, load_platforms]
推送前判定   BOOM TypeError  [... _choice_push_scan, _choice_requirement_langs, load_platforms]
存活判讀材料 BOOM TypeError  [... _choice_guard, _platform_test_index, load_platforms]
放行 / 跑壞法的指令 / 人裁指定選擇點  OK
```
歸因:有證據的原有漏查（主線 71ccd726 一樣當掉，不是這次整合造成的）
1. 輸入是上面那種壞設定。
2. 走到 `_choice_guard`，它只接 `ValueError` 與 `OSError`（`scripts/lumos:102535`）。推送前判定走另一條路，同樣沒接。
3. 結果是這三個入口丟出 Python 堆疊。這次的修正只救了放行那條路，並讓它跟主線一致。

### F2 放行遇到壞設定時，改成不出聲地記「讀不到」
severity: minor
blocking: 否
引句:「except (_ChoiceNoTool, _ChoiceUnverifiable, _KtSitUnverifiable, ValueError, TypeError, RecursionError, OSError,」
依據: repro: 同 F1 的清單設定，叫放行入口（我叫的是內部入口 `_choice_waive_target`，沒跑完整的 `lint-waive` 指令）
```
plat-list 放行 OK ('waive', 'choice:app/src/main/java/x/Vm.kt:129463e4c9879abd', ...) | err:
```
歸因:有證據的整合造成（合併前會丟堆疊；現在照樣放行，錯誤輸出是空的）
1. 使用者的設定檔寫壞了，然後放行一行。
2. 例外被 `_situation_rule_point_seg` 接住，原因只放進回傳值的 `why`。
3. 放行端只把它換成工具標記「讀不到」，原因沒印出來。照程式讀，只有人標「等價」時才多一行提醒，那一行也不含原因。
4. 「讀不到也照樣放行」是計劃寫明的行為，所以只記 minor。缺的是沒告訴使用者設定檔壞了。
5. 這個接法也會把同一段裡寫錯型別的程式臭蟲一起吞成「讀不到」。這一點我是讀程式判斷的，沒做重現。

### F3 `Assert.Collection` 有驗筆數，仍被提醒「沒有確認值」
severity: minor
blocking: 否
引句:「"presence_only": _tg_cs_presence_only, "const_stmt": _tg_cs_const_stmt」
依據: repro: 暫存專案裡新增一支 C# 測試，用 `_tg_analyze` 再過 `_tg_split_hints`
```
'var r=F(); Assert.Collection(r, i => Assert.NotNull(i));' block= [] hint= ['tq/presence-only']
```
歸因:有證據的原有漏查（判讀函式是主線寫的，整合時才接上電）
1. 上面那支測試只有一個檢查器，`Assert.Collection` 因此要求集合剛好一個元素。
2. 外層的 `Collection` 沒被算成一句斷言，只剩裡面的 `NotNull`。
3. 於是印出「每一句斷言都只檢查有值」。這只是提醒，不擋推送。

### F4 打開了 C# 提醒，「抓不到」清單卻沒有 C# 認哪些寫法
severity: minor
blocking: 否
引句:「Kotlin/Java:tq/presence-only 只看新寫的測試(改動前沒有這支)」
依據: file: `scripts/lumos:72818`
歸因:有證據的整合造成（主線原本有一句「C# 這次不報」；整合刪掉它，沒補上 C# 版的限制）
1. C# 使用者寫 `Assert.True(r != null)` 或 `r.Should().NotBeNullOrEmpty()`。
2. 照 `_tg_cs_presence_only` 的名單，這兩種不算有值斷言，不會提醒。這是讀程式判斷的，這兩個輸入我沒實跑。
3. 清單裡唯一那句 presence-only 限制標的是 Kotlin/Java，測試品質標準同步的也是這一份。C# 使用者查不到認哪些寫法。

### F5 計劃的範圍段落還寫「Kotlin/Java 只提醒」
severity: minor
blocking: 否
引句:「新寫的測試只檢查有值(Kotlin/Java 只提醒)」
依據: file: `docs/lumos-toolchain-knowledge/Projects/決定分類與等價證據與有值斷言_計劃.md:126`
歸因:有證據的整合造成（同一篇的第 18、19 點與 S11 改成兩種語言一致，這裡沒跟著改）
1. 同一篇的第 123、126 行仍只提 Kotlin/Java。
2. 沒脈絡的人讀到會以為 C# 不是只提醒。
3. 實際的程式和手冊都是對的，所以只是措辭。

### 驗過的主張與實跑證據
- **兩邊加的行沒有弄丟**：我用程式比了 `scripts/lumos`、`test_lumos.py`、三份技能文件與 test-guard 筆記。
  - 少掉的行都是刻意合併或改寫的句子。
  - 指令索引那一列被縮短，少了「每類先挑一題」，意思大致還在。
  - 兩支程式沒有新出現的重複字典鍵或重複定義。
- **C# 提醒通道實跑**（只寫 `Assert.NotNull` 的新測試）：
  - `test-guard` 回 0，另列「只提醒、不擋」。
  - `lint-new --json` 的 `guard_hints` 有一筆。
  - 再加一條 `Assert.Equal(x, x)` 就擋下，只算 1 條，提醒照印。
  - 放行檔是壞的 JSON、又只有提醒時，照樣通過。
- **結束前掛鉤看不到這條提醒**：它走工作樹模式，那條路不跑作弊比對。這是讀程式確認的，沒實跑掛鉤。
- **C# 判讀**：
  - 空測試報「沒斷言」。
  - 只有 `Verify`、有 `Assert.Equal` 的不提醒。
  - `[Theory]` 只寫 `NotNull` 的會提醒。
  - 既有測試只改本體不提醒。
  - 1999 句斷言約 0.2 秒。
- **未決的計數**：每個存活只落一類，待複核的先被分出去。我把 `undecided` 那一段拿掉，`t_choice_draft_skips` 就翻紅。
- **整合修改有測試守著**：
  - 把 C# 那格換回永遠回否，`t_tq_guard_cs2_presence_only` 紅 3 條。
  - 把 `.cs` 從提醒副檔名拿掉，`t_tq_guard_presence_only_hint` 紅 1 條。
- **測試期望沒有放水**：回傳 7 欄改 9 欄仍是精確比對；假 JSON 只多一個欄位；S11 改成比對規則加檔名，比原本嚴。
- **子集測試全過**：

| 關鍵字 | 通過／失敗 |
|---|---|
| `t_cs_choice_fix_config_bad_shapes` | 31 / 0 |
| `t_tq_guard` | 933 / 0 |
| `t_choice_draft` | 72 / 0 |
| `t_stop_lint` | 79 / 0 |
| `t_choice_waive` | 20 / 0 |
| `t_cs_choice_mixed`（背景時限中斷後單獨重跑） | 24 / 0 |

- **圖譜固定席與合約**：
  - 這次改動落在提醒通道、草擬分類、放行時的工具標記。
  - `guard kill` 的兩條合約、合約測試閘、重注入保留、搜尋排除作廢節點、處置閘第五步，改到的程式段都沒碰它們。
  - 「假綠」那條合約：上面的反向改壞顯示新行為有測試守著。
  - 這些節點的合約測試我沒有逐支跑。
- **殘留與判測不到的問答**：
  - 我比了 `71ccd726..64f5bbd30`、`6c7c5c23..64f5bbd30`、`71ccd726..HEAD` 三段。
  - 殘留索引沒有差異，治理帳沒有新增 `residual-ask` 列。
  - 所以沒有要逐條回答的殘留，也沒有「換編號重問」或「第二代理是否同一個」可判。

### 沒驗的範圍
- 沒跑全套測試，沒做推送前掛鉤的實際推送。
- 沒重審功能本身，也沒讀前幾輪的席報告。
- 兩份指令參考與代碼審手冊只看差異，沒逐句對程式。

我的臨時目錄已照指定的那一行指令刪掉。被中斷的那次測試可能在系統暫存區留了 `gctl-*` 目錄，那不在我的目錄裡，我沒有動。

model-actual: claude-sonnet-5-6
總結:最高等級 minor。
