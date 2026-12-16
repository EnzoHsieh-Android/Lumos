severity: major

整合席第 6 輪(整合-sonnet)。我照手冊範例在臨時 repo 實跑,把五處修補逐一拿修前修後比對,也對測試改壞做了變異。程式與 `spec-origin` 輸出大致跟文件對得上,但有一個真缺口:守 S7 與 S2 的測試沒綁到那兩條條款。

## 發現

### F1 沒有標註的測試怎麼認(S7)與 GFM 分隔列(S2),是寫在只綁 S1 的測試裡;把它們改壞,S7、S2 綁的測試照綠
severity: major
blocking: yes
引句:「[test:t_spec_origin_quotes] [test:t_spec_origin_ai_names] [test:t_spec_origin_plan_wording]」
依據: repro: 在 `git clone --shared` 出來的修後版(0f047f29f)把 `_so_unmarked_test` 開頭加一行 `return False`,再分別跑 S7 綁的三支測試與 `plan_wording`

```
mutation: _so_unmarked_test -> return False
t_spec_origin_unchecked_files  6 passed, 0 failed     (S7 綁定)
t_spec_origin_unknown_asserts  4 passed, 0 failed     (S7 綁定)
t_spec_origin_print_cap        3 passed, 0 failed     (S7 綁定)
t_spec_origin_plan_wording    18 passed, 2 failed     (只綁 S1)

mutation: _SO_SEP_RE = r":?-{3,}:?"   (GFM 單減號分隔列不再認)
t_spec_origin_claims_human    16 passed, 0 failed     (S2 綁定)
t_spec_origin_table_gaps      11 passed, 0 failed     (S2 綁定)
t_spec_origin_plan_wording    18 passed, 2 failed     (只綁 S1)
```

- 計劃 S1 只綁 `plan_wording`。這支測試的 docstring 寫 `[S1][S2][S7]`,裡面也有 `S7 繼承 Kotest/Spek/JUnit 3…列成沒查` 和 `S2 分隔列` 的檢查。
- S7 的條款是「有測試檔沒查到就逐檔列出原因」,綁的是 `unchecked_files`、`unknown_asserts`、`print_cap`。這三支都沒有覆蓋沒標註的 Kotest、Spek、JUnit 3 與自訂基底。`_so_unmarked_test` 整支失效,這三支一支都不紅。
- S2 的 GFM 分隔列規則同理,S2 綁的兩支不紅。
- 第 5 輪的「改壞照綠」修法是「全部綁到對應條款」。`t_spec_origin_plan_wording` 只綁了 S1,漏掉 S2、S7 這兩個它實際在守的條款。
- 同樣的錯位還有幾處:`call_shapes` 標 S15(平行檢查 S11)但只綁 S5,`hard_stop` 有 S5 檢查但只綁 S8,`rc_zero_stays_zero` 有 S16 檢查但只綁 S12,`screen_details` 標 S7/S9/S12 但只綁 S9。我沒逐一造改壞,所以只算同族線索,沒另外立條。
- 修法:S7 補綁 `plan_wording`;S2 補綁 `plan_wording`。
- 歸因:有證據的原有漏查(S7 部分)。
  - 修前 d1a7d3562 的 S7 只綁 `unchecked_files`。我把修前的 `if t is None or _SO_KOTEST_RE.search(t):` 改成 `if t is None or False:`,結果 `unchecked_files` 6/0、`unknown_asserts` 4/0、`print_cap` 3/0 全綠,只有 `plan_wording` 12 passed, 1 failed。
  - 修後只是把同一個缺口擴大(多認了 Spek 與 JUnit 3)。
- S2 的分隔列部分:歸因未判定,我沒拿修前版跑。

### F2 `_so_unmarked_test` 的「檔名以 Test、Spec 結尾」那個結尾錨點拿掉,測試照綠
severity: minor
blocking: no
引句:「檔名以 `Test`、`Spec`(可加 s)結尾而且程式裡有斷言字樣」
依據: repro: 在修後版把 `_SO_TEST_STEM_RE` 的 `(?:Test|Spec)s?$` 改成 `(?:Test|Spec)s?`,跑 `-k spec_origin_plan_wording`

```
mutated _SO_TEST_STEM_RE (no $):  plan_wording 20 passed, 0 failed   # 應該有一支紅
in-proc: _so_unmarked_test("src/TestUtils.kt", "fun assertCap(x: Int) { assertEquals(4242, x) }")
  real    False
  mutated True       # 名字只是以 Test 開頭、有斷言字樣的一般程式被誤列成「像測試」
```

- 測試的「一般程式不列」那組反例是 `Latest.kt`、`Speck.kt`、`Helper.kt`、`BulkSpec.kt`、`VipSpec.cs`。
- `Speck.kt` 本來是想守結尾錨點,但它內容 `class Speck : SpekLike(4242)` 沒有斷言字樣,不論有沒有 `$` 都不列。
- 結果是結尾錨點沒有任何案例在守。後果只是多列一個「沒查」,所以只算 minor。
- 歸因:有證據的修復回歸。`$` 與 `(?:Test|Spec)s?` 是第 5 輪修補新寫的;修前是 `_SO_KOTEST_RE`,沒有這個判斷。

## 其餘檢查(沒有發現)

- **範例:** 手冊兩個節與舉證表原樣照抄進臨時 repo,輸出跟手冊一致。S1 人說的並附引句;S2「50 筆」因條款 S2 沒另寫舉證列而是 AI 補的,手冊有講這點;S3 原本就這樣。
- **`--answer`:** 寫回 Q2 的格式、「照這樣」會讓那個值之後算人說的、題號不在清單、`[S1]` 字樣、來源像 AI、原話不到 2 字都照計劃擋下並回 2。
- **回傳碼與判門:** 原話含「退款」時判門從風險低變成風險高,指令有印提醒。這是計劃與手冊明寫的行為,不算違反「只提示」。`spec-origin`、`spec-trace` 自己都沒寫治理帳,`docs/.governance-log.jsonl` 是 `spec-gate` 原本就會寫的。
- **文件對程式:** 計劃與筆記提到的函式都存在,36 支 `t_spec_origin_` 都綁到條款(沒有懸空)。指令數 111 對得上,`INDEX.md` 4491 字,低於 4500 上限。
- **公開性:** 材料裡沒有真實專案名稱、路徑、信箱或程式片段。`EnzoHsieh-Android` 是既有 diff 的上下文,不是新增。
- **測試穩定性:** 新夾具用固定日期,沒有靠今天日期或跨午夜的。

## 三問

1. **原本的問題修好了嗎?** 五處都修好了,是拿修前 `old_lumos` 對修後比對的:
   - ① `class OldTest : TestCase()` 修前 False、修後 True。
   - ② `<!-- - [Q1] 使用者 -->` 與多行沒日期的註解掉原話,修前不講、修後講;`YYYY` 格式說明兩版都不講。
   - ③ `Does.Contain("Is.Valid7736 Has.Items7737")` 修前值變成空白 `("   ")`,修後保留。
   - ④ 加進去的 `NotContainInOrder`、`ContainInConsecutiveOrder`、`NotContainInConsecutiveOrder` 三個名字,拿掉任一個測試都紅。
   - ⑤ 鬧鐘在收尾時響,修後結果不丟(測試印 `9 True`)。
   - 對這幾處我另做了 13 道變異:`_SO_TEST_STEM_RE` 去掉 `s?`、`_SO_ASSERTISH_RE` 去掉 `verify` 或 `expect`、`_SO_TEST_BASE_RE` 去掉 `Spek` 或去掉全名那一段、`_SO_QUOTE_HID_RE` 去掉 `YYYY` 守衛、`_so_cs_no_constraint` 還原成舊寫法、`_SO_CS_ARGC` 少一個名字(兩次)、`live[0]=False` 拿掉、`_SO_ASSERTISH_RE` 改查未去註解與字串的原文、`_SO_TEST_STEM_RE` 去掉 `$`、`_SO_SEP_RE` 要三個減號。
   - 結果:前 11 道、加上 `_SO_ASSERTISH_RE` 改查原文、`_SO_TEST_STEM_RE` 去掉 `$`、`_SO_SEP_RE` 要三個減號,共 12 道,`-k` 測試都有紅(`_SO_TEST_STEM_RE` 去掉 `$` 這道例外)。
   - 例外只有 `_SO_TEST_STEM_RE` 去掉 `$`(F2)。
   - 另外 `_so_unmarked_test` 整支還原與 `_SO_SEP_RE` 兩道,綁定的測試不紅(F1)。
2. **修補處的正常、錯誤與相鄰路徑還成立嗎?** 成立。
   - `-k spec_origin` 全跑完:367 passed, 0 failed。
   - `spec-gate` 與 `spec-trace` 在有無兩節時回傳碼跟修前相同(`--no-run` 的 spec-gate rc=1、spec-trace rc=0,新舊一致)。
   - `_spec_gate_front` 只有 `cmd_spec_gate` 呼叫,不會進推送前掛鉤。
3. **新發現的同一案例,修前修後各是什麼結果?**
   - F1 的 S7 部分:修前改壞同一個判斷,S7 唯一綁的測試照綠,所以是原有漏查;修後缺口一樣在,被擴大。
   - F1 的 S2 部分:未判定。
   - F2:修前沒有這個判斷,屬修復回歸。

## 固定席

- `lumos-cli-read.md`、`pitfalls-code-loop.md`、`loop-convergence-recording.md`:不受影響。新程式只加 `_so_` 開頭的函式與 `cmd_spec_origin`,搜尋、處置閘與收斂紀錄那一套沒動。
- `guard-kill.md`:不受影響。我沒動 guard kill 的 rc 與 `--json`,新指令沒用到。
- `bound-tests-gate.md`:有關。F1 就是 `t_spec_origin_` 的綁定缺口,可能被 `guard kill` 與 bound-tests 問到。
- `lumos-cli-lifecycle.md`:不受影響。
- `測試假綠形態.md`:有關。F1 與 F2 都是「改壞照綠」,屬於測試守不住的那一型。
- `design-loop.md`:輕微影響。`--answer` 改計劃後要重凍,手冊與指令都有提醒。

最高等級:major。
