severity: minor

## 結論(白話)
四個面裡三個跟規格一致。第四個面(反引號怎麼算)有兩處和 CommonMark 對不上,但那段程式本來就在 repo 裡,不是這輪新加的。這輪新程式只是沿用它,所以我只標 minor。

我讀的是 `/Users/enzo/harness/lumos-scope-trace/governance/review-reports/code-條款回指範圍b/r2-A.patch`。派工詞列的 `/private/tmp/.../scratchpad/r2-A.patch` 不存在,我改讀這個 repo 裡的同名檔。

## 一致的面

① Unicode 正規化(UAX #15)與 `link_target`、`_home_systems`
- 一致。`link_target` 會去 `[[ ]]`、取 `|` 前、取 `#` 前、去 `.md`(不分大小寫),最後用 `unicodedata.normalize("NFC", …)` 收尾。
- `_home_systems` 與路二都經過 `link_target`,兩邊正規化不會分岔。
- 實跑:`link_target("[[Systems/é|x]]") == link_target("Systems/e\u0301.MD#h")` 回 True,所以 NFD 與 NFC 兩種寫法會對上。
- 我沒有抓取 UAX #15 的網頁,這部分的依據是實跑。

② wikilink 語法
- 一致。Obsidian 官方說明:`[[X#Heading]]` 取標題、`|` 改顯示文字、`[[X]]` 與 `[[X.md]]` 等價。出處:https://obsidian.md/help/links(舊網址 help.obsidian.md/links 轉到此)
- 官方頁沒講表格裡的 `\|` 轉義。`link_target("[[X\\|alias]]")` 回 `X\`,但官方沒承諾這種寫法,所以不算不一致。

③ `bisect` 與字串串接成本
- `_scope_marks_strip` 的 `shown()` 靠「隱藏區段由左到右、不重疊」這個前提。`_inline_hidden` 的合併步驟確實保證了這點。
- `bisect_right(starts, s) - 1` 加上檢查下一段,足以判斷有沒有重疊。
- 我沒有重新抓 Python bisect 官方文件,這條沒有出處網址佐證。

## 不一致的面

## W1 反引號區段判定與 CommonMark 不同(引用的是既有的 `_inline_hidden`,不是這輪新碼)
severity: minor
blocking: 否
file: `scripts/lumos:422-439`(`_inline_hidden`),這輪由 `_scope_marks_strip` 與 `_scope_marks_read` 的 `shown()` 與 `_scope_visible` 沿用。
引句:「hidden = _inline_hidden(line)[0]」

CommonMark 0.31.2 §6.1 的定義有兩點:
- 一段 code span 由一串反引號開頭,並由「長度相同」的反引號串結尾。
- 沒有配對結尾的反引號是字面文字,不隱藏後面的內容。

出處:https://spec.commonmark.org/0.31.2/#code-spans

`_inline_hidden` 只特別處理 1 個和 2 個反引號,沒處理 3 個以上。它還把「未閉合的反引號」當成「之後全部隱藏」。實跑結果:

| 輸入 | `_inline_hidden` 隱藏區段 | `_scope_marks_strip` 有剝掉標記嗎 | CommonMark 的結果 |
|---|---|---|---|
| ` ```x``` [scope:1] ` | (0,17),整行 | 沒有 | 標記在 span 外,看得見 |
| ` x `y [scope:1] ` | (2,14) | 沒有 | 孤立反引號是字面,標記看得見 |
| `` `a`` [scope:1] `` | (0,14) | 沒有 | 長度 1 和 2 不配對,全是字面,標記看得見 |

失敗場景:條款行寫了三反引號 span 或孤立反引號,後面接 `[scope:1]`。
- 工具認為標記被隱藏,於是不剝除、也不把它算成範圍回指。
- 新計劃的範圍覆蓋因此判「沒條款」而擋下。
- 作者在渲染結果裡明明看得到標記,卻被擋,這種誤擋是 UI 上看不出原因的。

這個偏差是 `_inline_hidden` 文件字串寫明的取捨:未閉合就整段截掉,偏保守。所以只標 minor;我也沒有任何已知的 `[scope:]` 在三反引號行上出現。

最嚴重 severity:minor;blocking 共 0 條
