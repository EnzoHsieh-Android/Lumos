severity: minor

我只做了靜態對照,沒有實跑。依 diff 全文逐條比對 spec,另查了 `scripts/lumos` 的上下文。沒建臨時目錄,也沒刪任何東西。

## 縮水

## S7 判讀材料的觀測行省略了補法與重跑指令
severity: minor
blocking: 否

`_choice_infect_obs(..., cmd=False)` 讓判讀材料那一行拿掉「(choice-kill --only <檔>:<行> 補)」和「(重跑 choice-kill)」。`t_choice_layer_template` 要求材料不含處置提示,這是實作者的取捨。
- 位置:diff 的 `_choice_infect_line(cmd=False)`,以及 `_choice_layer_items_md` 的 `_choice_infect_obs(sc, segs, xs, cmd=False)`。
- 影響:判讀代理看到的「還沒觀測」「觀測過期」少了括號補法。事實本身(沒觀測、過期)仍有。
- ⚠ 交編排者:spec 自身衝突。〈範圍〉3 說材料「附同一行當事實」,預期值表 S7 也寫「還沒觀測(choice-kill --only … 補)」。〈範圍〉1 的 `_choice_layer_item_md` 註解又說材料不含處置提示。判不準,請裁。

引句:「判讀材料每個存活附同一行當事實。帳上沒有對得上的 `infect` 事件時印「觀測:還沒觀測(choice-kill --only <檔>:<行> 補)」。」

## 未實作

無。

## 多做

無,沒找到 diff 裡有行為變更而 spec 沒對應的地方。以下改動都能對回 spec:
- `_choice_compile_suspects(cap=None)` 對應〈用詞〉觀測式編不過「嫌疑超過上限整組不觀測」。
- `_kill_merge_pre` 與 `_kotlin_str_lit` 的抽出,對應〈用詞〉寫檔、編譯與還原、可觀測的存活 ⑦、觀測式。
- HELP_WHEN 與 argparse 的 `--no-infect` 說明,對應〈範圍〉2。

## 已實作(逐條與〈範圍〉〈用詞〉機制)

- **S1** 已實作:`CHOICE_KILL_HINTS` 七類,`_choice_hint_problems` 檢查缺類、多類、空白值,`choice_tables` 輸出 `hints`,問題併入 `probs`。位置:check.py 三個 hunk。
- **S2** 已實作:
  - `_choice_hint_lines` 與 `_choice_boundary_hint`,另一邊代入 N、N+1、N-1,依型別範圍篩,照左右位置算,字面值用 ASCII 正則,另一邊是識別字時印「A = v」。
  - 順序是存活行、為什麼、怎麼殺掉它、觀測、範圍項,為什麼欄空時提示照印。
  - ⚠ 小差異:建議輸入接在「怎麼殺掉它」同一行(以「;」分隔),不是另起一行。預期值表只比對子字串,`_cks_after` 三種略過行也對得上,應無影響。
- **S3** 已實作:
  - `_choice_infect_elig` 的 ①②③④⑤⑥ 全有。⑤ 排在 ④ 前面,註解說明理由,結果等價。
  - ⑦ 由 `_batches` 呼叫 `_kill_merge_pre`,名稱檢查沒過記「測試名不能合併」,指令過長記「指令太長」;平台組能否編譯與合併由 `plat_ok` 判。
  - 跨平台組、沒有測試經過都有。
  - 全部不可觀測時 `_infect_run` 在 `not ok` 就 return,不呼叫 guard kill。
- **S4** 已實作:`_read` 與 `_call`。D 行判 infected、R 行判 same、都沒有判 unreached,不認得的行略過,檔不見、超過上限、非 pass 各有對應原因,紅的對得到本批名字就移出重跑一次。
- **S5** 已實作:`_apply`、`_solo`、`_compile_why`。只拿掉單獨也紅的,其餘重編;重編仍紅、嫌疑超過上限或錯誤對不回則整組記「觀測式編不過」。
- **S6** 已實作:
  - `window_left` 與 `_InfectCompile.cap` 都以 60 秒為門檻。
  - 被時窗砍掉記「時間不夠」,`_CHOICE_INFECT_CALLS_MAX=6` 超過記「呼叫次數上限」。
  - 批與批之間、重跑前都重新檢查時窗。
  - `infect_secs` 放在 run 事件。
- **S7** 已實作(除上述縮水):
  - same、infected、unreached、unobserved 的文字與 spec 逐字一致。
  - 過期判斷同時比對 `new_sha` 和 `tests_sha`,只印「觀測過期」,沒有事件印「還沒觀測」。
  - 第 4 層另加句有 infected、same、其餘三種,對應 `_CHOICE_INFECT_L4` 與 `_CHOICE_INFECT_L4_NONE`。
  - infected、unreached 會換提示句且不印建議輸入。
  - 印在四處(choice-points、判成存活的兩處、存活清單)加判讀材料,判成存活的兩處不傳 `infect`。
- **S8** 已實作:`cmd_choice_kill` 的 `kr.infect_on = not no_infect and env != "1"`,run 記 `infect off`,帳上舊觀測照印。`--no-infect` 已接進 argparse 與 `_main_choice_cmds`。
- **S9** 已實作:
  - 判殺掉被中斷時 `_choice_kill_infect` 把狀態設 interrupted,不呼叫 `infect()`,所以不寫事件;rc 2 由既有的 `kr.interrupted` 帶出。
  - 觀測途中收到第一個訊號時,`_infect_guard` 回傳 True,不寫事件。
  - 總時限到時 window ≤ 0,可觀測的行記「時間不夠」。
  - 例外由 `except Exception` 補記「觀測程式例外」。
  - HEAD 變了全記「HEAD 已變」。
  - 還原失敗在 `run()` 補記「還原失敗」。
- **S10** manual:`_choice_infect_expr` 產生的 Kotlin 與 spec 觀測式逐字對得上(先 R、再壞版、最後原版,`putIfAbsent`,鍵是字面值,例外原樣丟回)。我沒有 Kotlin 編譯器,實跑重跑紀錄要人補。
- **S11** 已實作:`_batches` 依測試集合分批;只讀本批編號。
- **S12** 已實作:
  - `_choice_ledger_aux`、`_CHOICE_INFECT_TYPES`、種類白名單、`LOOP_NOT_CLOSE_EVENTS`、`_GOV_FIELD_TYPES`、`_gov_row` 白名單、`_gov_choice_count_infect`、`_render_gov_choice_infect` 都登記了。
  - 沒有 infect 事件時不印觀測那一行。
  - 同一提交的每一筆事件都計數。
- **S13** 已實作:`_choice_node_info` 以位元組位移換算成字元位移,並在 `_choice_infect_elig` 驗證 `old[:ns]+node_new+old[ne:]==new`。
- **S14** 已實作:`source=_CHOICE_KILL_GATE`、`prep_only=True`、`redirect_stdout`;沒進準備的存活補記「平台組沒進準備」。
  - ⚠ 差異:`on_row=bad_rows.append` 收了錯誤列,但 `bad_rows` 沒被使用,改靠「沒回報者一律補記同一原因」。結果與 spec 等價。
- **S15** 已實作:`_present` 重讀目標檔,缺編號記「觀測式沒套上」;`mstate["unsure"]` 非空時 `_batch_gate` 回 stop,整組記「修改時間沒錯開」;重疊記「跟其他觀測重疊」。
- **S16** 已實作:`_choice_infect_tests` 以 `p["order"]` 為底,條款經過且 keep 多於 pass 時與 pass 取交集,再拿掉 abort。

## 〈範圍〉〈用詞〉裡沒落到條款的機制

以下都已實作:
- 觀測時點(`_choice_kill_report` 在 `secs` 之後、寫 run 事件之前,`infect_secs` 另記);只收 `p["done"]` 且 `verdict=="survived"`,`finish` 與依覆蓋判兩處都存了 `p["verdict"]`。
- 歸因分批與排序(存活數由多到少、同數依定位)。
- `unobserved` 原因表三類齊全(資格 10、時間與環境 5、套不上 8)。
- 帳的讀寫登記全登齊。
- infect 事件欄位:`tests_sha` 不帶前綴,`token` 用 `secrets.token_hex(8)`,`infect_tests` 取 20 個並交 `_gate_event_fit`(list_key)。
- 寫檔、編譯與還原的共用核心 `_KillCompileCore`,觀測式編綠後一直套著,最後在 finally 一起還原。
- 觀測編譯不計入編譯預算。
- 單平台組限制、`LUMOS_SKIP_CHOICE_INFECT` 只認 `1`。
- `_choice_pick_iter` 帶 `node_s`、`node_e`、`node_old`、`node_new`、`operands`、`anchor`。
- 測試檔中 S1 到 S9、S11 到 S16 的測試函式都在,`_ck_env` 預設加了 skip,觀測測試各自拿掉。

⚠ 判不準,交編排者:`gov --stats` 的「觀測後被殺掉」三組(same、infected、沒觀測)。實作把「沒觀測」對應成 `unobserved`,`unreached` 沒進任何一組。spec 的字面是「三組」,也可能意指 `unreached` 併入「沒觀測」。實作與字面一致,不算縮水,列出供裁。

縮水+未實作共 1 條;最嚴重等級 minor;blocking 共 0 條
