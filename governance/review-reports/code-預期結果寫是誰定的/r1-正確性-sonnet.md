severity: major

## F1 兩列只差空白(或兩條條款原句相同)時,`spec-origin` 直接 KeyError 崩潰
severity: major
blocking: 是
依據: repro: `cd /Users/enzo/orca/workspaces/lumos-toolchain/who-decided && PYTHONDONTWRITEBYTECODE=1 python3.14 -c 'import importlib.machinery as a,importlib.util as u;l=a.SourceFileLoader("lm","scripts/lumos");m=u.module_from_spec(u.spec_from_loader("lm",l));l.exec_module(m);t="## 驗收條款\n\n- [S1] 當甲時,系統應乙。 [manual:看]\n\n## 預期值表\n\n| 條款 | 輸入 | 預期 | 來源 |\n|---|---|---|---|\n| S1 | 第一頁 | 列出 50 筆 | 待問:要不要分頁呢 |\n| S1 | 第一頁 | 列出50筆 | 待問:要不要分頁呢 |\n";v=m._es_view(t,lambda p:(None,"unread","x"));print([(r["id"],"said" in r) for r in v["rows"]]);m._es_queue(v,[],[])'`
```
[('t-f29bac46', False), ('t-f29bac46', True)]
KeyError: 'said'
```
引句:「now = {r["id"]: r for r in rows if r["kind"] in ("ai", "ask")}」

- **輸入**:新計劃有兩列 `AI 定` 或 `待問`,只差空白(`列出 50 筆` 與 `列出50筆`)。另一種輸入是 S1、S2 的條款原句相同(只有 `[test:]` 不同),兩列其餘三格一樣。第二種我也用函式實跑過,同樣有一列沒有 `said`。
- **走到哪裡**:
  - `_es_view` 用四格原字去重,所以兩列都留著。
  - 題號 `t-` 卻是用「去掉空白的條款原句、輸入、預期、來源」算的,所以兩列同號。
  - `now` 這個字典只留後一列,只有它被設 `said`。
  - `_es_queue` 讀 `r["said"]` 時,前一列丟 `KeyError`。
- **結果**:在臨時 repo 實跑,`lumos spec-origin P_計劃` 印出整段 traceback。`spec-gate` 印「細節出處: 算不出來(KeyError: 'said');來源欄這次沒讀成」,點名、清單與治理帳全部消失。
- **同一根因的另一個症狀**:判讀編號 `r-` 也會相同。兩列引原話且只差空白時,材料會印兩個同號的區塊,AI 照「每一列都要有一筆」交兩筆,`_er_check` 回 `r-de0145c0 交了 2 次`,整份不收。
- **位置**:file: `scripts/lumos:23352`、file: `scripts/lumos:23475`
- **最小修法**:`_es_view` 改用算題號的那份 `base`(加上條款號)當去重鍵,把這兩列併成同一筆、行號都列出。題號要能分辨 S1 與 S2,所以把 `c[0]` 放進雜湊;同時把 `said` 改成對每一列都設,不要經過以 id 為鍵的字典。補一支「兩列只差空白」的測試。

## F2 `choice-points` 併題時,仍叫人對「待問」列加 `--as-is`
severity: minor
blocking: 否
依據: file: `scripts/lumos:23127`
引句:「rank = 3 if answered else 1 if not open_ else 0 if open_[0]["g"]["rows"] else 2」

- **輸入**:收過決定清單的新計劃,表上有一列 `待問`,跑 `lumos choice-points`。
- **走到哪裡**:`_es_fill` 把表格列塞進 `v["ask"]` 與 `v["rest"]`,`_sd_points` 原樣交給 `_sd_merge_asks`。
- **結果**:我直接呼叫 `_sd_merge_asks` 實跑,印出 `--answer t-90928fd1 --quote="<那個人的原話>"(照這樣就加 --as-is)`。照做會被擋下,訊息是「這一列是待問,沒有「這樣」可以照」。`_sd_print_how` 有處理這個例外,這一處沒有。
- **最小修法**:`open_[0]["g"]` 是 `src` 而且 kind 為 `ask` 時,不印「照這樣就加 --as-is」那一段。

## 固定席筆記

尾端沒有附節點,我讀的是 `/private/tmp/who-decided-lens.txt`。下面是依改動範圍做的判斷,沒有逐支跑它們綁的測試。

- **`lumos-cli-read`(search 預設排除 superseded)**:這次的「被取代」只作用在計劃內的原話,沒碰搜尋濾網,不影響。
- **`guard-kill`(回傳碼順序、`--json` 純淨)**:那一包沒改 guard kill 的路徑,不影響。
- **`design-loop`(處置閘第五步)**:沒改處置閘,不影響。
- **`bound-tests-gate`**:沒改 `code-loop check` 的判定,不影響。
- **`lumos-cli-lifecycle`(re-inject 只覆蓋標記之間)**:沒碰注入,不影響。
- **`測試假綠形態`**:要求還原翻紅的測試有前置斷言。F1 的情境從我看到的條款清單推斷沒有對應測試,但我沒有通讀新測試檔。
- **`pitfalls-code-loop`(RISK)、測試執行器**:那一包沒改它們描述的行為。
- **殘留問答**:我查了這個範圍,`governance/residual-index.json` 沒有差異,`docs/.governance-log.jsonl` 的差異裡沒有 `residual` 字樣,所以沒有需要逐條回答的殘留。

## 沒跑的部分

沒跑任何測試檔。空計劃判斷、被取代原話、`t-` 最後一筆、逐列看的收件與 `.rows.jsonl` 寫一半,我只讀過程式,沒找到能成立的失敗情境。我的臨時目錄已刪,repo 沒有改動。

總結:最嚴重等級 major,blocking 共 1 條(F1),另有 minor 1 條(F2)。
