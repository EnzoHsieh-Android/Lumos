severity: clean

## 五問

1. **開關的讀取位置**:放法站得住,是既有的一種。`LUMOS_KILL_TIMEOUT_FLOOR` 也在執行核心 `cmd_guard_kill` 裡直接讀(`/Users/enzo/harness/lumos-cs-build-once/scripts/lumos:35003`)。`LUMOS_SKIP_CHOICE_MERGE` 和 `LUMOS_SKIP_CHOICE_INFECT` 是在 `cmd_choice_kill` 讀,並有 `--no-merge`、`--no-infect` 旗標(`:102250`、`:102252`)。這個開關在建物件那一行(`:35112`)讀、當 `reuse=` 傳入,寫法和上述兩者同樣是「只認 `1`、其他值與沒設一樣」。作者的理由成立:直接呼叫執行核心的路徑要能被開關關掉,加旗標要動位置參數鏈。沒有引入新的讀取層。
2. **`run_mut` 回七格、`mut_timeout` 放物件屬性**:是既有的一種。`_ChoiceCsRun` 本來就用 `warm`、`info[cmd]` 這類物件屬性,把現場跨呼叫帶給迴圈。`run` 也已經回五格,`run_mut` 只是在後面多加兩格,沒有另開一套回傳形狀。`mut_timeout` 與 `warm` 同類(上一次量到的值放在物件上)。
3. **`_CHOICE_CS_TEST_VERB_RE` 與 `_choice_cs_no_build_cmd`**:用 `.pattern` 接字串是專案既有寫法(例如 `:24545`、`:24546` 的 `_LENS_EVIDENCE_ID_RE.pattern`)。我搜過 `scripts/lumos`,沒有已經存在、能回傳 `dotnet test` 位置或次數的函式被重寫:`_DOTNET_CMD_RE` 只判有沒有叫到 dotnet(`:34222`)。後界只收空白、tab、結尾,是作者寫明的取捨(判錯只會少省),所以不用 `_CHOICE_CS_OPT_R`。`--no-build` 抽成常數 `_CHOICE_CS_NO_BUILD`,讓開跑前檢查和插旗標共用,沒有重複字面。
4. **迴圈裡的 `m_halt = False` 與 `m_timeout = cr.mut_timeout`**:一致。非 C# 路徑本來就在分支內給 `m_timeout, m_cut, m_res` 初值;`m_halt` 放在分支之前統一初始化,C# 路徑再由 `run_mut` 的回傳覆蓋。`m_cut`、`m_res` 在 C# 路徑也改成由回傳填入,沒有第二種初值寫法。
5. **測試輔助**:是同一種寫法,沒有重造輔助或第二支假 dotnet。
   - `_csrb_repo`、`_csrb_recipes`、`_csrb_gk` 都是薄包裝,底下呼叫既有的 `_csr_repo`、`_csr_recipes`、`_csr_gk`,只加預設值(例如清掉 `LUMOS_SKIP_CHOICE_CS_REUSE`、打開 `CSR_BUILD_STATE`)。
   - `_CsrBox` 與 `_csr_ck` 直接沿用。
   - 假 dotnet 沒另寫第二支:`_CSR_RUNNER` 與 `_CSR_DOTNET` 只多了 `CSR_BUILD_STATE` 這個要另外打開的開關,沒打開時行為跟原本一樣。

最近一次修補(測試各拆兩支)我逐段讀過,沒有帶進新問題:
- `t_cs_choice_reuse_build_not_after_bad_run` 拆掉後不再用 `m`、`types`、`b2`,三者都已一併移除,沒有留下用不到的變數。
- `t_cs_choice_reuse_build_not_after_no_result` 自己做了準備:`_load_lumos_inproc()`、`import types`、`rec`、`floor`、`roots`、`boxes`,以及 `_csrb_repo()` 建的 repo。它的清理放在 `finally`,對照組留在 bad_run 那支。
- `t_cs_choice_reuse_build_off_cases` 與 `t_cs_choice_reuse_build_off_env` 各有 `rec`、`roots`、`boxes` 和各自的 `finally` 清理。off_env 自己建 repo,三組環境變數對照與 `=1` 的對照組都在,沒有漏掉也沒有重複斷言。
- 四支函式說明和內容對得上,互相指向的名稱正確。

## 圖譜鏡頭
派工詞尾端沒有固定席節點,這一項不適用。

我只讀了凍結 patch、修補差異,以及 `scripts/lumos`、`scripts/test_lumos.py` 的相關函式,沒有建臨時目錄,也沒有執行任何測試。
