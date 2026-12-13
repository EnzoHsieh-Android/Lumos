severity: clean

我找不到會出錯的輸入，所以沒有任何 finding。

## 實際驗證
- 在 repo 跑 `-k arch_template_csharp_context_rejects`、`_output`、`_shapes`，分別 24、110、48 條斷言全過。
- 我用臨時目錄的複本做變異實驗，沒有動 repo。把 M02 的「公開型別以外」排除條件拿掉後，夾具實跑會讓 M02 多紅。紅的情境有 `mod_catalog_uses_contracts` 與 `mod_tech_segment_event_ok`；`mod_orders_payments_as_is`、`mod_sibling_contracts_legacy`、`mod_tech_segment_aggregate_red`、兩個 typo 情境的紅集合也不再是預期值。所以那個條件有被 S4 到 S7 的 dotnet 實跑守住。我另外加的「公開型別帶同模組公開型別」情境在原版預期全綠，變異版紅 M02。
- 這些 dotnet 情境只有設 `LUMOS_ARCH_DOTNET` 才跑，預設測試不跑。計劃〈照實講的限制〉已寫明，不算新問題。

## 逐項判定（正確性鏡頭）
- **邊界輸入**：
  - 空字串、帶點號、不分大小寫重複、單給壞名字都在固定順序下正確回報，「至少兩個」排最後。
  - 模組名是另一個名字的前綴（Order 與 Orders）：樣式以 `(\.|$)` 收尾，不會誤中。
  - `--root` 帶點號：S8 驗證點號有跳脫。
- **例外與 None**：`contexts` 為空時 `_arch_tpl_args_error` 回 None；`sorted` 在判錯之後才做；android 給 `--context` 先被擋。
- **新舊互讀**：
  - 沒給 `--context` 時，四段產出與「拿掉 bizmod 塊」的產出逐字相同，只多一行 `bizmod=off` 的節點（S2 八種組合驗過）。
  - android 的 `derived` 為空 dict，不加 `bizmod`，也不受影響。
- **衍生資料**：Layers.cs 的 `Modules`、節點的模組清單、開關說明三處都由同一份已排序的 `contexts` 產生。
- **正規式**：
  - 成員樣式會中五個技術段與兩種位置，不會中 `OrdersX`、`ContractsLegacy`、`EventHandlers` 本身。
  - 公開樣式只中 `Application.<X>.Contracts` 與 `Domain.<X>.Events` 及其底下。
  - `--root` 與 `Modules`、`MemberPattern` 同名時，`using static` 在最內層命名空間先被找到，不會被根命名空間蓋掉。
- **驗收條款 S1 到 S8**：夾具情境與預期值表（過 28、29、30 與紅的規則）逐條對得上。

## 圖譜鏡頭
派工詞說固定席筆記沒附，所以只能判下列文件。
- **`csharp-arch-template`**：新增兩條 WHY 與規則數 27 的說法，跟程式一致。
- **`android-arch-template`**：「棧別表多 `derived`、`context_reserved` 兩欄、不比棧名」跟 `_arch_tpl_context_error` 一致。
- **`CSharp架構守衛_計劃`** 的 status 改 `done`：沒有衝突。
- **殘留段**：diff 沒有碰殘留索引，沒有殘留問答被換編號或改字。

最高等級:clean
