severity: minor

### F1 C# 有值斷言漏掉多種官方寫法,跟 Kotlin/Java 認的範圍不一致
severity: minor
blocking: 否
引句:「"presence_only": _tg_cs_presence_only, "const_stmt": _tg_cs_const_stmt,」
依據: repro: `python3.14 -I probe.py`(用 `_tg_cs_functions`、`_tg_cs_statement_spans`、`_tg_cs_presence_only` 餵合併後版本,共 43 案;探針在我的臨時目錄,已刪)
```
DIFF xunit True(!= null)                 實得=False  切句=['Assert.True(r != null)']
DIFF xunit True(is not null)             實得=False  切句=['Assert.True(r is not null)']
DIFF xunit False(IsNullOrEmpty)          實得=False  切句=['Assert.False(string.IsNullOrEmpty(r))']
DIFF nunit That Not.Null.And.Not.Empty   實得=False  切句=['Assert.That(r, Is.Not.Null.And.Not.Empty)']
DIFF mstest IsTrue != null               實得=False  切句=['Assert.IsTrue(r != null)']
DIFF mstest AreAllNotNull                實得=False  切句=['Assert.AreAllNotNull(r)']
DIFF FA NotBeNullOrEmpty                 實得=False  切句=['r.Should().NotBeNullOrEmpty()']
DIFF FA NotBeNullOrWhiteSpace            實得=False  切句=['r.Should().NotBeNullOrWhiteSpace()']
DIFF FA HaveValue                        實得=False  切句=['n.Should().HaveValue()']
DIFF Shouldly NotBeNullOrEmpty           實得=False  切句=['r.ShouldNotBeNullOrEmpty()']
```
歸因:有證據的原有漏查,由這次整合啟用。主線 71ccd7263 的 `_TG_CS_PRESENT_*` 三個集合跟合併後相同,但語言表那格是 `lambda f, spans: False`;合併前 6c7c5c23e 沒有這三個集合;合併後 64f5bbd3(`scripts/lumos:71129-71131`)才真的在用。

1. **輸入**:新寫的 C# 測試,斷言全是上面任一種寫法。
2. **走到哪**:`_tg_cs_presence_only` 照固定名單比對,名單外就回 False。
3. **壞在哪**:不出 `tq/presence-only` 提醒。同樣意思的 Kotlin/Java `assertTrue(x != null)`、`isNotBlank()` 會提醒,跟「兩種語言一致」的裁定不符。只漏提醒,不影響擋放。
4. **沒判錯的部分**:`NotNull`、`NotEmpty`、`IsNotNull`、`IsNotEmpty`、`Is.Not.Null`、`NotBeNull`、`ShouldNotBeNull` 這些主要寫法都判對。

來源:https://docs.nunit.org/articles/nunit/writing-tests/constraints/AndConstraint.html (原文例:`Assert.That(value, Is.Not.Null.And.GreaterThan(9));`)
來源:https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-mstest-writing-tests-assertions (列有 `Assert.AreAllNotNull`)
來源:https://awesomeassertions.org/strings/ (原文例:`theString.Should().NotBeNullOrWhiteSpace();`)
來源:https://docs.shouldly.org/llms-full.txt (遷移段列 `ShouldNotBeNullOrEmpty`)

### F2 「抓不到」清單拿掉 C# 那句後,沒有任何一句講 C# 有值提醒認哪些寫法
severity: minor
blocking: 否
引句:「C#:新寫的測試只有有值斷言(NotNull、NotBeNull 這類)這次不報,等跟 Kotlin/Java 共用的提醒通道進主線再開」
依據: file: `scripts/lumos:72818`
歸因:有證據的整合造成。主線 71ccd7263 有上面這句 C# 限制;合併後刪掉,新加的認列清單句開頭是「Kotlin/Java:」,C# 開頭的句子裡含「有值」或「presence」的是 0 句(實跑計數)。

1. **輸入**:使用者看 `lumos test-guard` 輸出最後的限制清單,或測試品質標準的「抓不到」。
2. **走到哪**:`_TG_LIMITS` 與同步的那一段文字。
3. **壞在哪**:讀者無從知道 C# 只認哪幾個名字,F1 那些寫法會被當成「有檢查到」。同一份標準的「抓什麼」C# 段逐項列規則,也沒列有值這條。

來源:https://learn.microsoft.com/dotnet/fundamentals/code-analysis/overview (成熟分析器逐條規則各有說明頁,講判什麼)

### F3 提醒帳只記「N 支」,之後無法照計劃的條件判斷提示是否該撤或該改
severity: minor
blocking: 否
引句:「留一筆 `guard-hint` 帳(回頭條件數這個)」
依據: file: `scripts/lumos:56172`
歸因:記帳格式是有證據的原有漏查(合併前 6c7c5c23e 已是 `"%d 支"`);C# 併進同一個計數、而 C# 計劃的撤除條件接不上,是整合造成。

1. **輸入**:一次推送有 3 支只檢查有值的測試,`.kt` 與 `.cs` 混合。
2. **走到哪**:事件只有 `("guard-hint", "3 支")`,加上帳本自帶的提交編號,沒有檔名、行號、語言、範圍起點。
3. **壞在哪(抽樣)**:撤除條件要「抽 10 筆一半以上是刻意寫法」,帳上抽不出是哪 10 支。
4. **壞在哪(C#)**:C# 計劃的撤除條件數的是 C# 檔的 `lint-waive` 放行筆數。提醒「不需要也不接受放行」,所以這條對 C# 的有值規則永遠不會觸發,共用帳又分不出語言。
5. **跟成熟工具比缺的**:
   - ESLint 有 `--max-warnings`,提示超過門檻就失敗;另有壓制清單,讓舊的不吵、只報新的(我們「只看新寫的」等同後者)。
   - detekt、Roslyn 可由專案逐條調嚴重度或關掉;我們沒有逐條開關。
   - 計劃只寫何時撤,沒寫何時升成擋。

來源:https://eslint.org/docs/latest/use/command-line-interface (原文:「This option allows you to specify a warning threshold, which can be used to force ESLint to exit with an error status」)
來源:https://detekt.dev/docs/introduction/configurations (`failOnSeverity`)
來源:https://learn.microsoft.com/visualstudio/code-quality/use-roslyn-analyzers

### F4 設定檔壞掉時放行照過,但不講降級原因
severity: minor
blocking: 否
引句:「TypeError、RecursionError:設定檔形狀壞掉(同 _platform_declares);這裡丟例外會連放行都做不了」
依據: repro: 用測試檔的 `_ckl_setup` 建專案,把設定改成 `"test_profile": ["kotlin-junit"]`,跑 `lumos lint-waive choice:<檔>:<行> --note "不是需求:…" --diff main..HEAD`
```
合併前 6c7c5c23e:rc 1,TypeError: cannot use 'list' as a dict key (unhashable type: 'list')
合併後 64f5bbd3 :rc 0,stderr 空
  ✓ lint-waive: 指紋 choice:app/src/main/java/x/Vm.kt:… 已放行(…)
  (沒有任何一行提到設定檔或判讀狀態)
放行檔 tool_mark: ['讀不到']
```
歸因:「降級不講原因」是原有漏查(治理帳讀不了時本來就只記「讀不到」);這次多接的兩個例外讓設定檔壞掉也走這條。

1. **輸入**:`profile` 寫成清單。
2. **走到哪**:`_situation_rule_point_seg` 把原因寫進 `out["why"]`,放行路徑的 `_choice_layer_tool_mark` 只回「讀不到」,原因丟掉。
3. **壞在哪**:理由標「不是需求」或「不適用」時畫面完全沒提示。標「等價」時只印「工具的標記是讀不到」,仍不講是設定檔的問題,使用者不會去修。同一份 `why` 在 `situation-rule` 那條路有印出來。
4. **方向本身沒問題**:只是記附註,降級讓主指令照跑比當掉好。缺的是一行提醒。

來源:https://clig.dev/ (原文:「Catch errors and rewrite them for humans.」「If you change state, tell the user.」;該頁沒有直接規定「退回預設時必須告知」)

## 查過沒問題的部分
- **兩種語言都走提醒通道**:`_TG_HINT_EXTS` 含 `.cs`,`_TG_WHY` 只剩一筆 `tq/presence-only`。
- **相關測試全綠**:
  - `-k t_tq_guard_presence`:65 過
  - `-k t_tq_guard_cs2_presence`:12 過
  - `-k t_tq_guard_cs2_r1_presence`:7 過
  - `-k t_tq_guard_cli_contract`:101 過
- **xUnit 回傳值寫法**:`var v = Assert.NotNull(r);` 單獨時列;後面接 `Assert.Equal` 就不列。只有值型別的 `NotNull` 多載回傳值,參考型別那個回 `void`(https://raw.githubusercontent.com/xunit/assert.xunit/main/NullAsserts.cs )。
- **不該列的都沒列**:`Is.Not.Null.And.EqualTo`、`.And.Property`、Shouldly 鏈後接 `ShouldBe`、NSubstitute `Received`、Verify 快照。
- **自寫輔助**:`Assert.NotNull(r); AssertOrder(r);` 會被提醒。清單已寫「輔助方法不算斷言」,只是提醒,不另列。
- **例外接法有測試守著**:在臨時副本拿掉 `TypeError` 與 `RecursionError`,`t_cs_choice_fix_config_bad_shapes` 翻紅 1 條。`-k t_choice_waive_tool_mark` 與 `-k situation_rule_point` 不翻紅。

## 沒驗的範圍
- (c) 草擬分流與 (e) 測試期望改動,不在指定的三題內。
- 只單獨拿掉 `RecursionError` 是否有測試翻紅。
- AwesomeAssertions 只查了字串那一頁;Shouldly 的空白字串變體沒查到官方出處,沒列入。
- 沒跑全套,也沒用真的 .NET 專案編譯這些寫法。

model-actual: claude-sonnet-5-6
總結:最高等級 minor。
