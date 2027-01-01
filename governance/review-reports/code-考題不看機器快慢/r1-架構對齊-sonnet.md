severity: major

## F1 新守衛只走 -k 小子集,四種改壞法全部照綠
severity: major
blocking: 是
引句:「r = _fan_run(runner, marks, "-k", "t_zzgc_")」

在複本上逐一改 `scripts/test_lumos.py`,再跑 `-k t_runner_settles_gc`:

| 改壞法 | 結果 |
|---|---|
| `gc.collect()` 改成 `gc.collect(0)` | rc 0,3 passed |
| `gc.freeze()` 後面加 `gc.disable()` | rc 0,3 passed |
| `_settle_gc()` 只在 `if _args.keyword:` 時呼叫 | rc 0,3 passed |
| `_settle_gc()` 只在 `if not _args.shard:` 時呼叫 | rc 0,3 passed |
| 對照:整個拿掉呼叫 | rc 1,紅 |
| 對照:collect 與 freeze 順序反過來 | rc 1,紅 |

- **切片那條最要緊。** 雲端跑全套走切片路徑,這個問題也是在線上全套紅的。切片時完全沒做,守衛看不出來。
- **`collect(0)` 會真的漏記憶體。** 假測試的垃圾是在 `gc.disable()` 下剛建的,一定還在最年輕的一代,只收最年輕代就夠了。我另做對照:先讓物件變老、再讓它變成垃圾,整份收會收掉;只收最年輕代再 freeze,之後怎麼收都還活著。
- **`gc.disable()` 那條正是筆記寫明否決的做法**(整支執行器關掉回收)。考題用手動 `gc.collect()` 判斷,所以看不出自動回收被關掉。

建議(我沒有實跑驗過):
- 同一個沙盒再用 `--shard 1/1` 跑一次。
- 造「老垃圾」:先留強參照,`gc.collect()` 一次,再放掉。
- 下一支開跑時檢查 `gc.isenabled()`。假測試本身要在結束前 `gc.enable()`,或改用上面的老垃圾做法,不再 `disable`。

## F2 記憶體風險沒附回頭看條件,量測結果也沒留紀錄
severity: minor
blocking: 否
引句:「代價:活過下一支開跑的物件之後變成循環垃圾就收不回來,要看記憶體」

- 這行在 file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:73`,承認了風險,但沒有獨立的 `REVISIT:` 行。專案鐵則 4 要求這種句子搬成一行回頭條件。同一批的 Issue 筆記有寫 REVISIT,這篇沒有。
- 同一行還寫「量過沒有變慢、記憶體尖峰沒有變高」。我在 `docs/` 與 `governance/` 搜 `gc.freeze`、`_settle_gc`、那兩句話,除了這行本身沒找到任何數字或驗證筆記。出處只寫「雲端同一組原版與新版對照」,而雲端試跑的結果照家規不能當放行證據。
- 建議:補上量到的秒數與尖峰值,加一行帶日期或事件的 `REVISIT:`。

## 逐問結論

**1. 位置與呼叫方式:一致。**
- `_settle_gc` 定義在 file: `scripts/test_lumos.py:597`,夾在 `_print_fetches`(:589)與 `_write_now_file`(:607)這些執行器輔助函式之間。
- 它在逐支迴圈裡呼叫(:1456),跟 `_write_now_file`(:1453)、`_fetch_count` 的用法相同。
- 新考題接在 `t_runner_now_file`(file: `scripts/lumos_tests/test_022_runner_default.py:1115`)之後,沿用 `_fan_box`(:1050)。

**2. 命名、錯誤處理、註解:一致。** 底線開頭命名、中文 docstring 附事故日期、`import gc` 放檔頭,都跟鄰近寫法一樣。`_settle_gc` 不包 try,也合理。

**3. 第二種做法:沒有構成問題。**
- 既有做法是逐支 `gc.disable()` 再還原:file: `scripts/lumos_tests/test_101_psrc_first.py:1316`、file: `scripts/lumos_tests/test_083_tq_guard.py:1927`。
- 新的是執行器層級,筆記講明兩者分工。
- 換時鐘用 `SimpleNamespace` 也有先例:file: `scripts/lumos_tests/test_cloud_run.py:872`、file: `scripts/lumos_tests/test_124_secret_scan.py:1562`。

**4. 回收排除的副作用:沒找到會讓既有考題永遠過或永遠紅的情況。**
- 靠回收或弱參照的考題(`test_047` 的清單快取)是在自己裡面建物件,實跑 8 passed。
- `tracemalloc` 類考題量的是開始之後的配置,沒發現受影響(只讀過,沒逐支跑)。
- `t_shared_build_startup` 9 passed、`t_psrc_inline_linear` 6 passed。
- 單一程序、切片、`-k` 都走同一個迴圈。切片子程序各自做;`_run_body_in_child` 開的子程序不跑 `main`,所以不做,維持原行為。fork 類考題我只讀過。
- 清理動作在逾時保護與耗時計時之外,耗時紀錄不含它。理論上清理時卡住的解構函式不受單支時限管,我沒有重現,不列發現。

**5. 新守衛:守不住**,見 F1。

**6. 釘時鐘:原本要抓的錯還抓得到。**
- `shoot` 這條路只用到 `time.monotonic` 與 `time.time_ns`,假時鐘兩個都有。
- 拿掉清零:紅(19 passed, 1 failed)。一律清零:紅。
- 把 `t0` 改到讀完內容後才取:照綠。原本用真時鐘的寫法在快機器上一樣抓不到,不算退步。

**7. 筆記與程式:行為描述對得上。**
- 兩篇 `lumos lint` 都是 0 問題。
- Issue 筆記說「等結果已改成主執行緒不碰那種鎖,送出仍在主執行緒」,跟 `governance/eval/route-benchmark/reviewer.py` 的 `panel` 一致。「送出那一瞬間會卡住」筆記自己標明是推論,我沒有重現。
- 缺口只有 F2。

## 實際跑過的指令

在自己的複本(`git clone --shared`)裡跑,Python 3.14.6,沒帶任何 `LUMOS_SKIP_*`:

- `python3.14 scripts/test_lumos.py -k <名>`:

| 名稱 | 結果 |
|---|---|
| `t_runner_settles_gc` | 3 passed |
| `t_cmdpush_idle_cost` | 20 passed |
| `t_psrc_inline_linear` | 6 passed |
| `t_nodehome_optional_test_cache` | 8 passed |
| `t_shared_build_startup` | 9 passed |
| `t_wall_clock` | 65 passed |
| `t_tsplit_keys` | 5 passed |
| `t_tsplit_no_undefined` | 33 passed |

- **沒跑完:`-k t_runner_` 整組。** 它在排隊與執行中撞到背景指令 30 分鐘上限被停掉,沒有結果。其中只有新考題另外單獨跑過。
- 兩支自寫的改壞腳本(執行器六種、`_changedfiles.py` 三種),以及一支老垃圾對照腳本。
- `lumos lint` 兩篇、`lumos search "停止訊號 鎖"`、`grep`、`sed`、`git log`、`git status`。

我的暫存資料夾已照指定那一行刪掉,沒有留下自己的程序。原 repo 沒有改動,`git status` 只有原本就未追蹤的 `governance/review-reports/code-考題不看機器快慢/`。
