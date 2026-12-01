severity: major

## 範圍與固定席

我逐條對過〈範圍〉〈預期值表〉,並讀完 `_sc_judge`、`_range_start_sha`、`_dispatch_seat_elems`、`_seat_check_pick`、`_seat_check_names`、`_seat_check_materials`、`_tg_config_range_skip`。seat-check 的挑席與材料合併、小改動閘的裁判檔豁免、空樹起點、lint-waive 的 `--diff` 都照字面做,表上各列我沒找到不同結果。

固定席(只對照這次碰到的節點):
- **design-loop、bound-tests-gate**:不影響。這次沒動處置閘與綁測試的判定。seat-check 恆 rc0,挑不到席或輸入壞才 rc2,觀測性質沒變。
- **guard-kill、lumos-cli-lifecycle**:不影響。
- **測試假綠形態、lumos-cli-read**:不影響。
- **pitfalls-code-loop**:不影響,只在新增告警閘前面多濾一次原封不動的工具副本。

## Findings

C1
severity: major
blocking: 是
file: `scripts/lumos:23041` 一帶的 `_roster_dispatch_entries`,與新抽的 `_dispatch_seat_elems`。

`loop status --roster` 改用共用形狀函式後,舊判法會跳過的派工快照,現在被當成一席無名席。

失敗場景:派工單是扁平物件,有 `seat`、沒有 `auditor`、也沒有 `seats` 陣列。
- 舊程式:`"auditor" in obj` 不成立,印「壞掉或格式不對,跳過不算」,`skipped` 加 1。
- 新程式:`_dispatch_seat_elems` 把「其他物件整份算一席」,roster 取不到 `auditor`,得到 `None` 進 unknown 桶。

後果:
- `skipped` 不再計數。
- 實派席數多算一席。
- 印出「看不出 None 是哪一家」,並回報 `unknown` 異常。
- 異常進 `roster-alerts.log`。

範圍:本 repo 卷證有 15 份這種派工單(12 份有 `seat`、3 份只有 `materials`,例如 `code-carrier-quote-preflight/r1-dispatch-correctness.json`)。

計劃只寫了「seats 優先於頂層 auditor」,沒有決定把這種扁平單算成一席。扁平單算一席是 seat-check 的語意,roster 取名只認 `auditor`,兩邊用同一個切法造成這個副作用。

沒有測試釘這個行為:我在 `d1c054db0` 跑 `-k roster`,75 支全綠。

最小重現(舊版 `a6074273` 與新版比較):
```
mkdir ld; echo '{"round":"r1","seat":"x","materials":["a"]}' > ld/r1-dispatch.json
python3.14 -c '…_roster_dispatch_entries(Path("ld"),"r1")'
# 舊版:([], 1),並印「提醒…跳過不算」
# 新版:([None], 0)
```
引句:「        if isinstance(obj, dict) and "auditor" in obj:」
引句:「    if isinstance(obj, dict):
        return [obj], None」

建議改法:roster 在扁平物件沒有 `auditor` 時照舊跳過,或在 `_roster_dispatch_entries` 裡對「非 seats、非陣列、無 `auditor` 的物件」維持舊判法。

C2
severity: minor
blocking: 否
file: `scripts/test_lumos.py` 的 `t_tq_config_sdk_not_skip`(宣稱守「從 `@Config(` 往後找」)。

測試抓不到判斷方向被改壞。我把 `_TG_CONFIG_RANGE_RE.search(line, m.end())` 改成 `.search(line)`(整行找),`-k tq_config_sdk` 仍是 13 passed、0 failed。

具體後果:`val minSdk = 30; @Config(sdk = [34])` 這種 `minSdk` 在 `@Config(` 之前的行,會被誤報成跳過。我在新版直接呼叫確認,現在回 False,改壞後會回 True。

測試裡唯一的 `val minSdk = 30` 案例因為整行沒有 `@Config(`,第一步就退出,驗不到順序。補一條「`minSdk = ` 在 `@Config(` 前面」的案例即可。

引句:「    return bool(m and _TG_CONFIG_RANGE_RE.search(line, m.end()))」

C3
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_range` 呼叫端,即 `_choice_waive_target`。

lint-waive 在主線上沒帶 `--diff` 的第二條提示,傳進去的 `rerun` 整段字串接在「…;{rerun} 指定要看的範圍」前面,讀起來變成「帶 --diff <A..B> 重跑:lumos lint-waive choice:<檔>:<行> --diff <A..B> --note … 指定要看的範圍」,尾巴語句不通。

只影響措辭,要看的是「算不出起點」那條路。預期值表只釘主線那條提示,所以測試不會紅。

引句:「rerun="帶 --diff <A..B> 重跑:lumos lint-waive choice:<檔>:<行> --diff <A..B> --note …"」

## 對照過、沒找到問題的點
- `_sc_judge`:起點有那支檔就不豁免、起點是空樹時全部豁免、換掉或刪掉的 hook 照點名,這幾條都對上表。
- `_small_change_check` 只在改動裡有工具檔名時才算工具副本清單:行為與總是計算相同,只是省時間。
- seat-check 的名字比對是完全相等,沒有後綴比對。
- 「挑不到」只在有席列了材料時 rc2。
- `--seat` 對上零席或多席 rc2。
- 兩層材料路徑解析與「有一份讀不到就不判出界」都符合〈範圍〉。
- 舊放行檔、舊派工單、舊越界帳被新程式讀,不會出錯:`diff` 欄是選填。
- 不可逆沒有新增,帳仍是追加。

最嚴重 severity:major;blocking 共 1 條

我的臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/正確性-sonnet` 已用字面絕對路徑刪除。
