severity: minor

### F1 插入後自驗只有「上層」被測試守住,條款指紋與綁定測試那兩項改壞照綠
severity: minor
blocking: 否
引句:「new, cid, why = lie(lambda d: {**d, "S2": "S3"})」
file: `scripts/lumos`(`_situation_rule_insert_sub` 內 `def sig`)與 `scripts/test_lumos.py`(`t_situation_rule_insert_sub_clause`)
失敗場景:`sig()` 宣稱守三樣東西:`_clause_sha`、`refs`、上層。測試只把上層算結果換成假的,沒有案例讓真的插入改到既有條款的指紋或 refs。
重現:在工作樹把 `return {r["id"]: (_clause_sha(ls[r["line"] - 1]), tuple(r.get("refs") or []), ps.get(r["id"]))` 改成 `return {r["id"]: (ps.get(r["id"]),)`,跑 `-k t_situation_rule_insert_sub_clause`,輸出 `20 passed, 0 failed`。
歸因:未判定。r1 時是否已有這個缺口,我沒在修前版本重跑。

### F2 父條款候選排序鍵改成字串排序,測試照綠
severity: minor
blocking: 否
引句:「check("S5 候選照條款號排序:帳上經過 S2、S3,S2 的頂層上層是 S9 → 候選是 S3、S9」
file: `scripts/lumos`(`_sr_cid_key`)
失敗場景:排序案例只用一位數的條款號(S3、S9;C# 那支是 S2、S5)。把 `_sr_cid_key` 的 `int(cid[1:])` 換成 `cid` 本身,S10 就會排在 S9 前面,測試不會紅。實際影響只是擋下訊息裡候選的列出順序。
重現:把 `return int(cid[1:]) if cid[1:].isdigit() else 0` 改成 `return cid`,跑 `-k t_situation_rule_point_parent_from_reach`,輸出 `15 passed, 0 failed`。
歸因:有證據的修復新增行為,但測試缺口是這輪才有。排序是 r1 修補才加的(`r2-repair.patch` 內 `_sr_cid_key`),修前版本沒有這個函式,所以不是原有漏查。

### F3 確認畫面的父條款文字前 60 字,整段改成空字串測試照綠
severity: minor
blocking: 否
引句:「return _scope_show(_clause_body_of(line).strip(), _SR_PARENT_SHOW) if line else ""」
file: `scripts/lumos`(`_situation_rule_point_parent` 內 `show`);計劃〈範圍〉6 寫「人點頭前看得到掛在誰底下」
失敗場景:這一輪把 `show` 從 `_kill_esc(...)[:60]` 改成 `_scope_show(...)`,多了隱形字與控制字元的跳脫。沒有任何測試斷言父條款文字有印出來,更沒有案例驗跳脫。
重現:把 `show` 改成 `return ""`,跑 `-k t_situation_rule_point_parent_csharp`,輸出 `11 passed, 0 failed`。
歸因:有證據的修復造成的覆蓋缺口。這個函式與 `_scope_show` 的改動都是 r1 修補才有的。修前版本印出條款文字,但同樣沒有斷言,所以「測不到」本身是兩版相同。

## 三問

**①原問題的修復效果有何行為證據?** 下面都是我在 d64994f9 的臨時工作樹上改壞後實跑,每一項都翻紅。
- 分隔線不是清單項(項⑦):拿掉 `_THEMATIC_BREAK_RE.match(body)`,`t_clause_parents_structure` 紅,輸出 `[2, 2, 4, 2, 2]`。
- 統計(項②):
  - 把「判讀的層不同」的 `gap_layer is not None` 條件拿掉:`t_gov_stats_choice_sub_clause` 的整句案紅,印出「不同 2」。
  - 比較式反過來(`==`):三筆人裁定那案紅。
  - AI 代跑改成連判讀來源也數:兩案紅(整句案印出「AI 代跑 3」)。
- 確認畫面「由人裁定為需求缺口」(項③):`off=False` 讓 `t_situation_rule_point_gap_kotlin` 紅 2 案;`off=True` 紅 1 案(「一致不印」那案)。
- 插入後兩道自驗(項④):各拿掉一道,`t_situation_rule_insert_sub_clause` 各紅 1 案。
- C# 範圍候選歸併成頂層上層、去重(項①):
  - 拿掉去重:`t_situation_rule_point_parent_csharp` 紅,輸出 `rc=2`。
  - Kotlin 那邊 `top = cid`:`t_situation_rule_point_parent_from_reach` 紅 3 案。
- `parent_listed` 寫死 true(項⑤):C# 紅 2 案;Kotlin 版在 `LUMOS_TEST_TIMEOUT=0` 重跑後紅 1 案。第一次跑撞到 180 秒逾時,我判斷是機器忙,不是這個改壞造成的。
- 排序(項⑥):Kotlin 與 C# 各拿掉 `sorted`,各自紅 1 案。
- C# 範圍項已連家但條款沒寫 `[scope:N]` 時教補 `[scope:N]`(項⑧):把判斷改成永遠走舊分支,紅 1 案。

**②修補處的正常、錯誤與相鄰路徑是否仍成立?** 以上正常與擋下路徑都有案例,Kotlin 與 C# 兩邊各自走到自己的分支。`r2-repair.patch` 的測試檔改動只刪了一行斷言,內容是「沒有可用的範圍候選」那案。它被改寫後仍保留該斷言,另加了「補上這支檔的家節點連結」的反向檢查,沒有弱化。hand-built 輸入的形狀(`seg` 三元組含 `{"layer","pending"}`、`ent.reach`)與 `_situation_rule_point_gap`、`_situation_rule_cands_reach` 讀的欄位一致。`m._clause_parents` 的換掉與還原在 `finally` 內,沒有殘留。

**③新發現在修前、修後各是什麼結果?** F1、F2、F3 我都只在修後版本改壞驗證。F2、F3 的相關程式碼在修前版本不存在或沒有斷言,所以沒有修前的紅綠可比;F1 的 sig 在修前版本是否同樣測不到,我沒有跑,標未判定。

**已驗與未驗範圍**
- 帳檔:`r2-pack-b.patch` 新增的 36 行 jsonl 全部能解析。
- `verdict.json`:已解析,引用的 `選擇點存活寫回成子條款/r2-*.md` 在 repo 內存在;席報告內容我沒讀。
- 沒驗:
  - 單檔 `_THEMATIC_BREAK_RE` 的各種邊界字串(只驗了測試已列的)。
  - 主程式第一包其他路徑。
  - 沒跑整套測試。
- 暫存:我留下的 16 個 `gctl-run-*` 現場、臨時工作樹與臨時目錄都已用字面路徑刪除。

總結:最高 minor
