severity: minor

整體結構對得上鄰居,沒有第二套讀清單、讀回答或取判讀層的做法。不對齊 3 條,都是 minor。

**1. 分層與依賴方向:對齊。**
- 新碼放在 `_render_gov_seat_tokens`(`scripts/lumos:23078`)同層的 `_render_gov_*` 位置:`_render_gov_ai_decisions`(`scripts/lumos:22756`)。
- 它跟每席 token 段一樣,在 `cmd_gov` 裡於 `_render_gov_stats` 之後呼叫(`scripts/lumos:23806`),並自己判斷節點縮限。
- 讀清單用 `_sd_load`(`scripts/lumos:21550`)。鄰居 `scripts/lumos:21744` 也是直接叫 `_sd_load`,不一定要走 `_sd_docs`,所以不算繞過。
- 讀回答用 `_sd_answers(_so_quotes(...)[1])`,跟 `scripts/lumos:21744` 同一套;分組用 `_sd_by_item`,跟 `_sd_view` 同一套。
- 目錄用 `_SD_DIR` 加 `_repo_path_unsafe`,跟 `_sd_load` 的檢查一樣。新增的列舉清單檔(`scripts/lumos:22710` 起)是專案裡原本沒有的動作,但沒有既有的列舉函式可借。
- 判讀層用 `_gov_choice_counts` 的 `layer_last`,沒有另做一套。這些是同一個計數函式裡加進去的鍵,位置對。

**2. 命名與錯誤處理:大致對齊,有兩處不一致(見下)。**
- 命名跟鄰居一致:`_gov_ai_*` 對 `_gov_choice_*`,計數字典新增的鍵沿用帶計劃節點註解的寫法。
- 標頭是兩格縮排、細項四格縮排,計劃節點用 `Projects/…_計劃` 寫法,都跟 `_render_gov_seat_tokens` 和 `_render_gov_choice` 一樣。

**3. 第二種做法:沒有 major。** 只有 finding 3 是輕微的平行資料結構。

---

**finding 1:從清單反找計劃,用的是清單裡自報的 `plan` 欄,而且讀不懂時沒有鄰居那套保護**
severity: minor
blocking: no
file: `scripts/lumos:22726`
引句:「        rel = docs[0]["plan"]」
依據: file: `scripts/lumos:21550`
- 既有的讀法,計劃路徑 `rel` 都是呼叫端傳進來的(`_sd_load(rr, rel, kind)`、`_sd_view`、`_sd_points`),從沒有讀過清單裡的 `plan` 欄。
- `_sd_load` 的格式驗證(`scripts/lumos:21562`)沒有檢查 `plan` 欄存在或是字串。新碼是第一個把它當索引用的人。清單缺這欄或不是字串時,`docs[0]["plan"]` 會 KeyError。若是 list,`rel not in env.notes` 會 TypeError。
- 同一函式裡 `(env.vault / rel).read_text(...)`(`scripts/lumos:22731`)沒有 `except`。鄰居在附帶資訊處的寫法是整段包 `except Exception` 後印「算不出來」,不讓主流程崩(`scripts/lumos:21747`)。
- 統計報表其他段本身多半也沒包,所以只算輕微不一致。
- ⚠ 要不要補驗證或包 `except`,是編排者判。我看不出哪個才是專案立場。

**finding 2:選擇點那一半另算一次全帳計數,而不是接收既有那份**
severity: minor
blocking: no
file: `scripts/lumos:22744`
引句:「    c = _gov_choice_counts(rows)」
依據: file: `scripts/lumos:22813`
- `_render_gov_choice` 算一次 `c`,再傳給子段:`_render_gov_choice_compile(c)`、`_render_gov_choice_layers(c)`(`scripts/lumos:22813`)。
- 新段在 `_render_gov_stats` 外面獨立呼叫,於是同一份去重列再跑一次 `_gov_choice_counts`,而這支函式要掃全帳。
- 有類似先例:`_render_gov_choice_ruled(rows)` 也是收 `rows`。所以不是結構錯,只是跟「算一次傳 `c`」的主流不一樣。

**finding 3:放行的 origin 另開一個平行字典,沒有併進既有的放行紀錄**
severity: minor
blocking: no
file: `scripts/lumos:22443`
引句:「                c["waive_who"][wk] = (str(w.get("label") or "?"), w.get("origin") or "human")」
依據: file: `scripts/lumos:22442`
- 同一個鍵 `wk`、同一個「每行最新一筆」的判斷,下一行就是既有的 `c["row_waive"][wk] = (ts, w.get("row"), str(w.get("label") or "?"))`。
- 新字典 `waive_who` 跟它鍵相同,label 欄也重複存,只多了 `origin`。
- 結構是對的,只是同一份資料放在兩個地方。接手的人要自己確認兩個字典什麼時候會不同步。
- 同類的 `ruled_keys` 和 `other_killed_keys`(`scripts/lumos:22428`)跟既有的 `infect_killed` 集合寫法一致,不列。

不對齊共 3 條,其中 major 0 條。

已照指令清掉我自己的暫存目錄。
