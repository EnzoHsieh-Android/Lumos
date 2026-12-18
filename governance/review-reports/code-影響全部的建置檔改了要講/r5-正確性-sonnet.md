severity: major

沒有附加段(LUMOS-LENS 寫明這次沒附固定席節點)。

程式修補本身沒有帶進新錯。出口移到名單前面這件事修對了,但新的測試守不住出口與名單之間的標點,見 F1。

**(1) 修補有沒有帶進新的錯**

我在複本裡造了 git 樹,對上一版 5aca66295 和這一版 a902ab61f 各跑 7 組輸入,每組用同一份腳本各跑一次。
- 7 組是只有建置檔且寫不進、同時有寫得進與寫不進的、建置檔加模組、13 支寫不進(超過顯示上限)、十支長路徑、三支長路徑、十支好檔加一支寫不進。
- `reason` 兩版的差別只在原因句的 `;` 與出口的位置、`、`/`;` 換成 `,`/`:`。
- 結果的鍵集合、`unlistable_build_files` 內容、「接下來」逐字相同,JSON 與「接下來」沒有受影響。
- 長路徑:十支很長的路徑時,上一版原因句被 4000 字截在名單中間,出口整句不見;這一版出口還在。這個修補有效。
- 擋下那一行實際印出時另有 2000 字的上限(`_say_block`),十支長路徑時出口在那一行本來就看不到,只有「接下來」讀得到。測試只釘 4000 字那一層,不影響正確性。

**(3) 被改掉的既有斷言**

- 被刪的是舊版 `got, orig = …; m._e2e_gate_block = lambda …; try/finally` 那段替身。
- 改成 `patch.object`,資料換成 `a`、`a-b`、`zz`。
- 照例檔排的序是 `a-b, a, zz`,照模組名排的序是 `a, a-b, zz`,兩種結果相反。斷言是變嚴,沒有放寬。
- 長路徑案例的路徑約 312 字元,加暫存目錄前綴遠低於 macOS 的 1024。檔名每段 24 字元。
- 原因句長度固定 4001,不隨暫存目錄長度變動,不會不穩。

**(2) 新測試守不守得住**

我在複本裡逐處改壞後跑 `t_e2e_gate_say_build_files`(複本在做完後已刪)。

全部翻紅的:
- 入口那一行 7 種:提交換成空字串、換成 `root`、`bfiles` 換成 `[]`、`hit` 換成 `{}`、`bfiles[:1]`、`bfiles` 反序、`bfiles` 換成 `list(found)`。
- `mods` 排序鍵 5 種:照例檔、反序、不排、照長度、(例檔,名)。
- 出口放回名單後面、整個拿掉。
- 我自己想的:
  - `bad` 的篩選:改成 `bfiles`、取反、反序。
  - `_e2e_shown(bad, …)` 換成 `bfiles`、單位換成「個」。
  - `unlistable_build_files` 不再帶出。
  - `_e2e_shown`:`>` 改 `>=`、切片加一、`共 N` 減一、顯示順序反轉。
  - 刪掉出口常數的條件句。
  - 拿掉「接下來」的出口那行。
  - 出口改成 `insert(0)`。
  - 拿掉 `_e2e_norm` 那條判斷。
  - 例檔改印模組名。
  - `uncovered_modules` 不排序。

照綠(存活)的:
- 出口與名單之間的 `:` 換成 `;`。
- `:` 整個拿掉(出口和第一支檔名直接黏在一起)。
- `,` 換成 `、`。
- 另兩條對 `t_e2e_gate_build_files`、`t_e2e_gate_buildsrc`、`t_e2e_gate_uncovered_module` 也照綠。
- 另外 `gate_code=classes[-1]` 對 `say_build_files` 照綠,但那不是這次修補碰到的行。
- 出口常數結尾多一個句號也照綠,常數與斷言共用同一個值,所以這一項不算缺口。

### F1 出口與名單之間的標點沒有任何測試守住
severity: major
blocking: 是——我實際改壞、測試照綠,算 major。

位置是 `scripts/lumos` 的 `_e2e_gate_uncovered_block`,該行為:`parts.append(f"其中這幾支的檔名或路徑設定不收(或收了也比不到)、兩張清單都寫不進去,{_E2E_UNLISTABLE_FIX}:{_e2e_shown(bad, '支')}")`。

重現方式:
- 把 `{_E2E_UNLISTABLE_FIX}:{_e2e_shown(` 的 `:` 拿掉。原因句會變成「…列進 e2e.app_dirs)root[1].gradle」,出口括號與第一支檔名黏在一起。
- 跑 `python3.14 scripts/test_lumos.py -k t_e2e_gate_say_build_files`,結果 63 passed / 0 failed。
- 同樣的改壞跑 `t_e2e_gate_build_files`、`t_e2e_gate_buildsrc`、`t_e2e_gate_uncovered_module` 也全綠。
- 把 `:` 換成 `;`,或把 `,` 換成 `、`,同樣全綠。

原因:
- 新的長路徑案例只比 `r.index(FIX) < r.index("f0[1].gradle", …)`,只看兩者的先後。
- 「出口與名單之間用 `:` 分隔」這個版面事實沒有逐字斷言。
- 整個修補移動的就是這個版面,最該守的反而沒守。

引句:「其中這幾支的檔名或路徑設定不收(或收了也比不到)、兩張清單都寫不進去,{_E2E_UNLISTABLE_FIX}:{_e2e_shown(bad, '支')}」
引句:「r.index(m._E2E_UNLISTABLE_FIX) < r.index("f0[1].gradle", r.index("寫不進去"))」

### F2 筆記裡一句括號掛錯了位置
severity: minor
blocking: 否——文件措辭問題,不影響程式行為。

位置是 `影響全部的建置檔改了要講_計劃.md` 的〈擋下訊息〉:
- 原文是「結果另帶 `unlistable_build_files`(有寫不進清單的檔)時才多印出口那一行(既有的「主線已經把它列進設定:git merge <主線>」)」。
- 後面那段括號原本在講合主線那一行。
- 修補把子句重排後,括號讀起來像是在說明「出口那一行」。
- 實際上程式是 `_cl_say_e2e_uncovered` 的 `if rep.get("unlistable_build_files")` 多印出口、合主線那行照舊每次都印。

引句:「結果另帶 `unlistable_build_files`(有寫不進清單的檔)時才多印出口那一行」

**逐項核對引句**

引句:「出口寫在名單前面:名單很長時整句會被輸出上限截掉尾巴(_out_clean),截到的要是名單、不是出口(代碼審 r4)」
- 我核對過:
  - 十支長路徑時,`reason` 在 `_out_clean` 預設 4000 字處被截。
  - 截斷點落在第二份名單中間。
  - 出口整句還在。
  - 上一版同一輸入裡出口被截掉。

引句:「_e2e_gate_uncovered_block(hit, bfiles, sha)」
- 我核對過入口三個參數各換掉都會讓 `t_e2e_gate_say_build_files` 翻紅。
- 提交用 `rev-parse HEAD` 與 `d["commit"]` 比,走的是真實判定。

引句:「check("S4 模組段:照模組名排、各附自己的例檔", got.get("uncovered_modules") == ["a", "a-b", "zz"]」
- 我核對過這組資料能分出排序鍵(`a`、`a-b`、`zz` 與例檔順序相反)。
- 照例檔、反序、不排、照長度四種排法都會紅。

佐證:
file: `scripts/lumos:27181`——`_say_block` 把擋下那一行截在 2000 字,原因欄位本身是 4000 字(`_out_clean` 預設)。
file: `scripts/lumos:105787`——`_cl_say_e2e_uncovered` 沒被這次修補動到,「接下來」逐字不變。

最嚴重等級 major,blocking 共 1 條。
