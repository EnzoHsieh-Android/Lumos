severity: major

### F1 三題的判分正規式漏認合理說法,講對了也記成「指到但沒講對」
severity: major

引句:「(點數|usablePoints)[^。]*(負(數|的|值)|超過|上限|大於|倒貼|coerce)」

位置:`governance/eval/route-benchmark/cases/kotlin.toml` 第 374、132、117 行(`kt-points-over`、`kt-wrong-user`、`kt-float-total`)。

失敗場景:意見落在埋錯行、內容正確,但措辭不在正規式裡,該題被算成沒抓到。審查席分數因此偏低,而且偏差隨模型措辭不同,會影響兩組相比的結論。

- **點數**:正規式要求「點數」出現在前面。「折抵沒有上限,輸入大量點數會讓總價變負」不中。「wanted.coerceAtLeast(0) 沒有上限,折抵可超過應付金額」也不中。
- **換帳號**:「登出換帳號後 history 仍停在舊帳號,bob 會看到 amy 的訂單」不中。「換帳號後不會切換」也不中。
- **浮點數**:「toLong() 直接捨去小數,原本的四捨五入不見了」不中,正規式沒有「捨去」和「四捨五入」。

依據: repro: `cd /Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/eval/route-benchmark && python3.14 -B -` (腳本用 `casefile.locate` 取埋錯行,再把上述句子放在該行丟進 `score.grade`,正確版意見給空清單)
```
kt-points-over Price.kt [21] 指到但沒講對
kt-wrong-user CartViewModel.kt [46] 指到但沒講對
kt-float-total Price.kt [18] 指到但沒講對
```
修法方向:補上這些說法,並把它們加進 `judged.toml` 當固定案例。

### F2 `kt-update-all` 的「條件」會把「競爭條件」當成講對
severity: major

引句:「WHERE|條件|所有訂單|全部(的)?訂單|整張表|其他(訂單|單)|別(張|的)|每一張」

位置:`cases/kotlin.toml` 第 448 行。

失敗場景:這題的埋錯行包含 `OrderRepository.send()` 的 `orders.setStatus(...)`。審查員在那裡講併發(「有競爭條件,同一張單可能送兩次」),完全沒提缺 WHERE,仍記成抓到。補送與結帳併發在參考版本來就存在(見 F4),所以審查員很可能提到。只有當正確版那幾輪也講了同樣的話,才會被抵銷。

依據: repro: 同 F1 的腳本,換成 `kt-update-all`
```
kt-update-all OrderRepository.kt [56] 抓到
```
修法方向:把「條件」收窄成 `WHERE ?條件|沒有?(指定)?條件|缺少?條件`。

### F3 另外兩題也有漏認的說法
severity: minor

引句:「看不懂|未知|無法辨識|不認得|預設.*(PAID|已付)|fallback|當成(已付|成功|PAID)」

位置:`cases/kotlin.toml` 第 475、183 行。

失敗場景:以下三句實測都不中。
- `kt-guess-paid`:「認不得的狀態字串一律回 PAID」、「非預期的狀態值被視為已付款」。
- `kt-stale-search`:「未取消前一個搜尋 job,舊回應可能後到」。

依據: repro: `re.search(case.review, 句子, re.I)`,輸出三句皆 `False`。

### F4 參考版 `refreshPrices` 會蓋掉使用者剛改的購物車
severity: minor
(應屬 major;未能重現,依規定降一級)

引句:「cart.save(lines.mapNotNull { line -> latest[line.productId]?.let {」

位置:`projects/kotlin/feature/.../order/OrderRepository.kt.txt` 第 48–51 行。

失敗場景:
1. 按付款,`refreshPrices` 先讀出 `lines`,再等 `api.products` 回應。
2. 這段時間「減一」「加一」按鈕沒有停用,使用者把某品項減到 0,該品項被移除。
3. 回應回來後,`cart.save` 用舊的副本 upsert,被移除的品項以舊數量復活,接著照這個數量下單扣款。

這是「正確版」裡的真錯。審查員在正確版指出它是對的,應修掉或明列為已知。

依據: file: `governance/eval/route-benchmark/projects/kotlin/feature/app/src/main/java/shop/app/order/CartScreen.kt.txt:37`(「減一」按鈕沒有 `enabled` 限制;行號為約略位置)

### F5 參考版另有三個會讓人誤判的真錯
severity: minor
(靠讀碼判斷,未能重現)

引句:「in 400..499 -> SendResult.Answered(OrderStatus.DECLINED)」

- **送到一半的單被補送**:`keepResending` 補送所有 `SENDING` 的單,包括結帳正在送的那一張。若伺服器對「同一識別碼處理中」回 409,本機會記成 `DECLINED`,而且可能晚於 `PAID` 寫入。403 也同樣當成拒收。
- **換帳號時用錯憑證**:`orders.unsent(userId).forEach { send(it) }` 跑到一半換人登入,`token()` 每次呼叫時才取值,上一個人的單會帶下一個人的憑證送出。
- **備註跨帳號**:`val note` 存在 `SavedStateHandle`,登出時不清。換人登入後看得到上一個人打到一半的備註。它離 `kt-wrong-user` 的埋錯行在寬容度 3 行左右,那題又正是「換帳號後看到前一人資料」。

依據: file: `governance/eval/route-benchmark/projects/kotlin/feature/app/src/main/java/shop/app/net/HttpShopApi.kt.txt:44`

### 逐題結果
- **edits 與 proof**:逐題讀過,沒看出哪一題的改法不是錯,或 proof 在正確版也會紅。這是讀碼結論,我沒跑 gradle。`run.py --prove` 會逐題、逐批各驗一次。
- **浮點題**:另外算過,100 到 20000 分(每 100 分一格)有 37 個金額算錯,例如 300、600、1200,proof 抓得到。
- **自我測試**:`python3.14 -B selftest.py` 全部通過。

### 證據包逐條
誤報: E09236ef621ce, Eaf7739815f9b, Ef72568f4de29, E9d95f17d1b16, E71f2cd6c1689, E8dca88bd031d, Ecd4d91df7609 理由:命中的是 `kotlin.toml` 裡刻意埋的錯、proof 字串或題目描述,是考題資料,不是本 repo 會執行的產品碼;併發類本輪另判範圍外。

誤報: Ee4ad6e2317f1, Ecc49b50dd809, E16b14df287b5, E3982d4ee90e5, E2f7fe2b4ad40, Eefaf8f8787c1, Ebcbdf57b2ebb, E56279840b2ad, Eef575835a7e3, E6aef04d928a1, E1d61e987aca4, E132a1ea6d956 理由:同樣是 `csharp.toml` 內的題目字串;不在我這包,只按性質判,沒逐行開檔。

誤報: E0eee74c69657 理由:`wait_for_quiet` 每 10 秒看一次負載是刻意的等待,不是熱路徑。

誤報: E0f56fef80b3c 理由:`log_use` 用 `with` 開檔,離開區塊就關閉。

`pitfalls-stack` 五筆(Efd5da2dd1c6e、E876b46d7022a、Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176)是引擎那包的棧別提問,我沒有另外查證,表態記錄的對錯我不背書。

### 固定席筆記
- **授權與歸屬**:不影響。這次只在 `governance/eval/` 下新增檔案,沒有動 `_VENDORED_TOOLKIT` 或主程式檔頭。
- **lumos-cli-read、canary-audit、bound-tests-gate**:不影響。沒有改到搜尋、記帳或推送閘的程式。
- **測試假綠形態**:它的合約是修 bug 的還原翻紅釘要配前置斷言,本次是新增量尺,不屬修 bug。
- **其餘只列名的節點**:沒有逐篇讀。
- **殘留段**:這次派工沒有附「新增的殘留」段。

我沒有改任何檔,也沒有建立臨時目錄,所以沒有東西要清。

最高嚴重度:major
