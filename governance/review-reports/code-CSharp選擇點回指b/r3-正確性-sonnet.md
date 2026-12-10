severity: clean

這輪沒有找到 blocker、major 或 minor。修前是 beffb40f6,修後是 33024f98e,我用兩版各跑一次同一案例比對。作者端證據我只當待驗範圍。`scripts/test_lumos.py` 的測試被我用 `-k` 子集各跑過,另外我自己寫了探針腳本對修前、修後各跑一次。

## 三問的回答

### ① 原問題的修復效果

1. **G1(C# 跑法帶 `DOTNET_GCHeapHardLimit=100000000`)已修復。**
   - 修前使用者環境沒設時,子程序看到 `unset`;修後看到 `100000000`。
   - 我用真的 dotnet 9 驗了兩件事:十六進位 `100000000` 就是 4GB(一路配置 10MB 陣列,426 個之後丟 `OutOfMemoryException`);同一個上限下,一般 console 專案照常建置成功。
2. **G2(結果檔宣告不認得的編碼)已修復。**
   - 修前 `_choice_trx_read` 對 `encoding="foo"` 丟 `LookupError('unknown encoding: foo')`。
   - 修後回空結果;同資料夾另有正常檔時,正常那份照讀(1 份、1 筆)。
3. **G4(只看哪些語言那句)已修復。**
   - C# 生效日是 9999-12-31 時,修前 `.java` 那行說「只看 Kotlin、C#」,同時另一行說 C# 還沒生效,兩句互相矛盾;修後改成「只看 Kotlin,」。
4. **G3(Serilog 乾節點 CA-1 收窄)**:規則包行為我沒獨立在修前重跑。
   - 修後 `t_cs_choice_fix5_serilog_arid_narrow` 8 條都綠,含 `log.Write(stream)`、`writer.Write("x")`、`_logger.Write(name)` 不命中,`Log.ForContext<A>().Information("x")` 等三條命中。
   - 修前版本我沒對照,歸因未判定。
5. **G5**是說明字串,沒有行為。

### ② 修補處的正常、錯誤與相鄰路徑

- **G1,使用者已設值**:`C0000000` 在修前與修後都原樣傳到子程序。空字串值也照傳,沒被蓋。
- **G1,其餘環境變數**:`run_env` 只有 `_ChoiceCsRun.run` 一處使用(`scripts/lumos:29831`),沒有別條路徑繞過這個「已有就不蓋」的篩選。其他五個固定值照帶,`t_cs_choice_run_env` 的新斷言證明暖身、基準、壞法三種呼叫都吃到使用者的值。
- **G2,相鄰編碼**:`utf-16` 宣告但內容是 UTF-8、`encoding=""`、`iso-8859-1` 的結果,修前修後逐字相同。這個修補只動到一種輸入。
- **G4,相鄰情境**:C# 已生效(2020-01-01)或環境變數未設且今天尚未到生效日,修前修後文字一致。沒宣告 C# 平台的專案,修前修後也逐字相同。
- **時間比較**:新比較式和 `scripts/lumos:84390` 同一寫法(`_choice_lang_since(lang) <= _choice_today()`),本機日期語意跟既有行為一致,沒有新增時區差異。
- **測試改名**:`t_cs_choice_guard_same_lang` 改成 `..._judge` 後,`scripts/lumos`、圖譜筆記、`scripts/test_lumos.py` 都沒有舊名殘留。計劃 S5 綁的是新名。舊名只留在歷史帳(`docs/.canary-log.jsonl`、`docs/.governance-log.jsonl`),那是過去的紀錄,正常。
- **測試**:`-k fix5`(16 案例)、`-k guard_same_lang`(32)、`-k honest_layer`(13)都全綠。`-k cs_choice_run_env` 我在背景啟動,寫報告時還沒看到結果,所以不當證據。

### ③ 新發現的同一案例修前、修後結果

沒有新 finding,所以沒有這一欄。

## 正向主張的證據

| claim | input | expected | case_source | before | after | attribution |
|---|---|---|---|---|---|---|
| G1 預設帶上限 | 環境沒設,子程序印變數 | `GC=[100000000]` | r3-behavior-cases.md G1 | `GC=[unset]` | `GC=[100000000]` | 有證據的修復效果 |
| G1 使用者值優先 | `DOTNET_GCHeapHardLimit=C0000000` | `GC=[C0000000]` | 同上 | `GC=[C0000000]` | `GC=[C0000000]` | 修前就成立,修後維持(preserve) |
| G2 不丟例外 | `encoding="foo"` 的 trx,另有正常 trx | 不丟例外,正常那份照讀 | G2 | `LookupError`(兩種輸入都是) | 空結果 / `files=1, rows=[('C','M','Passed')]` | 有證據的修復效果 |
| G4 不矛盾 | 宣告 csharp+java 平台、C# 生效日 9999-12-31 | `.java` 那行只列 Kotlin | G4 | 「只看 Kotlin、C#」 | 「只看 Kotlin,」 | 有證據的修復效果 |
| G4 已生效維持 | C# 生效日 2020-01-01 | 「只看 Kotlin、C#」 | G4 preserve | 「只看 Kotlin、C#」 | 同 | 維持成立 |

## manifest 命中

四條都是誤報。四處的檔案 handle 都是 `with open(...)`:
- `scripts/lumos:28388`:`_kill_src_read` 的 `with open(path, "rb")`。
- `scripts/lumos:28399`:`_kill_src_write` 的 `with open(path, "wb")`。
- `scripts/lumos:31076`:還原路徑的 `with open(t, "wb")`。
- `scripts/lumos:83071`:`_choice_sg_rss` 的 `with open(f"/proc/{int(pid)}/statm")`。

## 圖譜鏡頭

- 尾端「這次新增的殘留」段寫「算不出來」。我只審修補差異(`scripts/lumos` 與 `scripts/test_lumos.py`),沒有翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,所以那一段**未判定**。
- 這次修補沒有碰 guard-kill、bound-tests-gate、lumos-cli-read、測試假綠形態等節點宣稱的行為或合約,對它們不影響。
  - 修補只改 `run_env` 一個變數、`_choice_trx_read` 的例外清單、`_unseen_choice_lines` 的語言標籤和測試名。
  - 沒有動 guard kill 的 rc 優先序和 `--json` 純度、search 的排除規則、re-inject、處置閘第五步。
- 對綁定測試的影響只有 S5 條款綁的測試改名,新名在計劃裡一致。
- 本輪沒附角色鏡頭卡,略過。

## 未驗範圍

- 使用者用的是 `COMPlus_GCHeapHardLimit`、`DOTNET_GCHeapHardLimitPercent`,或專案 runtimeconfig 的 `System.GC.HeapHardLimit` 時,`_CHOICE_RUN_ENV_USER_FIRST` 只比對變數全名,工具的 4GB 可能蓋過這些設定。
  - 我沒有跑出具體失敗,也沒有會翻紅的重現,所以不當 finding。
  - 這個疑慮歸類為未判定。
- 大型多專案方案在 4GB 上限下建置是否會被誤砍,我沒跑到。
- G3 的修前行為沒獨立驗過。

最高嚴重度:clean
