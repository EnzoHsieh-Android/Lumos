severity: minor

整份文件包最高只到 minor。我跑了 `-k t_test_signal`(26 筆)、`-k t_kt_catalog`(320 筆)、`-k t_kotlin_test_templates`(251 筆)、`-k t_csharp_t5`(14 筆),全綠。型錄統計數字 540、43、233、203、184、433、539 跟測試一致。門檻 20、總次數 2000、預設 1000 次各處寫的一致。我另用 dotnet 9 做了一個小實驗,結果在 d2。

## d1 Kotlin 範本小節改名後,兩處引用沒跟著改(壞引用)
severity: minor
blocking: 否
依據: file: `skills/kotlin-idioms/test-templates.md:2764`
- C# 範本 T5 開頭寫「Kotlin 的同一件事在它的 T4〈好寫法:並行請求每筆回應都要歸類〉」。
- `reference.md` 的併發測試那條寫「範本:kotlin-idioms `test-templates.md` T4〈好寫法:並行請求每筆回應都要歸類〉」。
- Kotlin 範本實際的小節標題已改成 `### 測試:並行請求每筆回應都要歸類`(檔案第 2764 行)。
- 專案裡 `好寫法:並行請求` 這個標題只剩這兩處引用,沒有任何對應的標題。照這兩句去找的人找不到。
- 範本檔頭寫明「〈好寫法〉〈壞寫法〉是被測程式」,所以這個舊名字還會讓人以為要找被測程式。
- `t_test_signal_docs_wired` 只檢查 Kotlin 範本有沒有新標題,沒檢查這兩處引用。所以測試是綠的,但引用是壞的。

引句:「Kotlin 的同一件事在它的 T4〈好寫法:並行請求每筆回應都要歸類〉」

## d2 C# T5 說「全部排好才放行」,實際上放行時一個請求都還沒到閘前
severity: minor
blocking: 否
依據: repro: 在 net9.0 主控台專案,照範本寫法建 20 個 `Task.Run(async () => { await gate.Task; … })`,接著立刻 `gate.SetResult()`,連跑 3 次,每次都印 `reached gate when released: 0/20`。
```
reached gate when released: 0/20
reached gate when released: 0/20
reached gate when released: 0/20
```
- 範本程式碼的註解寫「同步起跑:全部排好才一起放行」。使用前提也寫「全部排好才 `SetResult()` 一起放行」。
- `Task.Run` 立刻回傳,`SetResult()` 沒有等任何請求到閘前。所以這個閘不是同步起跑,請求還是由執行緒池陸續啟動。
- `reference.md` 也把它當成「同步起跑」的 C# 寫法。
- 影響有限:我把假實作換成無鎖、讀寫之間只有一次 `await Task.Yield()`(沒有 `Delay(1)`)。跑 300 次,有 297 次抓到超賣,所以範本的紅綠宣稱沒被推翻。
- 要修的是說明文字,別宣稱「同時起跑」。要真同步,得讓每個請求先遞增計數、全部到齊才放行。

引句:「gate.SetResult();                    // 同步起跑:全部排好才一起放行」

## d3 計劃預期值表引用的字串,範本裡已經沒有
severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:128821`
- 計劃預期值表 S11 那列寫「T5 拿掉 `Assert.Equal(0, unexplained` 那一句」。
- 範本實際的斷言是 `Assert.Equal(Array.Empty<string>(), kinds.Where(k => k.StartsWith("歸不了類")).ToArray())`,測試用的 `_T5_UNEXPLAINED` 也是這一句。
- 計劃範圍第 7 項提到「實作時改名」,但這一列沒跟著改。照表對範本找不到這個字串。

引句:「| S11 | T5 拿掉 `Assert.Equal(0, unexplained` 那一句 | 形狀檢查點名歸不了類 | 〈範圍〉第 6 項 |」

## d4 計劃寫的 C02 次數區間,跟驗證紀錄、範本實測對不上
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Verification/2026-12-20_測試訊號三條補強CSharp實跑.md:19`
- 計劃〈用詞〉寫 C02「換算成 2000 筆每種約 1000 到 1435 次」。
- 驗證紀錄與範本表實測的是 969–1062、他有我無 1353–1401、兩邊完全一樣 1621–1642。上限 1435 低於實測的 1642,下限 1000 也高於 969。
- 這只是過期的模擬數字,每類都遠高於門檻 20,不影響門檻判斷。

引句:「同法模擬,換算成 2000 筆每種約 1000 到 1435 次(拿掉下面那一種不影響其他種的次數)」

## d5 標準的 Kotest 範例,斷言本身永遠不會紅
severity: minor
blocking: 否
依據: rule: Projects/測試訊號三條補強_計劃#S13,以及 `commands/03-寫回圖譜.md`〈實作測試品質〉第 2 條「預期結果要獨立」
- 範例裡的 `assertEquals(posts.size - (ops.size - posts.size), ops.sumOf { if (it is Post) 1 else -1 })`,兩邊代數上恆等:`2p − n` 對 `p − (n − p)`。
- 這一句沒有獨立判準,等於範例自己示範了 03 要禁的「自己跟自己比」。
- 照抄的 AI 會在覆蓋統計旁邊放一條永遠綠的屬性。
- 另外 `Post`、`Reverse`、`opsArb` 都沒有定義,也沒有 import。
- 覆蓋統計那段本身(`collect` 加 `withCoverageCounts`)沒問題,Kotest 5.9.1 與 6.3.0 都實跑過。

引句:「assertEquals(posts.size - (ops.size - posts.size), ops.sumOf { if (it is Post) 1 else -1 })」

## d6 csharp規則包的 responsibility 沒提 T5
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:7`
- 這篇是 `skills/csharp-idioms/test-templates.md` 的家。
- responsibility 逐一列了 T1、T2、T3、T4,diff 沒補 T5。同一份 diff 在這篇加了 WHY 與 `verified_by`,所以責任範圍描述比實際內容少一個範本。
- diff 只把 `updated` 改成 2026-12-20,responsibility 沒動。

引句:「updated: 2026-12-20」

## 圖譜鏡頭(LUMOS-IMPACT / LUMOS-EVIDENCE)
- 證據包 `r1-evidence.json` 的 `items` 是空的。四個來源是:lint 有檢查、pitfalls 有檢查(0 筆)、pitfalls-stack 有檢查(0 題)、secret-scan 沒檢查(off)。沒有逐筆證據可判讀。
- 派工沒附固定席節點,也沒有「圖譜沒有釘到節點」那一段,所以沒有逐條必答的節點。
- 我自己對照了這份 diff 動到的筆記:
  - `Systems/test-guard` 新增的 WHY 與 REVISIT,跟計劃範圍第 1、8 項和標準的「抓不到」一致。`[when-status:Projects/CSharp測試比對_計劃=done]` 指到存在的計劃檔。
  - `Systems/test-quality-cli` 的 WHY(門檻 20、總次數明寫、逐筆歸類)跟計劃一致。
  - `Systems/kotlin規則包` 只多了 `verified_by`,型錄 TEST-43 與統計數字測試有守。
  - `Systems/csharp規則包` 的問題是 responsibility 沒更新(d6),WHY 跟計劃一致。
  - 這份 diff 不會破壞這些節點宣稱的行為或合約。
- 計劃 `lint` 0 問題。

整份最高等級:minor
