severity: clean

這是修補差異(r2-repair.patch)的架構對齊審查。我找不到跟專案既有做法不一致、或引入第二種做法的地方。

**逐項核對**

- **整名少列(`_spec_path_said`)。**
  - 尾註 `…(這一行放不下,後面 N 支沒列)` 用「…(說明)」收尾,跟既有的 `_LENS_NAME_CUT = "…(截斷,原長 {n} 字)"` 同形。
  - 用詞「沒列」跟 `另有 M 篇落點沒列` 一致。
  - 每個名字仍走 `_lens_spec_names_line` 與 `_lens_author_name_show` 這個唯一出口,沒有另寫一套名字輸出。
  - 先在開頭放「(共 N 支,列前 20 支)」、行尾放「放不下」兩種省略說明,對應兩種不同原因:名字數上限和字數上限。`_spec_path_over_line` 與 `_spec_path_unknown_line` 兩處都是這個分工,結構一致。
  - 引句:「`整行放不下時以整個名字為單位少列:標記成對、跳脫不切半、名字那段不超過 1500 字、寫明幾支沒列`」
- **`./` 前綴。**
  - `_spec_path_unknown` 的 `while body.startswith("./"): body = body[2:]`,跟 `_secev_norm_uri` 的 `while s.startswith("./"): s = s[2:]` 是同一個寫法。
  - 不重用 `_posix_norm`:它用 `normpath`,會把 `a/./b` 與 `..` 改寫成合法路徑。這個函式要保留「`..` 與路徑中間的 `./` 不認」,計劃與函式說明都寫了。
  - 這點跟 `_spec_commit_path_bad` 說明裡「不復用 `_posix_norm`,正規化會改寫」的取捨相同。
  - 三條正規式把 `./` 放在擷取組外面,是 `_spec_path_res` 內的局部改動,形狀仍寫死在同一處。
  - 引句:「`開頭的 ./ 先去掉再判(幾層都去;跟 _spec_path_res 一致:./<認得的開頭>/… 那邊會收,這裡不列;./<認不得的>/… 列成不帶 ./ 的寫法)`」
- **`dirs` 選填參數。**
  - `cmd_dispatch_lens_spec` 的 `dirs=None` 搭配 `if dirs is None: dirs = _spec_path_dirs(root)`,跟同函式既有的 `read=None`(`rd = read if read is not None else ...`)是同一種「外層算好傳進來、沒傳就自己算」。
  - 外層 `_dispatch_lens_spec_with_arch` 讀完計劃就算一次,傳給鏡頭與目標架構段;`rd.get("root")` 為空時傳 None,讀失敗時鏡頭本來就提前回傳。
  - 沒有新增跨層呼叫。接手視圖(`scripts/lumos:106080`)是另一個指令入口,自己算一次,跟既有設計一致。
  - 引句:「`dirs:外層已經算過認得的開頭清單就傳進來(同一次指令只列一次專案根)`」
- **`nfc()`。**
  - 新增程式裡 `_nfc_rel_under` 與 `_spec_path_unknown` 都改用共用的 `nfc`(`scripts/lumos:454`)。
  - 我用 `git diff 1e7ca6e..ad396c6 -- scripts/lumos | grep '^+' | grep unicodedata` 查過,新增的行裡沒有別處直接寫 `unicodedata.normalize("NFC", …)`。
  - 檔內剩下的直接寫法(14222、14516、15444 等)都是既有程式,不在這次差異裡。
- **互相指路說明。**
  - `_note_reread_srcset_cuts` 與 `_srcset_test_dir_cands` 的說明寫明兩邊切點相同、取法不同(`parts[:i]` 對 `parts[:i - 1]`),也寫了不用 `_gradle_module_of` 的理由。
  - 我對照 `_srcset_near_mods`(`scripts/lumos:30926`,取 `parts[:i - 1]`)與 `_note_reread_srcset_cuts` 的實際程式,說明與程式相符。
  - 這屬於「同一件事兩種取法,說明裡講清楚為什麼」的既有做法,理由寫出且查證成立,不算第二種做法。
  - 引句:「`第一格留到 src 為止(parts[:i]),因為候選測試檔要逐段比到 src;測試骨架那邊(_srcset_test_dir_cands、_srcset_near_mods)只要模組名`」
- **新增測試。**
  - 暫時換掉模組函式的寫法:同一個函式 `t_spec_path_shared` 裡本來就同時有 `patch.object(m, ...)` 與直接賦值加 `finally` 還原,這次新增的 `counting` 用前者,跟既有一致。
  - 符號連結:檔內已有 `os.symlink`(例如 `scripts/test_lumos.py:20965`),新案例建完就 `unlink`。
  - 建專案輔助:沿用 `_spd_root`、`_spd_plan`、`_nh_repo`、`_nh_file`、`_lr_lens`、`_lr_repo`,清理走 `roots` 加 `shutil.rmtree`,沒有另起一套。
- **說明文字落點。**
  - 計劃、Issue、`gradle模組認法`、`派工鏡頭` 的改動都寫在 `about_code: scripts/lumos` 的家節點裡。
  - 節點內提到的 `_srcset_*`、`_spec_path_*` 是函式名,不是別人的檔路徑,沒有違反「每支檔有家」。

**四問**

1. 分層與依賴方向:對齊。`dirs` 由外層往內傳、沒有反向或跨層直呼,對照同函式的 `read=`(`scripts/lumos:88740` 一帶)。
2. 命名與錯誤處理:對齊。`dirs` 與既有 `dirs` 參數同名,尾註措辭對照 `_LENS_NAME_CUT`(`scripts/lumos:88205`),錯誤路徑(讀不到計劃)回傳碼不變,測試有釘 `rc_bad == 2`。
3. 第二種做法:沒有。去 `./` 對照 `_secev_norm_uri`(`scripts/lumos:10357`),NFC 走共用 `nfc`(`scripts/lumos:454`),名字出口走 `_lens_author_name_show`。
4. 落點:合理。程式在 `scripts/lumos` 既有函式裡改,說明寫進它的家節點,測試加在對應的 `t_spec_path_*` 裡。

不對齊共 0 條,其中 major 0 條。

這次沒有「lumos 自動附加」的固定席節點段(訊息只有一句「這次沒附固定席節點」),所以沒有節點可逐條判。

最嚴重等級 clean,blocking 共 0 條。
