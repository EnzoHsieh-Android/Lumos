severity: minor

## c1 git 讀不出的最後一層退路,對「空清單」的處理跟上一句自相矛盾
severity: minor
blocking: 否 只影響極端組合下的理由與升級,不會讓有清單的專案漏升
- spec 段落:〈做法〉5 第四條(沒有共同祖先、算分岔點時 git 讀不出)
引句:「看終點那一版時 git 又失敗,就看工作目錄那支檔,有就升、沒有就不升」
- 同一條前半句已經寫「讀到而且清單不是空的、或讀不懂,就升 high」,「沒有宣告檔、或清單是空的,不升」。退路這一句的「有就升」沒說空清單算不算有。照字面實作可能工作目錄的 `{"paths": []}` 也升,跟前面矛盾。S9 的條款與預期值表也沒測這個退路。
- 佐證:這是設計文字自己的前後矛盾,不是程式問題。`_lens_trusted_ref` 在 `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79676-79696`;`_residual_index_read_at` 讀工作目錄那份(rev=None)的形狀在 `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81285-81308`。

## c2 空樹起點「讀終點那一版」這條分支,實際上不會改變分級結果,S19 也驗不出它
severity: minor
blocking: 否 結果(high)跟照設計實作的結果相同,只是這條分支與它的條款沒有辨識力
- spec 段落:〈做法〉2 第三條,與驗收條款 S19、預期值表 S19
引句:「沒有更早的版本,讀範圍終點那一版」
- 具體情形:範圍起點是空樹時,終點那版有的每一支檔都算新增,宣告檔本身也在改動檔名裡。〈做法〉4「改清單本身」不看清單內容,所以 `list_changed` 必為 true,tier 一定是 high,理由句含「改了敏感路徑清單」。
- S19 的預期值是「tier high;理由含『敏感路徑』」。「改了敏感路徑清單」本來就含這四個字,所以即使實作完全沒讀終點那版的清單,S19 照樣綠。終點有宣告檔而這次範圍沒動它的輸入,在空樹起點下造不出來。
- 〈實務隱患〉說空樹時「被審分支自己的清單就是依據」,而 S5 說分支自己新增的清單「不當場生效、不列命中的檔」。兩者在 `hits` 與理由句要不要列命中檔這一點上沒有定義。建議 S19 改成驗 `risk_paths.hits` 或理由句有沒有列檔名,否則這條分支是寫了但測不到的程式。
- 佐證:空樹起點的判斷在 `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79690-79691`(`base == _EMPTY_TREE_SHA` 回 no-base)。

## c3 讀版本前的兩步預檢失敗時回什麼狀態沒寫,銜接到既有函式會被看成「沒有宣告檔」
severity: minor
blocking: 否 要本機物件缺失或部分複製(partial clone)離線才會碰到,而且 `_lumos_config_at_ref` 本來就有這個行為
- spec 段落:〈做法〉1 第一條
引句:「前面多兩步預檢(看種類、看大小)」
- `git ls-tree` 或 `git cat-file -s` 本身失敗(物件讀不到、逾時)時,設計只寫四態的總綱,沒寫預檢失敗該歸「git 讀不出」。若實作把失敗放行、往下接 `_lumos_config_at_ref`,那支函式把「`cat-file -e` 回非零」一律歸成 `missing`。照〈做法〉5 第一條「當成沒宣告,不升、不出聲」,有清單的專案在物件缺失時會靜默不升級。
- 建議補一句:預檢任何一步 git 失敗就直接回 git-failed,不往下讀。
- 佐證:`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79649-79673`(`_lumos_config_at_ref` 只有 `cat-file -e` 回 None 才算 git-failed,非零一律 missing)。

## 已查過、無發現
- 〈現況〉與〈做法〉對既有函式的描述,逐支開檔讀過,語意都成立:
  - `_lens_trusted_ref` 的四個原因碼、`merge-base` 回 1 才算 no-common-ancestor、其他非零算 git-failed。
  - `_trusted_decl_ref` 只回(版本, 說明文字),no-mainline 預設讀起點,要原因碼確實得加選填參數。
  - `_diff_range_ends` 對 `A..B`、`A...B`、單一版本的處理。
  - `_lumos_config_at_ref` 的四態與 `rel` 參數、`_json_at_ref` 嚴格 UTF-8 與去 BOM、`_arch_legacy_at` 的狀態與形狀。
  - `_config_glob_error` 的四項檢查、`_arch_targets_config` 裡那行「沒斜線或第一段有萬用字元」判斷、`_path_special_chars` 的五類字元。
  - `_glob_first_match` 與 `_cochange_excluded`(星號跨斜線、開頭 `**/` 去掉再試),`_arch_target_rule_index` 多一層只收程式檔的過濾。
  - `_pitfall_tier` 的殘留先回傳、兩個呼叫點與兩個回傳 dict。
  - `_residual_tier_hits` 列檔名的 `git diff --name-only -z --no-renames`、`_BOOKKEEPING_FILES` 與 `_BOOKKEEPING_DIRS` 的內容與比法。
- 實跑 git 驗證:
  - 淺層複製再單獨抓主線,`merge-base` 回 1,與沒有共同祖先不可分。
  - 只改權限、檔案變符號連結、新增檔,`--no-renames --name-only -z` 都列得到;改名兩端都列。
- 〈做法〉4「改清單本身」逐種走過,都會升:
  - 新增、修改、刪除、改名兩端、只改檔案模式、變符號連結、變資料夾。
  - 單一版本範圍與三點範圍:`git diff` 的檔名與 `_diff_range_ends` 的起終點一致。
  - 這條不看清單內容,先於讀不出的分支;〈做法〉5 的簿記豁免只管「讀不出」那幾條,沒有跟它矛盾。
- 〈做法〉5 各分支都走過,沒有「有清單、改到清單內的檔卻沒升」的缺口:
  - 起點本機沒有的範圍,既有的 `git diff` 先失敗(回 2),輸入造不出來,設計已寫明。
  - no-mainline、no-base、no-common-ancestor、淺層、git-failed、列不出檔名、丟例外都有對應處置。
  - 起點有清單、終點拿掉的情形由 `list_changed` 補上。
- 掛鉤用 `"tier": *"high"` 抓整份 JSON,檔名裡的引號會被 JSON 跳脫成 `\"`,偽造不出命中。整份輸出另有 `_json_text_escaped` 擋 U+2028,S38 的「不含那個字元本身」成立。
- 殘留的句子檢查:沒有條款或做法還在引用裁判檔簽名、提醒行、比不到樣式、清單外長相。這些只出現在〈白話〉〈不做〉與〈審計修正紀錄〉的說明裡。
- 暫存目錄 `/tmp/lumos-seat-work/人工指定高風險路徑/r4-正確性` 已刪除。
