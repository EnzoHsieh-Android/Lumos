severity: major

## b1 S3 的逾時與編譯錯誤兩組測不出「記號有清掉」
severity: major
blocking: 是 這兩組的預期值在記號沒清掉時也照樣成立,條款宣稱的事測不出來
- spec 段落:預期值表 S3 列;驗收條款 S3
引句:「逾時與編譯錯誤行兩組:M2/b 不跑(同一處壞法已停),再下一處壞法 M3 的第一次不帶 `--no-build`」
- 具體輸入與照字面會怎樣:
  - 逾時與編譯錯誤行這兩種結果,現有程式本來就會讓同一處壞法停下(`_CHOICE_STOP_ON` 含 `compile_error`、`timed_out_weak`),所以 M2/b 不會跑。
  - 預期值改看 M3 的第一次不帶旗標。但 M3 的壞版全文跟 M2 不同,記號(路徑加全文)本來就對不上。
  - 實作者即使忘了在逾時或編譯錯誤時清記號,這兩組照樣綠。條款寫的是「下一次同一份壞版不應帶」,這兩組裡根本沒有「下一次同一份壞版」。
  - 能測的只剩「不寫結果檔」與「零筆」兩組(M2/b 會繼續跑)。
  - 要測這兩組,得造兩個壞版全文相同、group 不同的配方(例如 M2 與 M2'),讓 M2'/b 接在逾時或編譯錯誤的 M2/a 之後。設計沒寫這個造法。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:97520`(`_CHOICE_STOP_ON`)
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35288`(`_KillHooks.flush` 以 `compile_error` 鍵把整組停下)

## b2 記號沒排除「上一次壞法寫檔就沒錯開」,後一支會沿用到舊建置、判成強證據的存活
severity: major
blocking: 是 照字面做會把「該殺掉」判成強證據的存活,S9 的測法也抓不到
- spec 段落:範圍 1 記號成立的四件;範圍 2 的 `mt_ok`
引句:「那一次是壞法那一次(不是基準、不是暖身)。」
- 具體輸入與照字面會怎樣:
  - 記號只看四件:是壞法那次、沒逾時、有結果且有執行、沒編譯錯誤行。沒有「那一次自己的 `mt_ok` 為真」這一件。
  - 假設 M2/a 寫完壞版後,`_kill_after_write` 重試四次都回 False(檔案系統時間太粗)。dotnet 可能沒重編,M2/a 跑的是舊建置,判存活並記弱證據。
  - 這時 M2/a 仍有結果,記號照設。
  - M2/b 重寫同樣的壞版,這次寫檔錯開成功,`mt_ok` 為真。`mt_ok` 只看這一次寫檔與 `unsure` 集合,所以 `--no-build` 照插,沿用的是沒含壞版的舊建置。
  - 結果 M2/b 判成強證據的存活。不沿用時 M2/b 會重編而可能殺掉。這正是設計自稱要防的錯。
  - S9 的測法是「讓寫檔後修改時間錯開那一步回報沒錯開」,若是整個 `_kill_after_write` 一律回 False,M2/b 自己的 `mt_ok` 也是假,漏掉「上一次的 `mt_ok`」這一件時照樣綠。要測得出來,得只讓 M2/a 那一次回 False、M2/b 回 True。預期值表沒有這一列。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34304`(`_kill_after_write` 回 False 時沒把檔記進 `unsure`)
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35095`(`if mt_ok:` 之後才 `discard`)

## b3 沿用失敗後的重跑沒講停下與時限怎麼處理
severity: minor
blocking: 否 只會拖延停下或多開一次幾秒的呼叫,不影響判定對錯
- spec 段落:範圍 3 第三點
引句:「重跑那一次的逾時上限用同一支算法重算(`_choice_cs_mut_timeout`,剩下的總時限會比較少)」
- 具體輸入與照字面會怎樣:
  - 重跑發生在壞版仍寫在檔上的時候,現有 `_choice_cs_stop_check` 的註解明說只能在「檔案這時沒有被改著」時丟 `_KillHalt`,所以這裡沒法照用。
  - 設計沒講沿用那一次進行中被要求停下時,要不要擋掉重跑。照字面實作會再多等一個完整的逾時上限(不低於 `LUMOS_KILL_TIMEOUT_FLOOR`)才停。
  - 剩下時限為 0 或負數時,`cap` 會給 1 秒,仍會多開一次 dotnet 才被截斷後記成「時限到」。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34693`(`_choice_cs_mut_timeout`)
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34702`(`_choice_cs_stop_check`)

## b4 「恰好一處 dotnet test」的邊界與插入位置沒講死,S5 也沒列邊界輸入
severity: minor
blocking: 否 判錯的方向多半是少省,但不同實作者會做出不同行為
- spec 段落:範圍 2 第四件
引句:「展開後的指令裡恰好一處 `dotnet test`(整詞,前後界照開跑前檢查的寫法,`dotnet` 與 `test` 之間只隔空白)」
- 具體輸入與照字面會怎樣:我用 `_CHOICE_CS_OPT_L` 與 `_CHOICE_CS_OPT_R` 實測。
  - `dotnet test` 算 1 處。
  - `dotnet  test`(兩個空白)與 `dotnet\ttest` 用字面 `dotnet test` 比對算 0 處,用 `\s+` 或 `[ \t]+` 算 1 處。「只隔空白」沒說單一空白還是任意空白。
  - `mydotnet test`、`dotnet test-foo`、`dotnet testx`、`dotnet.exe test` 都算 0 處。
  - `/usr/bin/dotnet test`、`"dotnet test"`、`dotnet test;` 都算 1 處。
  - `--filter "Name~dotnet test"` 裡的那處因前界排除 `~` 而不算,整條仍算 1 處。`"Name=a|dotnet test"` 則算 2 處。
  - 插入點只寫「`dotnet test` 後面」,沒寫死是緊接 `test` 還是指令尾端。
  - S5 只列四組(無 `{method}`、包裝腳本、兩處、環境變數),沒有上面這些輸入。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:34782`

## b5 S8 在結構上不可能紅;S5、S8、S9 共用同一支測試名
severity: minor
blocking: 否 只影響回歸測試的鑑別力
- spec 段落:驗收條款 S5、S8、S9
引句:「[S8] 當平台沒開選擇點的 C# 跑法(Kotlin 的 Gradle 指令),每一次測試指令應跟改之前逐字相同」
- 具體輸入與照字面會怎樣:
  - Kotlin 的 Gradle 指令本來就沒有 `dotnet test`,而且記號住在 `_ChoiceCsRun` 上,`cr is None` 時不可能插旗標,所以 S8 只會當回歸護欄。
  - 「改之前的清單」測試得自己寫成字面期望值,設計沒說。
  - 更貼近的回歸是 `choice_run=False` 的 C# 一般破壞測試,S8 沒列。
  - S5(四組輸入)、S8、S9 三件獨立的事共用 `t_cs_choice_reuse_build_off_cases`,其中一件壞了得看斷言訊息才分得出。
- 佐證:file: `/Users/enzo/harness/lumos-cs-build-once/scripts/test_lumos.py:185608`(`_csr_gk` 的 `choice_run=False` 路徑)

## 已查過、無發現
- S1 的呼叫順序成立:基準會清記號,M1/a、M1/b、M2/a 各自不沿用,只有 M2/b 沿用。壞法清單的順序是逐壞法再逐測試,跟 `_csr_recipes(groups=(1,2), tests=(a,b))` 一致。
- `LUMOS_SKIP_CHOICE_CS_REUSE` 取「不是 `1`」與既有的 `LUMOS_SKIP_CHOICE_MERGE` 寫法一致(空字串、`0`、`true`、` 1` 都等於開著),沒有歧義。
- 假 dotnet 要新增的行為(記上一次建置版本、帶 `--no-build` 時只看存下來那份、不寫結果檔、睡到逾時、印編譯錯誤行)都做得出來,但得改假 dotnet 本身:現在 `notrx`、`sleep`、`rc`、`out` 都以壞法編號為鍵、與旗標無關,要讓行為隨旗標變,假 dotnet 得多傳一個環境變數或參數。
- 逾時的測法可行:設環境變數 `LUMOS_KILL_TIMEOUT_FLOOR` 壓低下限。
- S9 的借法可行:現有測試已用 `m._kill_after_write = lambda path, state: False` 替換(`test_lumos.py:111220` 一帶、`166662` 一帶)。
- 「交給判定函式的指令不含 `--no-build`」要從外面看,只能用 `patch=` 換掉 `_choice_cs_judge` 當 spy。設計沒寫,但現有 `_csr_gk` 的 `patch` 參數辦得到。
- 各組(平台加模組資料夾)雖然共用同一棵隔離工作樹,但依序跑完一組才換下一組,沒有交錯,所以「每組各一份記號」不會因別組的建置被污染。
- `{method}` 展開後名稱含 `dotnet test` 字樣(含空白)被 `_test_name_ok` 擋掉,不可能發生。
