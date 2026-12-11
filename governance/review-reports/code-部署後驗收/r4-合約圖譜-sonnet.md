severity: major

### G1 單引號保護變數的判斷,測試只守得住「-c」,守不住「-lc」「-ec」這類黏在一起的選項
severity: major
blocking: 是
引句:「程式整個是單引號包的變數(裡面的殼層會展開)」
file: `scripts/test_lumos.py:188451`(`t_deploy_hook_indirect_exe_is_unknown`),對應實作 `scripts/hooks/claude/deploy-verify-hook.py:_shell_code_unknown`
1. 輸入:`bash -lc '$CMD'; kubectl rollout status deploy/x`,或 `bash -ec '$CMD'; …`。S31 ⑥ 與 S39 條款都把 `bash -lc` 當常見寫法。
2. 走到的那一段:`is_code = is_code or (short and a[0] == "-" and "c" in a[1:])`。這行決定單引號變數要不要當程式看。
3. 壞在哪:把這行改成 `is_code or (short and a == "-c")`,只認單獨的 `-c`,`t_deploy_hook_indirect_exe_is_unknown` 仍是 70 passed, 0 failed。新增的單引號案例只用單獨的 `-c`。`-ceo pipefail "$DEPLOY"` 那條走的是 `"$" in code` 的另一條路,碰不到 `is_code`。
重現:
- 在臨時目錄把 `is_code or (short and a[0] == "-" and "c" in a[1:])` 換成 `is_code or (short and a == "-c")`。
- 執行 `python3.14 scripts/test_lumos.py -k t_deploy_hook_indirect_exe`,輸出 `70 passed, 0 failed`。
- 用同一個壞版本直接分類 `bash -lc '$CMD'`,得到 `[None, None]`。原版得到 `['unknown', None]`。
歸因:有證據的原有漏查(這一輪新加的案例沒覆蓋黏選項的寫法)。修前(`ee42076`):`bash -lc '$CMD'` 與 `bash -c '$CMD'` 都是 `[None, None]`。修後:`bash -lc '$CMD'` 與 `bash -c '$CMD'` 都是 `['unknown', None]`。修後的行為正確,缺的是測試。

### G2 密碼值遇到「雙引號沒閉合、中間夾著跳脫引號」時完全沒遮,S37 新條款說有遮
severity: minor
blocking: 否
引句:「引號沒閉合(斷詞失敗、記未定)的指令原文:密碼旗標後面到結尾都遮掉」
file: `scripts/test_lumos.py:188463`,對應實作 `scripts/hooks/claude/deploy-verify-hook.py:_SECRET_FLAGS`
1. 輸入:`helm upgrade w ./c --password "p\" secretpw`。
2. 走到的那一段:`_redact` 的正規式。三個雙引號分支都對不上,所以整個旗標都不被替換。
3. 壞在哪:S37 新增文字寫「引號沒閉合時一直到結尾的字,都算在值裡一起遮」。這個輸入實測的結果是 `--password "p\" secretpw`,整串原樣進待驗收檔。新測試只試了單引號沒閉合,以及雙引號沒閉合但沒有跳脫。這是畸形指令,Bash 本身也不會執行它。
重現:`h._redact('helm upgrade w ./c --password "p\\" secretpw')` 回傳原字串,沒有 `***`。
歸因:有證據的原有漏查。修前:輸出 `--password *** secretpw`,後半段 `secretpw` 照樣外洩。修後:`p` 與 `secretpw` 都沒遮。兩版都漏,漏法不同。

### 其他測試守不守得住(改壞後跑 `-k` 子集的結果)
所有改壞都改在臨時目錄的複本,沒動 repo。
- 測試會翻紅的改壞(共 16 處):
  - `t_deploy_stop_receipt_scope_and_listed_names`:
    - 驗收指令一律帶 `--workload`:紅 2 條。
    - 去掉 `_whole` 的「部署到全部 namespace」判斷:紅 1 條。
    - 去掉 `_whole` 的「有一筆沒記到名字」判斷:紅 3 條。
  - `t_deploy_hook_indirect_exe_is_unknown`:
    - 選項跳過不認帶值的 `-o`:紅 4 條。
    - eval 只看第一個參數:紅 1 條。
    - 去掉 echo 印字的判斷:紅 3 條。
    - 去掉 `-s`:紅 1 條。
    - 旗標變數後接只讀子指令也記未定:紅 2 條。
    - 單引號變數的判斷整個停用:紅 2 條。
  - `t_deploy_hook_redacts_secret_values`:
    - 去掉反斜線分支:紅 1 條。
    - 去掉沒閉合分支:紅 1 條。
    - 雙引號內不認跳脫:紅 1 條。
  - `t_deploy_hook_big_inputs_stay_in_budget`:
    - namespace 上限改成 50 萬:新加的四萬 namespace 案例逾時而紅。
    - 上限的 `>` 改成 `>=`:紅 2 條。
    - 少接 SIGHUP:紅 2 條。
    - 少接 SIGINT:紅 2 條。
    - 離開碼改 1:紅 4 條。
- 測試照綠的改壞:只有 G1 那一處。
- 一個計時問題:`took<8` 這條在我同時開 12 個測試程序的負載下變成 11.6 到 12 秒,多處改壞的輸出裡都出現這條紅。這是環境負載造成,不是改壞造成。單獨跑沒量到。
- 舊斷言沒被削弱:`big_inputs` 測試把原本單一個 SIGTERM 區塊改成三訊號迴圈,並把 `proc.returncode is not None` 加嚴成 `== 0`。其他三支只新增案例。
- 假 kubectl 與假管理介面:這一輪改的測試只動到鉤子,用到的是 kustomize 洪水與子程序情境,形狀沒有失真。

### 筆記與程式對照
- 計劃條款綁定的測試名在測試總檔都找得到,且測的是那條條款:S32 的 `t_deploy_hook_manifest_edges`(`deploy/-x deploy/ok` 只留 ok、`-n -bad` 記未定)、S33、S37、S38、S39。
- 預期值表 S39 ⑧、⑩、⑪、⑬ 在測試裡都有對應案例。
- S38 的「超過 50 個」對得上 `len(nss) > _NS_MAX`,也有剛好 50 個的案例。
- S33 的 `_whole` 被收工比對與產生驗收指令兩處呼叫,跟守檔筆記 PITFALL 的「問同一支判斷函式」一致。
- 守檔筆記新增的五條摘要行,必有鍵都齊:WHY 有 `[出處:]` `[因:]`,PITFALL 有 `[出處:]` `[根因:]` 和 `[test:]`。
- 筆記沒有語意對不上的地方,只有 S37 一句文字略大於程式的實際行為,見 G2。

### 圖譜固定席逐條
固定席節點對應整個分支範圍。這次修補只動鉤子、測試總檔與兩篇筆記,沒動 `scripts/lumos` 與 `merge-claude-settings.py`。
- `lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`design-loop`、`lumos-cli-lifecycle`、`測試假綠形態`、`pitfalls-code-loop`、`hook逾時預算`:不影響。各節點宣稱的合約(search 濾網、guard kill 的結束碼與 JSON、綁定測試真跑、處置閘、re-inject 保留、前置斷言、固定席與預算)所在的程式,這份修補都沒碰。
- `測試假綠形態` 的「前置斷言證明現場成立」:這一輪新增的 SIGHUP、SIGINT 案例有 `pid` 存在的前置檢查(`pid and not alive`),符合。
- 這次新增的殘留算不出來,我沒有材料可答。

### 三問
1. 原問題的修復效果:H1 是修好了。把 `_verify_cmds` 與 `_whole` 各自改壞,新案例 V、B 都翻紅。H2、H3、H4 的主要分支也有案例翻紅。例外是 G1 的黏選項寫法,以及 G2 的跳脫加沒閉合。證據是上面各改壞的紅綠。
2. 修補處的正常、錯誤與相鄰路徑:
   - 每筆都有名字時仍帶 `--workload`(案例 W 守住)。
   - 清單有列工作負載的 namespace 路徑沒改。
   - `-c` 單獨出現的單引號變數仍判未定。
   - 黏選項的單引號變數在修前與修後都沒有案例。修後的實際行為正確。
3. 新發現同一案例的修前與修後:
   - G1 的 `bash -lc '$CMD'`:修前 `[None, None]`,修後 `['unknown', None]`。
   - G2 的 `--password "p\" secretpw`:修前遮掉 `p\"`、外洩 `secretpw`,修後完全不遮。
   - 比較條件:同一個輸入、同一支 `_redact` 或 `_classify`,載入的是 `ee42076` 與 `8ab72c29` 的檔案。

最高等級是 major:有一處合理的改壞(只認單獨的 `-c`)讓測試照綠,但修後的行為本身正確。
