severity: minor

沒有附加段(派工詞只有 LUMOS-LENS 的「鏡頭計算超時」說明,沒有固定席節點可逐條判)。

查證方式:我在複本裡實際載入 `scripts/lumos` 跑函式,涵蓋預期值表 S1(約 12 列)、S3(約 6 列)、S4(14 列)、S5(約 20 列)以及符號連結、NFD、平台根為子資料夾這幾種邊界。全部與計劃及筆記宣稱一致。
- 我另外對文件宣稱的行為改壞 10 處,每處跑對應的單一測試,10 處全部翻紅:整行 1500 字上限、名字 20 個上限、清單 200 個上限、冒號判斷、全數字副檔名、同模組不看列管檔、套件比對、原始碼集不同、列管檔自己在測試原始碼集、頂層資料夾 200 個上限。
- 實作紀錄裡「接手視圖抽檔那支複雜度改之前就是 18」,我用 ruff 量過,改前改後都是 18。
- 效能量級(120000 個連續反引號約 117 毫秒)對得上。
- 版型語料已知答錯清單確實少了 8 格(2 個判斷 × 4 條路徑)。

## F1
severity: minor
blocking: 否 筆記漏寫計劃明說要寫進去的限制,屬文件與計劃不一致,不會讓工具做出錯的事。
- 檔:`docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md` 新增的一節。
- 計劃〈實務隱患〉寫「提交寫法的計劃:頂層資料夾看會談目錄,那個提交裡才有的新頂層資料夾認不得……寫進 [[Systems/派工鏡頭]]」,〈同步清單〉也列了「提交寫法的限制」。
- 新增那一節只講了「收滿之後繼續看的那一段不往只在提交裡那份清單加東西」,沒講「提交寫法下開頭清單來自會談目錄」。
- 佐證:`file: scripts/lumos:88739` 的 `cmd_dispatch_lens_spec` 用 `_spec_path_dirs(root)` 算開頭清單,註解寫明「提交寫法也看會談目錄」。
引句:「提交寫法下,收滿之後繼續看的那一段只記會談目錄裡存在的檔,不往「只在提交裡」那份清單加東西,所以那份清單跟改之前一樣最多 5 支。」

## F2
severity: minor
blocking: 否 狀態欄位與內文自相矛盾,屬文件不一致。
- 檔:`docs/lumos-toolchain-knowledge/Issues/設計審鏡頭與接手視圖只認固定開頭的路徑.md`。
- 這份 Issue 被改成 `status: done`,但〈什麼條件算修好〉第三條原文是「共用『從路徑推出所屬模組』的判斷」。
- 新增的〈修好了〉第三點自己寫明:用的是照 `src` 位置切的那一支,不是模組指令表那邊看建置檔的那一支。這代表條件字面上沒達成,是改了條件的意思。
- 條件原文沒改,只在〈修好了〉裡用「做了」以外的說法帶過,讀的人會以為四條都照字面完成。
引句:「共用「從路徑推出所屬模組」的判斷:這份計劃裡要認模組的兩處(回頭重讀補測試檔、測試骨架挑資料夾)用的是照 `src` 位置切的那一支」

## F3
severity: minor
blocking: 否 同一份計劃前後說法不一致,以實作紀錄與程式為準。
- 檔:`docs/lumos-toolchain-knowledge/Projects/路徑開頭與測試對應跟著模組走_計劃.md`。
- 〈同步清單〉寫「`_lens_spec_code_files`(回傳值變四個)」,〈做法〉也是「第四個回傳值」、「第五個回傳值」混用。實作紀錄說實際回五個並多一欄 `over_cap_more`。
- 佐證:`file: scripts/lumos:88674` 的 docstring 寫「回 (code_files, only_in_commit, 有沒有算到一半, over, over_more)」。
- 設計段沒回頭更新,後續讀者會被「四個」誤導。
引句:「`_lens_spec_code_files`(回傳值變四個)」

## F4
severity: minor
blocking: 否 函式名稱與措辭的小誤差。
- `Systems/gradle模組認法.md` 說 `_srcset_hit` 的兩個新呼叫端是 `_note_reread_srcset_cuts` 與 `_detect_test_dir_srcset`。實際呼叫的是 `_detect_test_dir_srcset` 的輔助函式 `_srcset_test_dir_cands` 與 `_srcset_near_mods`(`file: scripts/lumos:30918`、`file: scripts/lumos:30932`)。計劃還寫「`_note_reread_given`、`_detect_test_dir`」,又是另一種寫法。
- `Projects/Android多模組版型語料與基線_計劃.md` 補的句子前面仍寫「丟給接手視圖 `_HANDOFF_TICK_RE`」。測試現在改用 `_spec_path_res(_noted_dirs)[2]`。
- `Systems/派工鏡頭.md` 說「整行最長 1500 字」。`_spec_path_said` 截斷後加「…」,實測 1501 字。計劃預期值表有寫「再加行尾的…」,筆記沒寫。
引句:「測試骨架挑資料夾的 `_detect_test_dir_srcset`([[Systems/test-profile-multiplatform]])」

兩份指令參考、`reference.md`、`01-進場查脈絡.md`、`06-代碼審與推送.md` 新增的句子彼此一致,中英文意思一致,與程式一致。
- 唯一細節:「挑不出就擋」只在候選分散在好幾個模組時成立(`reference.md` 有寫「多模組」限定)。

〈同步清單〉十三處我逐處對過,補丁裡都有對應改動。驗證紀錄的「沒驗到的」兩項(裝置測試資料夾、回頭重讀補測試檔)有照實寫,沒有把沒驗到的講成驗到。

最嚴重等級:minor,blocking 共 0 條。
