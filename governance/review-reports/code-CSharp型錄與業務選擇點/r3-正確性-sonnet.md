severity: minor

## c1 計劃與註解說「31 支都是讀真圖譜」說過頭了,其中至少一支只是把圖譜目錄名當字串
severity: minor
blocking: 否
引句:「逐支看過 31 支都是讀真圖譜的測試(主線已有 29 支,本分支新加的核對文件同步兩支)」
file: `scripts/test_lumos.py:62912`(t_probe_scenarios_allow_code_first,函式本體在該行起約 15 行內)

具體場景:
- `t_probe_scenarios_allow_code_first` 在測試原文裡只有兩處出現 `docs/lumos-toolchain-knowledge`,都是傳給 `mod.judge(...)` 的字串,例如 `("Grep", "canary docs/lumos-toolchain-knowledge")`。它沒有讀真圖譜。
- 它被挑進來,是因為它同時有真 repo 根的寫法(`rx_real`),又出現了圖譜目錄名這串字(`rx_graph`)。
- 所以「31 支全是真讀圖譜」不成立。挑法本來就是看原文有沒有這串字,不是看有沒有真讀。
- 這不影響 40 這個上限的有效性,只是文件措辭過度宣稱。

歸因:有證據的原有漏查。這支測試在基準版已經存在,也已被加進 `--graph` 的集合。
查證:讀 `scripts/test_lumos.py` 的 `t_probe_scenarios_allow_code_first` 全文。

## 已驗主張與證據
- **① 31 支與環境一致。**
  - 在 `/Users/enzo/harness/lumos-csharp-l2b` 跑 `python3.14 scripts/test_lumos.py --list --suite docs`,得 109 支。
  - 加 `--graph` 得 140 支,差 31,與 CI 實數一致,沒有環境差異。
  - 我用 comm 取出的 31 支名單,逐支用 `inspect` 取原文加一跳輔助函式,檢查有沒有「`<什麼>-knowledge`」這種目錄名字串:
    - 31 支全都含真目錄名 `toolchain-knowledge`。
    - 只有 `t_dispatch_lens_spec_mode_core` 另含假目錄 `x-knowledge`,與計劃說的「只有一支帶假目錄名」相符。
    - `t_eval_lane_buckets` 只含 `kg-knowledge`,不含真目錄名。
  - 和 `42067ccef` 的 `scripts/test_lumos.py` 比對,31 支裡只有 `t_cs_choice_fix6_docs_synced` 與 `t_cs_skill_points_to_catalog` 是本分支新增的,與「主線 29 + 新增 2」相符。
- **② 上限 40 仍擋得住退化。**
  - 我把 scripts/ 複製到臨時目錄,並用 symlink 接上真 docs。
  - 把挑法改成 `rx_graph = _re.compile(r"-knowledge")`(只認字樣),`--graph` 變成 187 支,加回 78 支,遠超 40。
  - 同一份改壞版跑 `-k t_runner_suite_flags`,結果 `✗ --graph 只加回讀真圖譜的測試 … 加回 78 支`,17 passed、1 failed。
  - 未改壞的原版同一測試是 18 passed、0 failed。
  - 在改壞版裡 `t_eval_lane_buckets` 確實被加回(grep 得 1),所以 `"t_eval_lane_buckets" not in gnames` 這條仍各自有效。
  - 40 對 31 的餘裕是 9 支,對 78 的退化有 38 支的餘裕,邊界(39、40)內沒有能同時通過卻已壞掉的合理挑法。
  - 我試了把 `rx_graph` 改成裸字 `knowledge`,但我的 sed 寫法有誤,指令沒套上,該次輸出的 140 其實是原版,所以那個變體沒驗到。
- **③ 註解與筆記說法對得上程式。**
  - 「只認字樣時會一次多出 46 支以上」:實測 78,不矛盾。
  - 「40 仍擋得住」:實測成立。
  - 「看測試原文有沒有假圖譜目錄名分不開」:
    - 31 支裡只有 1 支帶假目錄名,其餘 30 支只帶真目錄名,所以這個判法只能剔除 1 支。
    - 另一方面,代表性的假環境評測 fixture `t_eval_lane_buckets` 本身不帶真目錄名,所以「看假目錄名」也不是區分它的依據。
    - 這個說法大致成立,不過 `t_eval_lane_buckets` 在目前挑法下本來就不會被選中,正是靠它不含真目錄名。
  - REVISIT 的格式是 `REVISIT:2027-03-07 …`,符合規範。
- **④ 更好的判法。**
  - 目前挑法(出現真目錄名字串)讓 `t_probe_scenarios_allow_code_first` 這種只拿名字當字串的測試混進來,但沒看到更好的低成本機械判準。
  - 讀檔語句(`read_text` 加上含目錄名的路徑)可行,但要解析 Path 組合式,代價高於收益。
  - 我不建議在這一輪改。

未驗範圍:
- CI 真實執行環境。我只比對了「CI 數到 31」與本機 31 吻合。
- 其他 `--suite`(keys、full)路徑。
- 筆記 frontmatter 的 lint 與 doctor。

臨時目錄已用字面指令刪除,`/Users/enzo/harness/lumos-csharp-l2b` 沒有任何追蹤檔變動。
