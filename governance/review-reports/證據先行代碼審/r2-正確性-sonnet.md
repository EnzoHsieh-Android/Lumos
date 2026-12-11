severity: major

**F1 沒依據的原報 major 走 refuted-set 這條路,會被既有的 `_minor_release_check` 判不過(補丁與既有核對的銜接處)**
severity: major
blocking: 是——照字面實作,「重現不到」的 major 只要同輪有任何放行的 minor,處置閘就判不過,d5 的落法走不通。
1. spec 位置:〈範圍〉3 與 S17 的預期值表「同上但列進 refuted-set,重現表同列寫 MISS → 處置閘照既有 refuted-set 判,可過」。
2. 重現的輸入:同輪有一條原報 major 沒依據,編排者重現不到,把它放進 `--refuted-set`。同輪另有一條原報 minor 沒依據,依 d1 被當成已放行。於是 accepted 非空、有 major 席、載體帶 finding_sources,`_mr_applicable` 回 "apply"。
3. 壞在哪:`_mr_major_errs` 要求每條原報 major 都至少被一個折入的 id 指到。沒有 id 指到就報「沒有任何 id 指到它——原報 major 一律只能折」。refuted 的 id 又不能補上這個缺口,因為 `_mr_refs` 在 `fid not in F` 時報「不在發現清單裡」,而 refuted id 依規定不得在 findings-set(程式 21149 行)。
4. 結果:spec 說「沿用代碼審minor解綁既有的核對,不改」,但既有核對把「原報 major 被 refuted」這種輸入判成 fail。d1 的自動放行會讓 accepted 非空,所以這個衝突幾乎必發生。S17 第二列的預期值「可過」與程式矛盾。spec 沒有說要改 `_mr_major_errs` 讓它接受 refuted 的來源,也沒有說 refuted id 怎麼對回報告條目。
引句:「重現不到就列進既有的 `--refuted-set`,intake 重現表同一列寫 MISS 與怎麼試的」
佐證:
- file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:41569`(`_mr_major_errs`)
- file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:41540`(`_mr_refs` 的 `fid not in F`)
- file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:21149`(refuted id 不得在 findings-set)

**F2 依據狀態「每個發現 id 一個」,但依據是判在席報告條目上;id 與條目的對應只在選填的 finding_sources 才有**
severity: major
blocking: 是——沒帶 finding_sources 的載體,S7、S11、S17 的機械判定無從落地。
1. spec 位置:〈範圍〉3「判讀結果在記帳時寫進帳(每個發現 id 一個依據狀態)」,以及 S11「複核寫不同意的,那筆沒進 findings-set 處置也應判不過」。
2. 依據行寫在席報告每一條底下。處置閘看的是編排者自訂的發現 id。條目到 id 的對應只存在 `finding_sources`,而它是選填:載體沒帶就 `_disposal_minor_release_step` 與 `_mr_applicable` 直接 skip。
3. 具體輸入一:載體沒帶 finding_sources 的 code 輪。「原報 minor 沒依據」要降級給哪個 id,gate 不知道。
4. 具體輸入二:一個 id 指向多條條目,其中一條有依據、一條沒有。依據狀態該記哪個?
5. 具體輸入三:S11 的「複核不同意」要回到「進 findings-set」,但該筆證據對應的發現 id 要靠 `依據: E<n>` 加 finding_sources 反查。refuted 的 id 又不能有 finding_sources(見 F1)。
6. spec 沒規定 finding_sources 在生效日後改成必填,也沒規定一個 id 對多條時的合併規則。
引句:「判讀結果在記帳時寫進帳(每個發現 id 一個依據狀態)」
佐證:
- file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:41626`(載體沒帶 finding_sources 即 skip)
- file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:41507`(`_mr_applicable` 同樣因載體沒帶逐條來源而 skip)

**F3 S21、S11 的「同輪」遇上 delta 判定輪與逐輪重算的編號,資安證據去向每輪都要重新做一遍**
severity: major
blocking: 是——照字面,收尾輪會因為舊輪早已處置的證據判不過,或逼出沒必要的複核席。
1. spec 位置:S21「在同輪所有席報告裡既沒被報成發現、也沒被判誤報,處置閘應判不過」,S11「同一輪沒有…另一席」,以及〈範圍〉4。
2. 現行處置閘看的是判定輪,常是只派一席的 delta 輪(`_disposal_security_step` 註解寫明)。
3. 證據包每輪各存一份 rN-evidence.json,範圍是整條 base..head。編號的雜湊輸入含行號與提交,fix 提交讓行號位移,同一筆資安命中換了編號。
4. 重現:r1 某席判 E_x 誤報,另一席複核同意。r2 是單席 delta 輪,pack 仍含這筆命中,但編號變成 E_y,r2 報告沒提它。S21 判不過,而 r2 又沒有第二席可寫複核(S11)。
5. spec 沒說判定輪的證據去向可不可以沿用前一輪已處置的紀錄,也沒說證據包在 delta 輪是否只含增量。
6. 另一個後果:一個已被刪掉的歷史密鑰命中(spec 自己允許「head 已刪也照收」)會永遠留在每一輪的包裡。
引句:「當資安來源的某一筆證據在同輪所有席報告裡既沒被報成發現、也沒被判誤報,處置閘應判不過」
佐證:
- file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:41384`(`_disposal_security_step` 的判定輪邏輯,註解提到判定輪常是單席 delta 輪)

**F4 證據包整份沒產生時(S5 路徑),資安證據去向與沒掃到的標示全部蒸發,而記帳不擋**
severity: major
blocking: 是——不跑暖鏡頭那一步就能整個繞過 d2 要的資安證據去向要求。
1. spec 位置:S5「派工照常進行、不擋」,加上 S8、S21 都只在 rN-evidence.json 存在時才有定義。
2. 輸入:生效日後的 code 輪,編排者沒暖證據包(或快取 24 小時內被清掉、或 20 分鐘過期)。派工詞只多一行「沒附上」。
3. 記帳時沒有 rN-evidence.json 可記路徑與 sha256。S8 只定義「載體帳記的檔不存在或 sha 對不上」才擋;載體根本沒記這個欄位時沒有條款。
4. 結果:S21、S11、S16 的「資安沒掃到」輸出對這一輪全部落空,處置閘照常放行。
5. spec 的〈實務隱患〉守衛面只說依據判讀不會讓真問題被放掉,沒涵蓋「不產生證據包」這條平行路徑。
6. spec 沒規定生效日後的 code 輪載體必須帶證據包路徑,或在缺席時要記一筆「沒證據包」讓人看到。
引句:「當快取裡沒有這個範圍的證據包,`lumos dispatch-lens` 應不現場跑任何掃描命令」
佐證:
- 審材內:S8 同列「當載體帳記的 rN-evidence.json 不存在或 sha256 對不上,記帳應擋下(回 2)」,沒有載體根本沒記路徑的條款。

**F5 `file:` 依據用 base 版樹的行號,審查席讀的卻是 head 版**
severity: minor
blocking: 否——只影響「依據合格」的判定準確度,後果是多放或多擋一條 minor 的依據,不會造成壞系統。
1. spec 位置:〈範圍〉3 與 S18。
2. 檔案被這次改動動過時,審查席讀到的是 head,引的行號是 head 的行號。lumos 卻拿 base 版同一個行號去檢查「在檔長內、沒被修改」。
3. 輸入:head 的 hunk 在檔案前半插入 10 行,審查席引 head 的第 150 行(改動新增的行),base 的第 150 行其實是舊的未改行。S18 把它判成合格,正是 d5 想堵的「貼改動本身的行號」。
4. 反過來,引 head 裡一條未改的舊行會因為位移而被誤判成「已被修改」。
5. spec 沒說行號是 base 還是 head 的座標,也沒說如何做行號映射。
引句:「`file:` 要指 base 版樹裡存在的檔、行號在檔長內,而且那一行沒被這次改動修改或刪除」
佐證:
- 審材內:S18「當依據寫 `file: 路徑:行號`,而…行號超出檔長、那一行被這次改動修改或刪除…」,同樣只說「base 版」。

**F6 證據包段併入鏡頭文字時,跟現有鏡頭快取命中路徑與整段截斷的銜接沒交代**
severity: major
blocking: 是——照字面實作會讓證據包段陳舊,或讓圖譜固定席被截。
1. spec 位置:〈範圍〉2「圖譜段照舊用原本的上限,兩段各自截、不互擠」,以及 S4、S19。
2. 現有 `cmd_dispatch_lens` 在鏡頭快取命中時直接回傳 `cached["text"]`,並對整段重新套 `_lens_text_cap`。快取在寫入前已含整段文字,TTL 是 20 分鐘。
3. 若證據包段是組字時併進 text 再寫進鏡頭快取,有兩個後果:
   - 「證據包沒附上」那行會被鏡頭快取留住。下一次暖證據包後 20 分鐘內派工仍讀到舊的「沒附上」。
   - 證據包段 12000 加圖譜 24000 超過 24000,命中路徑對整段套 cap 會把圖譜固定席尾端截掉,違反 S19 的「圖譜固定席不因證據包而被截」。
4. spec 沒說證據包段要放在鏡頭快取之外、命中路徑也要每次重新附上並單獨截。S4、S5 都只寫「派工詞附加內容」。
引句:「圖譜段照舊用原本的上限,兩段各自截、不互擠」
佐證:
- file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:78346`(快取命中路徑)
- file: `/Users/enzo/harness/lumos-evidence-first-design/scripts/lumos:77403`(`_lens_text_cap`)

**圖譜固定席逐條判**
- `Issues/hook卸載殘留註冊.md`、`Systems/hook逾時預算.md`:不影響。spec 只讀 `HOOK_BUDGET["dispatch-lens-hook.py"]`(60,內層乘 0.7 約 42 秒),不改它,證據包也不在掛鉤內跑。已查證 `scripts/merge-claude-settings.py:110`。
- `lumos-cli-lifecycle`、`slim-install-安裝器`、`slim-uninstall`:不影響。spec 不動 CLAUDE.md sentinel 注入與卸載。
- `lumos-cli-read`:不影響。spec 不動 `search` 與 `superseded` 篩選。
- `Systems/csharp規則包`、`Systems/codex-harness`:不影響。spec 不把 Semgrep 寫成預設,零輸出消毒原則由 S6 沿用。

**實務隱患逐類**
- 對外送出:密鑰遮罩與 SARIF 只收規則與位置,站得住。
- 自我治理:`_REPLAY_ENGINE_REV` 改版會讓所有舊凍結判定檔變成「制度過期」,spec 已寫明,可接受。
- 不可逆:靠生效日與 warn 期,但 F1、F2 的缺口會讓 block 期判錯而帳不可撤,warn 期若沒覆蓋 refuted 與 finding_sources 組合就抓不到。
- 金流:無。
- 其他節(證據編號算法、四種依據中的 `E`、`rule:`、`repro:` 判法、回退、不做、依據來源):已讀。編號撞號尾碼 `-2`、`-3` 在欄位完全相同時互換無差異,算法本身沒有可重現的錯誤,無 finding。

總結:最嚴重等級 major,blocking 共 5 條
