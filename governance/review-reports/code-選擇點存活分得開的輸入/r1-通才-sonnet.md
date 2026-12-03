severity: major

鎖檔 `…c79222604ba5….json.warming` 不存在,不用處理。我沒建臨時目錄,所以沒有東西要刪。我只讀了 `r1-pack-code.patch`,並用 importlib 載入 `scripts/lumos` 實跑重現 G1。notes、test 兩包我沒讀,所以測試覆蓋面不在我的判斷內。

## G1 判讀材料把已記的「第 4 層」和處置提示漏給盲判代理
severity: major
blocking: 是
file: `scripts/lumos` 的 `_choice_infect_line`(約 80469–80483 行)、`_choice_infect_obs`(同檔 `cmd=False` 那條路)、`_choice_layer_items_md`(約 83752 行)

失敗情境:
- `lumos choice-layer --template` 會把「判讀已待複核(pending)」或「用 `--redo` 指定」的存活行也列進材料。這些行已有 layer 事件。
- `_choice_layer_items_md` 呼叫 `_choice_infect_obs(sc, segs, xs, cmd=False)`,`_choice_infect_obs` 又把 `seg[0]`(已記的判讀狀態)當 `st` 傳進 `_choice_infect_line`。
- `_choice_infect_line` 在 `st["layer"] == 4` 時,會在觀測那一行尾端接上 `_CHOICE_INFECT_L4` 或 `_CHOICE_INFECT_L4_NONE`。
- 結果:交給「全新、只看材料」的判讀代理的文字裡,多了「放行前要寫得出為什麼沒有輸入能分開兩版」或「沒有觀測事實支持這個等價,只是判讀的意見」。這句話等於告訴代理上一次判成建議等價,而且是處置提示。
- 這違反 `_choice_layer_item_md` docstring 的「不含任何已記的層、處置提示或放行理由」,也違反 `_choice_infect_line` 自己寫的「cmd=False(判讀材料):材料只放事實、不含處置提示」。

重現(實跑輸出):
```
m._choice_infect_line({"new_sha":"a","tests_sha":"t","infect":"same"},"a","t","F.kt:3",{"layer":4,"pending":True},cmd=False)
→ '      觀測:這次跑的測試求值到了這個運算式,但沒有一次讓原版和壞版算出不同的值——可能缺分得開的輸入,也可能真的等價;觀測沒有反證等價,但測試也沒給過分得開的輸入;放行前要寫得出為什麼沒有輸入能分開兩版'
st=None 時同一個 ev 只印到「…也可能真的等價」為止。
```
建議改法:`cmd=False` 時一律不接 L4 那段。最簡單是 `_choice_infect_obs` 在 `cmd=False` 時對 `_choice_infect_line` 傳 `st=None`。L4 那句只留給 choice-points 與存活清單。

引句:「l4 = f";{_CHOICE_INFECT_L4.get(res, _CHOICE_INFECT_L4_NONE)}" if st is not None and st.get("layer") == 4 else ""」

## G2 觀測式整批套不上時,沒定案的存活被記成錯的原因
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_InfectPrep._apply`(約 30535–30560 行)、`_ChoiceKillRun._infect_run` 尾端

失敗情境:
- `comp.apply_compile(units, keep=True)` 因 `cap()` 回 None(時窗餘額不足)而回 `(None, {}, later)` 時,`ranges` 是空的。
- `live = [g for g in units if g in ranges]` 因此為空,`_apply` 直接 `return set()`,在看 `_compile_why(got)` 之前就離開。
- 不在 `later` 的觀測項因此沒有被 `put`。最後 `_infect_run` 的 setdefault 把它們記成「平台組沒進準備」。
- 實際原因是時間不夠。這兩個原因同屬「時間與環境」類,所以統計不歪,但事件上的 `infect_why` 與人看到的「沒有觀測(…)」是錯的。
- 同一個函式裡,檔讀不到的項目被歸進 `later`,記成「跟其他觀測重疊」,也不是真因。

建議改法:`_apply` 先用 `_compile_why(got)` 判 `got is None`,對所有還沒定案的 `units` 記「時間不夠」,再處理 `ranges` 為空的情形。

引句:「        live = [g for g in units if g in ranges]
        if not live:
            return set()」(原文是兩行縮排,取自 `_apply` 的 `live = [g for g in units if g in ranges]` 那一段)

## G3 `_infect_head_moved` 重做了現成的 `_git_head`
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_ChoiceKillRun._infect_head_moved`、`_git_head`(`scripts/lumos:22409`)

失敗情境(維護成本):
- 專案已有 `_git_head(repo_root)`,會處理 returncode 與 OSError。新碼自己開兩個 `subprocess.run(["git","rev-parse",…])`,而且沒看 returncode。
- `self.head` 在 choice-kill 路徑上已是完整提交編號,再 `rev-parse str(self.head)` 多開一個 git 程序,沒有收益。
- 之後有人改 `_git_head`(例如逾時或錯誤處理),這處不會跟著改。

建議改法:`return not (now := _git_head(self.rr)) or now != self.head`。測試若用 `"HEAD"` 當 `head`,再另外解析。

引句:「now = subprocess.run(["git", "-C", str(self.rr), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30).stdout.strip()」

## G4 觀測式在每次求值都做同步表寫入
severity: minor
blocking: 否
file: `scripts/lumos` 的 `_choice_infect_expr`(約 30346–30359 行)

失敗情境:
- 每次求值到那個運算式,都會 `Any()`、建一個區域函式,再呼叫兩次 `System.getProperties().putIfAbsent`(R 一次,D 判斷時一次)。`putIfAbsent` 是 `Hashtable` 的 synchronized 操作。
- 只有第一次的寫檔有意義,後面全是白做的功。若被觀測的運算式在測試內的緊迴圈裡(例如 10^6 次以上),測試會明顯變慢,可能撞到觀測時窗,最後記成「觀測那一次跑不乾淨」或「時間不夠」。
- 這個在本機和 CI 都沒有 Kotlin 編譯器,我沒有實測,所以只標 minor。

建議改法:用一個每鍵一次的快取(例如先查再寫),讓熱路徑只剩一次讀。

引句:「if (java.lang.System.getProperties().putIfAbsent(k, \"1\") == null) 」

## 對照紀錄(不是發現)
以下角度我查過,沒有找到具體失敗情境:
- **`_choice_node_info` 的 `b.find(ident["old"])`**:`_choice_identity` 保證 old 在整支檔恰好出現一次,所以不會對錯位置。
- **`_KillCompileCore.apply_compile(keep=True)`**:`stay` 只在編綠後才設,例外路徑仍走 `restore`,`release()` 也在 `_run` 的 `finally` 裡。
- **`_CHOICE_INFECT_WHY`**:程式裡實際輸出的每個原因字串,表裡都有對應的類。
- **`_kill_merge_pre` 抽出**:前置檢查順序、回傳的原因字串都沒變。
- **`_choice_boundary_hint`**:我跑了 `x > 100`、`$A >= $B`,輸出 `建議輸入:x = 100`,和手算一致。

最嚴重 severity:major;blocking 共 1 條
