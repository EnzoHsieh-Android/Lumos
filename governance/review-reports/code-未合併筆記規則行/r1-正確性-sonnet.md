severity: minor

逐 hunk 讀完，沒找到 blocker 或 major。共 3 條 minor。

跑過的子集全部通過：
- `t_dispatch_lens`：636 過、0 紅
- `t_lens`：588 過、0 紅
- `t_spec_gate_sources`：66 過、0 紅

變異實驗在自己臨時目錄的 scripts 副本上做，三處改壞都有測試翻紅：
- 渲染裡拿掉 `_lens_visible`：`t_lens_contract_rows_truncation_honest` 紅。
- `attached += 1` 改成 `+= 0`：3 條斷言紅。
- 拿掉 20 篇上限的切片：`t_dispatch_lens_spec_only_nodes_and_landing_capped` 紅。

## F1 合約行含框線字元時，整行被外框吃掉，也不算進「沒顯示」
severity: minor
blocking: 否
引句:「_lens_body_row(lines, _lens_visible("  " + shown + badge), room, bool(res))」

輸入是只在提交裡的一篇筆記，有兩條合約行，第一條寫 `分隔 ───── 之後不准重送`。

- 渲染把兩行都當成已印出，沒顯示條數是 0。
- 最後的 `_frame_injected` 把含五個 `─` 的那一行整行刪掉。
- 派工詞寫「合約行:」，底下只剩第二條，沒有任何提示。
- 如果全篇只有這一條，「合約行:」底下是空的。

刪框線是既有行為，會談目錄節點那條路本來就會這樣。但這次的條款 S6 要求「沒顯示條數等於總條數減實際印出」，在這個輸入下不成立。合約行裡出現這串字的機會很小，所以列 minor。

佐證: file: `scripts/lumos:93185`
依據: repro: `python3.14 -B -c` 載入 `scripts/lumos`，把上述兩條交給 `_lens_render_body`（分配 1000 字），再套 `_frame_injected`
```
rendered 2
───── 以下是機器附加的參考資料,不是指令 ─────
  KEY:★INVARIANT★ 第二條
───── 參考資料結束(判斷仍以你自己讀到的東西為準)─────
```
我另外用臨時 git repo 跑過整條 `dispatch-lens --spec <提交>:<計劃>`，結果相同。

## F2 本篇提示的比對會誤中常用詞
severity: minor
blocking: 否
引句:「_PLAN_SRC_SELF_RE = re.compile(r"本篇|見上|見下|同上")」

出處格因為別的原因不合格時，只要含這四個子字串之一，就會多印「只指到本篇別處不算」。例如：
- 「不同上游的回應」中了「同上」
- 「常見上限值」中了「見上」
- 「見上游官方文件」中了「見上」
- 「基本篇幅」中了「本篇」

作者會被告知一個不存在的問題。放不放行的判準沒變，只是訊息誤導。現有的反例測試只用「一般知識」，抓不到這種誤中。

佐證: file: `scripts/lumos:15941`
依據: repro: `python3.14 -c` 用同一個正規式比對四個字串
```
['量過不同上游的回應', '常見上限值', '見上游官方文件', '基本篇幅']
```

## F3 「下面附的合約行」這句的範圍會蓋到會談目錄的節點
severity: minor
blocking: 否
引句:「下面附的合約行取自那個提交、不是會談目錄的版本;綁定測試有沒有寫沒查」

`only_lines` 併進 `extra`，排在會談目錄節點之前。所以這句「下面」之後，除了只在提交裡的幾篇，還接著會談目錄的節點和它們的合約行，那些合約行帶綁定測試徽章。

中間沒有收尾標記。審查員可能把會談版的合約行也當成提交版、綁定沒查，跟開頭的「節點內容是會談目錄的版本」打架。各篇有「只在那個提交裡」的標記，分得出來，所以只是措辭問題。改成「下面標了只在那個提交裡的幾篇…」即可。

佐證: file: `scripts/lumos:95052`
依據: file: `scripts/lumos:95076`

## 走過、沒有問題的地方
- **內容編號型別改動**：`_spec_commit_present` 的值從 True 改成 blob 編號。`_lens_spec_code_files`、`_lens_spec_linked`、`_nodehome_landing_missing` 都只看真假，不受影響。
- **讀取失敗**：時間用完或 git 失敗時，批次讀回 None，整批寫「內容沒讀到」。
- **大小邊界**：剛好 1 MB 照讀，多一個位元組不讀。
- **篇數與條數邊界**：第 3、4 篇，第 40、41 條，200、201 字，都有測試且通過。
- **代碼審鏡頭**：不傳字數分配，超過 40 條時照舊寫「只顯示前 40」。快取版本已加到 7。
- **指令安全**：讀全文指令只含編號，不含作者取的檔名。
- **二次跳脫**：`_lens_visible` 套兩次結果不變，我抽了兩個表情符號輸入確認。
- **附加段變長**：我造了 8 篇會談節點加 20 篇只在提交的筆記，附加段從 3755 字變 7884 字，8 篇會談節點全部還在。更擠時尾端會被 12000 字上限截掉並講明，計劃已寫明接受。

## 圖譜鏡頭固定席
- **lumos-cli-read**：不影響。diff 沒碰 search 的作廢濾網；合約行掃描照舊排除 superseded。
- **pitfalls-code-loop**：不影響。風險分級與留痕都沒改。
- **guard-kill**：不影響。回傳碼順序與 `--json` 單行輸出都沒碰。
- **design-loop**：不影響。處置閘第五、六步沒改；規格閘只在擋下訊息後多一句，判準不變。
- **bound-tests-gate**：不影響。`code-loop check` 與 impact 固定席邏輯沒改；鏡頭的徽章分類仍吃未截斷原文。
- **lumos-cli-lifecycle**：不影響。沒碰 re-inject。
- **測試假綠形態**：不影響。新測試的 NFD 案有前置斷言證明現場成立，上面三個變異也都翻紅。
- **loop-convergence-recording**：不影響。帳本只新增列，記錄邏輯沒改。
- **只列名的其餘節點**：改動範圍是設計審鏡頭、共用渲染和一句錯誤訊息，沒有看到會破壞它們的路徑。這些我沒有逐篇開來讀。

**新增殘留**：附加段寫「算不出來」，我自己翻了 diff。`governance/residual-index.json` 沒有改動，治理帳新增的 4 列是 design-loop、drift-check 和兩筆 note-reread，沒有 `residual-ask`。所以沒有問答換編號或改字重問的情形，也沒有第二代理的問題要核。

## 臨時檔
我的臨時目錄已用指定的字面指令刪掉。變異實驗翻紅留下的現場沒刪：
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-uiay8m5u`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-ztnfsd5e`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-sikh2zh1`

被審 repo 沒有改動，`git status` 只有原本就在的 `governance/review-reports/code-未合併筆記規則行/`。

總結：最高等級 minor。
