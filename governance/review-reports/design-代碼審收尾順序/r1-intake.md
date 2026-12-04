preflight-4: ran

# r1 收貨紀錄(design-代碼審收尾順序)

## 首輪前掃(手冊步驟 2 第四項)

前掃代理(sonnet,唯讀)拿固定清單掃計劃提交 5bee1f21b 的版本:①未定義的詞 4 條、②壞引用 2 條(無缺檔,都是出處寫得不準)、③範圍自相矛盾 5 條、④機械宣稱驗語意 4 條,合計 15 條;其中 7 條動到核心裁定。

處置規則(手冊):①②③與存在類命中直接修真檔、不算 findings;語意類命中修真檔並在這裡留前後對照;動到核心裁定的升級成正式項目交席位審,前掃不自行改裁定。

### 已直接修進真檔(不動核心裁定)

| 編號 | 類別 | 修改前 → 修改後 |
|---|---|---|
| ②-1 | 存在類(出處不準) | 〈舊否決比對〉第 4 條「〈不做〉與〈天花板〉1 把『一般增量推送合過主線』留給 Issue」→「〈不做〉把『CI、一般增量推送的範圍』排出那一版,〈天花板〉1 把『合過主線』留給 Issue」。佐證 `docs/lumos-toolchain-knowledge/Projects/新分支首推會擋的閘改用真起點_計劃.md` 〈不做〉與〈天花板〉。 |
| ②-2 | 存在類(出處說過頭) | 摘要 WHY 2 因欄「放行檔與筆記算進過期判斷是設計審否決過放寬的」→「放行檔算進過期判斷是設計審否決過放寬的…,筆記算進過期判斷在同一份計劃列為另案評估」;〈舊否決比對〉第 2 條補「(不是設計審否決,是那一版的範圍刀)」。 |
| ①-2 | 語意類 | 做法 4「…取前 5 支(檔名過 `_kill_esc`),接 `_finish_order_hint` 的一句」→「…取前 5 支;…這支只負責原因句、不印收尾順序(它有五個呼叫端,語境各不同);收尾順序由範圍 2 的四個印的地方各自接」。依據:`_codeloop_record_valid_ex` 有五個呼叫端(安全證據、fix-check、合併側兩處、薄包裝),表態過期訊息會重印。 |
| ③-5 | 語意類 | 同上做法 4 補「全是簿記檔、卻因簿記資料夾裡有程式檔而失效時,列 `_codeloop_bookkeeping_code` 認出的那幾支」。 |
| ①-3 | 語意類 | 做法 2「目前簽出的是分支時,取 `<分支>@{upstream}`…上游的遠端名當 remote」→「範圍照現行看 `HEAD`(`--branch` 只換記帳分支、不換範圍);`HEAD` 是分支時…上游的遠端名當 remote(上游是本機分支、遠端名是 `.` 或查不到時,照 `_lens_default_remote` 的選法)」。依據:現行不帶範圍時 `_codeloop_default_range(repo_root, head_sha, "HEAD")`,`marker_branch` 只用在記帳。 |
| ④-1 | 語意類 | 做法 2 補「回空樹時範圍寫 `<空樹>..HEAD`,空樹取 `_drift_empty_tree`(SHA-256 的 repo 也對)」。依據:`_push_no_mainline` 在找不到主線、舊值全零時回 `_EMPTY_TREE_SHA`。 |
| ①-4 | 語意類 | 範圍 5「這組列的測試所在檔在 base..修正後有改動」→「base..修正後改到的檔裡有測試檔(照專案的測試檔判法,不做測試名對檔)」,並補「`test-gap` 跟其他類別一樣算進『同類連兩輪』(只有 other 不算,現行規則不改)」。依據:`_fix_item_record` 只有測試名、庫裡沒有測試名對檔的函式;`_fix_item_repeat` 只排除 other。 |
| ③-4 | 語意類 | 做法 14 補「[[Issues/回頭重讀排在表態之後會讓表態與留痕重來]] 的驗收句『派工詞範本寫明報告存哪裡』改寫成『`reread-prepare` 印預設報告路徑』再結案」。 |
| ④-3 | 語意類 | 預期值表 S2 加一列:推 main(遠端已有 main、本機 main 是 no-ff 合併提交)時範圍起點仍是遠端舊值。依據:`_push_mainlines` 跳過「就是這次被推的那條」,沒有其他主線時 `_push_no_mainline` 回舊值;`_codeloop_merge_side` 要第一個母等於起點。 |
| ④-4 | 存在類 | 做法 1 補「掛鉤〈中斷就停〉清單的閘名與 `t_prepush_interrupt_stops_every_gate` 認的字樣同步改成不分首推」。 |

### 升級成正式項目交席位審(動到核心裁定,前掃不改)

- **P1(③-1,範圍 1 / 實務隱患守衛面)**:範圍 1 讓所有 `refs/heads/*` 推送都問 push-range;現行遠端舊值在本機找不到(force-push 後沒 fetch)時走空樹,改後走 `_push_range_start`:找得到主線時取分岔點、找不到主線時只查最後一個提交——比空樹窄。計劃守衛面寫「只會多擋、不會少擋」不成立,而且推翻舊計劃〈不做〉「舊值本機找不到照舊從空樹算(寧可多擋)」卻沒列進〈舊否決比對〉。
- **P2(③-2,範圍 1 本機 check)**:有上游的分支,本機 check 與 `code-loop pass` 的 mech_only 會從「整條分支對主線」縮成「上游..HEAD」(只看未推提交);計劃只寫「在 main 上變嚴」,沒寫這種變窄。
- **P3(③-3,範圍 1 與範圍 4)**:盲判的預設範圍(`_kt_bj_segments` 走 `_codeloop_default_range`)不跟著改;盲判與 check 共用預設範圍是先前代碼審刻意設的(兩邊對不上盲判就核不到)。
- **P4(①-1,範圍 4)**:`carried_from` 從樣板傳到 `code-loop dispositions` 寫帳的路徑沒定義(樣板 JSON 沒有來源欄位,寫帳只收 dispositions 字典)。
- **P5(④-2,WHY 3 / 範圍 3)**:段身分=檔名、材料原文、候選列、同文出現序號的雜湊,不含命中窗;段首差只有命中行在材料內相對位置不變時才等於位移,範圍 3 也沒有「平移後落點不在新段範圍就清空」。
- 另:`Systems/pitfalls-code-loop` 有一條 REVISIT「表態適用範圍仍用 `_mainline_ref`」跟本案的範圍統一相關,計劃沒提(前掃④節附帶觀察,交席位一起看)。

## 席位收貨

四席(通才-sonnet、邊界-sonnet、整合-sonnet、架構對齊-sonnet)全數交回後才一次寫進卷證;報告從子代理逐字稿取最後一則原文存檔(完成通知會轉跳脫角括號)。收貨時 `git status` 只有本輪卷證新檔,repo 沒被動過;席位臨時目錄 /tmp/lumos-seat-work/design-代碼審收尾順序/ 下已無席位子目錄。

通才、邊界兩席初交的報告沒有「引句:」行(quote-check 擋「一句都抽不到」);照手冊「續談只准問它自己講過的話(補引句)」各請補一次,只補引句、其餘不改,以補交版存檔。

| 檢查 | 通才 | 邊界 | 整合 | 架構對齊 |
|---|---|---|---|---|
| report-normalize | 已正規化 | 已正規化 | 已正規化 | 已正規化 |
| quote-check(對 r1-snapshot.md) | 11/11 錨定 | 6/7(#4 MISS) | 5/5 | 5/5 |
| refcheck | ok 17 | ok 13 | ok 23 | ok 21 |
| seat-check | unreported 1(快照檔名沒寫進報告,只觀測) | 同左 | 同左 | 0 |

- 邊界 F4(b4)引句「段身分是段內容雜湊,段內相對位移精確」MISS:快照原句是「段身分是段內容雜湊,身分相同代表段內容一字不差,段內相對位移精確」,席位截掉中段。實質主張(命中窗隨範圍變、段首差不等於位移)由整合 F5(i5)與通才 F6(g6)以錨定引句獨立提出,編排者讀 `scripts/lumos` 的 `_kt_sit_file_segments`(段身分雜湊輸入不含 start/end,start/end 取命中行 ± `_KT_SIT_CTX`)機械確認 HIT;b4 併入 i5 同組折入。
- 佐證通道抽驗(命令→結論):
  - 通才 F2/邊界 F2/整合 F2「上游是 origin/main 時 `_push_range_start` 回主線頂端」:讀 `_push_range_start` 與 `_push_pick_base`(每個分岔點都是舊值祖先就回舊值,不檢查舊值是否為頂端祖先)→ HIT(邊界席另附臨時 repo 實跑輸出「一般增量推送:從遠端舊值 751ac52…」)。
  - 三席 F1「舊值找不到走 push-range 會只查最後一個提交」:讀 `_push_no_mainline`(舊值找不到退到 `tip^1`、說明「只查最後一個提交」)→ HIT;`docs/lumos-toolchain-knowledge/Projects/新分支首推會擋的閘改用真起點_計劃.md` 〈不做〉有「遠端舊值本機找不到…照舊從空樹算」→ HIT。
  - 通才 F4/整合 F3「盲判樣板預設範圍跟 check 分家」:`grep -n "_codeloop_default_range(" scripts/lumos` 只有兩個呼叫端(`_kt_bj_segments` 與 check)→ HIT,修法改成兩邊共用改後的那一支。
  - 整合 F5「盲判材料含 range、hit_lines、不在段身分」:讀 `_kt_bj_material` → HIT;另查盲判寫帳「同一格只認第一筆、要重判只能等段身分換掉」,同分支內本來就不比 range → 折入時寫成既有天花板,不另加條件。
  - 架構 F5「兩份手冊的家是 Systems/每輪修補差異派工」:採信(lands_in 補列)。
  - 整合 F9「`_codeloop_record_valid_ex` 六個呼叫端、`_codeloop_bookkeeping_code` 回布林」:`grep -n "_codeloop_record_valid_ex("` 與讀函式 → HIT。

## 分組(同根因)與處置

| 組 | 根因 | 發現 | 處置 |
|---|---|---|---|
| G1 | 掛鉤放寬到舊值找不到的形狀,變鬆且推翻舊否決 | g1 b1 i1 g11(部分) | 折:只在全零或本機找得到時問;舊否決比對補列;S18 |
| G2 | 本機舊值取上游設定,上游是主線時算錯;變窄沒寫 | g2 b2 i2 g3 b7 | 折:改取同名遠端追蹤分支(@{push} 優先),不讀上游;逐形狀寫進實務隱患與 S3 |
| G3 | 盲判樣板預設範圍沒跟著改 | g4 b5 i3 a1 g11(部分) | 折:改 `_codeloop_default_range` 本身,check、pass、盲判樣板共用;表態範圍留既有 REVISIT;S19 |
| G4 | carried_from 資料流與粒度未定義 | g5 b3 i4 a4 | 折:樣板寫在情境題項、寫帳讀、來源要有紀錄、整段缺票才沿用、一層 |
| G5 | 證據平移用 where 段首差,命中窗會隨範圍變 | g6 b4 i5 | 折:新增 material 欄、用材料起點差、出界清空;WHY 3 與用詞改正 |
| G6 | 範圍 10 條款預設結論 | g7 b6 i7 | 折:只診斷三種形狀、S16 改守既有行為、S20 manual |
| G7 | 收尾順序漏審查迴圈、與手冊舊句衝突、步驟號與帳本步不一致 | i6 g9 i8 | 折:改八步、五處印、放行一律第 1 步、列要改的舊句 |
| G8 | 失效原因與既有函式描述不準 | g10 i9 | 折:六個呼叫端、回清單版本、rebase 那句講第 3 步 |
| G9 | 架構落點與重複 | a2 a3 a5 | 折:本機主線候選抽共用小函式;理由句移到 `_codeloop_merge_side`;lands_in 補每輪修補差異派工 |
| G10 | 時間與掛鉤細節 | g8 i11 | 折:每 ref 兩次 push-range;簽出比對只比 refs/heads、標籤不比;列要跟著改的既有測試 |
| G11 | 手冊與議題結案細節 | i10 | 折:S17 兩份手冊、報告預設路徑寫明在工作目錄、Issue 補 code-loop 那一半再結 |

整合席〈圖譜固定席對照〉另指出 [[Issues/推送前其他閘的範圍在合過主線時會多算]] 本文沒寫 code-loop 那一半:併入 G11 折(做法 14)。

## 先查世界

- PRIOR-ART:G1 遠端舊值本機沒有時怎麼算範圍——git 郵件論壇記過範例 pre-push 掛鉤在舊值不在本機時當機(https://lore.kernel.ime.usp.br/git/xmqq37rydn6b.fsf@gitster.mtv.corp.google.com/);git-lfs 的 pre-push 只在物件本機有時才拿舊值當排除點、沒有就換做法(https://docs.rs/crate/git-lfs/0.6.0/source/src/pre_push.rs);prek 2026-05 的修補用 `merge-base --is-ancestor` 判 rebase 強推、舊值不是祖先時退到新分支起點(https://github.com/j178/prek/pull/2089)。採:舊值不在本機時不拿它推導,照舊空樹(本 repo 舊否決同向);不採 prek 的退到分岔點(本 repo 已實測找不到主線時會退成只查最後一個提交)。
  方向:對 — 舊值不在本機就別推導、保守全掃,跟 git-lfs 與本 repo 舊否決一致;來源見上兩個網址。
- PRIOR-ART:G2 本機要比「還沒推的」用哪個 ref——gitrevisions 文件:`@{upstream}` 是分支建在哪個遠端分支上,`@{push}` 是「推的話會推到哪個遠端追蹤分支」,範例 `git switch -c mybranch origin/master` 上游是 origin/master、推送目標是 myfork/mybranch(https://git-scm.com/docs/gitrevisions)。採 `@{push}` 解成同名遠端追蹤分支時用它、否則 `refs/remotes/<遠端>/<分支>`;不採 `@{upstream}`(就是席位實跑算錯的那個)。
- PRIOR-ART:G5 行號平移——Gerrit 移植留言「試著算出留言在新版本的位置,算不出就改掛檔層級」(https://gerrit-review.googlesource.com/Documentation/user-porting-comments.html);文件沒寫算法。採「算不出就退回」:材料起點差可精確算時才平移,舊答案缺材料起點或出界就清空要人重填;不採任何靠命中窗的估算(三席實證會平移到錯行)。
- PRIOR-ART:G4 沿用盲判——Gerrit copyCondition 只在 changekind 為沒改程式時沿用核准(https://opendev.org/opendev/gerrit/commit/f5c08415e0b9e71d260de3b32a2031ae85fd8136);採「段身分相同=材料沒變才沿用」,跟本 repo 同分支內沿用舊票同一條規則,不另加 range 比對。
- PRIOR-ART:G3、G6–G11 是本 repo 內部一致性與文件精度(共用既有函式、改訊息與手冊),查世界無對應外部做法;查了「pre-push hook merge-base range」「gitrevisions push upstream」,外部資料只支持 G1、G2。G6 參考本 repo [[Projects/回頭重讀指紋不因主線前進失效_計劃]] 已記的「追蹤 ref 比分支裡的主線舊時多列」。
