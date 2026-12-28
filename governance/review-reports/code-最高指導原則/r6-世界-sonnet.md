severity: minor

## F1 抄本比對的標籤與實體式子比規格窄的地方、也有比規格寬的地方
severity: minor
blocking: no
依據: file: `scripts/lumos_tests/test_guiding_principle.py`(`_gp_flat`)
引句:「return re.sub(r"<[^<>\n]{1,40}>|&#?\w{1,8};|\\[nrt]|[\W_]+", "", text)」
載入函式實測,原話中間夾超過 40 字的樣式標籤、跨行的標籤或名稱超過 8 字元的具名實體時,抄本比不出來;整句原話用半形角括號包住時,因為不要求 `<` 後面接英文字母,整句會被當標籤刪掉,一樣比不出來(夾短標籤的對照組比得出來)。建議改成只認以英文字母或 `/` 開頭的標籤(可含換行、不設 40 字上限),實體交給標準庫 `html.unescape` 後再壓平;依據是 https://spec.commonmark.org/0.31.2/ 與 https://html.spec.whatwg.org/multipage/syntax.html 。

## F2 少數寫法裡,註解掉的內容仍被當成看得見
severity: minor
blocking: no
依據: file: `scripts/lumos:17568`(`_plan_sources_uncomment`)
引句:「return "".join(ln + "\n" for _no, ln in mod._visible_lines(mod._note_lines(mod._plan_sources_uncomment(text))))」
直接載入函式實測,有幾類寫法在規格上看不見,守衛卻照樣算有寫:註解裡帶落單的圍欄記號而後面還有註解(守則整段檢查回空清單)、清單項或引用區塊裡的跨行區塊註解(指路連結檢查)、以及檔首帶 BOM 的註解。這些在五支目標檔裡目前都沒有出現,平常也少這樣寫,所以列 minor;若要收,應改在共用那支(先認註解區塊、再配圍欄,並剝掉容器前綴),或在函式說明裡把這幾類記成已知限制。依據是 https://spec.commonmark.org/0.31.2/ 的 HTML 區塊第 2 型與容器區塊。

## 兩題查證結果

**第 1 題(HTML 標籤與實體)**

| 來源 | 原文摘要 | 對照結果 |
|---|---|---|
| https://spec.commonmark.org/0.31.2/ (6.6) | "A tag name consists of an ASCII letter followed by zero or more ASCII letters, digits, or hyphens" | 不合:式子不要求英文字母開頭,見 F1 |
| https://html.spec.whatwg.org/multipage/syntax.html | "start tags must be closed by a U+003E GREATER-THAN SIGN character (>)" | 式子多加了 40 字與不得換行的限制,我讀到的摘錄沒有這種限制 |
| 同上(字元參照) | "The name must be one that is terminated by a U+003B SEMICOLON character (;)" | 要分號這點相合;名稱長度上限 8 會漏掉較長的具名實體 |

- 短標籤、`<br/>`、`&nbsp;`、數字與十六進位實體的常見長度都涵蓋得到。
- 「內文被吃掉而黏在一起造成誤報」:沒找到合理的例子。要誤報,得讓原話的兩半剛好被一段可刪內容隔開。

**第 2 題(註解與圍欄)**

| 來源 | 原文摘要 | 對照結果 |
|---|---|---|
| https://spec.commonmark.org/0.31.2/ | 第 2 型起點 "line begins with the string `<!--`",終點 "line contains the string `-->`" | 頂層寫法相合;容器內與交錯圍欄的情形見 F2 |
| 同上(圍欄) | "If the info string comes after a backtick fence, it may not contain any backtick characters." | 主程式不查這條。常見結果是誤紅,屬已知限制 |
| https://code.claude.com/docs/en/memory | "Block-level HTML comments (`<!-- maintainer notes -->`) in CLAUDE.md files are stripped before the content is injected into Claude's context." | 支持這次的方向:CLAUDE.md 裡包進區塊註解的守則,AI 讀不到,判成沒寫是對的 |

- 守則整段以 `###` 標題開頭,行中起頭的跨行註解跨不過標題,所以函式說明裡那條刻意偏離規格不影響守則整段檢查。
- 指路連結理論上受那條偏離影響。那是函式說明明寫的取捨,不另列發現。

## 可借用
- 用 `html.unescape` 解實體,不必自己寫式子。
- JSON 檔若以 `\uXXXX` 存中文,現在的壓平比不出來。可以對 `.json` 先解碼字串值再比。
- Obsidian 的 `%%` 註解目前算看得見。圖譜總索引若會用到,可以一併認。

## 未查到的
- CommonMark 6.6 的屬性與 HTML 註解完整定義,抓回來的摘要有截斷,我沒有拿截掉的部分當依據。
- 沒有查 GitHub 實際渲染 BOM 開頭註解的行為,F2 的 BOM 那一項只有函式實測。
- 依指示沒有跑測試,只直接載入函式試輸入。臨時目錄已刪除,沒有改動 repo。

一行總結:最高等級 minor(兩條,都不擋)。
