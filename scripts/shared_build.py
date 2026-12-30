#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""shared_build.py — 測試執行時,共用一份這次執行當場編好的主程式(只用標準函式庫;只給工具鏈本體用)。
編、認、跑那幾支函式(compiled、pick、Runpy)唯讀查詢的啟動檔 query_launch.py 也用。

直接執行的 Python 檔每次都重新編譯;一次整套測試會把主程式啟動上萬次。測試執行器開跑時叫 start():編一次、放進這一輪的暫存,
並把 PYTHONUSERBASE 指過去。之後這一輪開出去的每支 Python 啟動時,會自己載入這支檔的複本(usercustomize,Python 的官方機制),
遇到內容一字不差的主程式就拿編好的那份。

★只認內容★:每次都重讀要跑的那支檔、算指紋,不同就讓 Python 照平常自己編——測試改壞的複本一定跑到改壞的那份。
編好的那份也有指紋,寫在資料夾名字(環境變數)裡,不寫在檔案旁邊:連檔帶指紋一起換掉也不會被採用。
沒有這個環境變數的地方(提交、推送、線上檢查直接跑的主程式)不受這支檔的攔截影響。家:Systems/測試共用主程式。
"""
import sys

# 這支檔會先於測試開的每支 Python 載入,多載入的模組會蓋掉被測程式漏寫的匯入(測試過、使用者那邊當掉):
# 內部模組一律用啟動時本來就在的名字,不匯入 importlib、hashlib
HOOK = "usercustomize"


def _digest(data):
    """算指紋,為它載入的模組用完就收掉。跟 hashlib 一樣先用 OpenSSL 的(有硬體加速,主程式算一次 3 毫秒,_sha2 要 25),沒有才用 _sha2。"""
    names = ("_hashlib", "_sha2")
    had = [name for name in names if name in sys.modules]
    try:
        try:
            from _hashlib import openssl_sha256 as sha256
        except ImportError:
            from _sha2 import sha256
        return sha256(data).hexdigest()
    finally:
        for name in names:
            if name not in had:
                sys.modules.pop(name, None)


def _key(data):
    """原始碼加上會改變編譯結果的東西:Python 版本、最佳化等級、要不要留欄位位置。
    最後那個有參數與環境變數兩種關法,所以不查設定,直接編一小段看結果有沒有欄位。"""
    column = list(compile("a", "<shared_build>", "eval").co_positions())[-1][2]
    how = (sys.version, sys.flags.optimize, column is None)
    return _digest(data + repr(how).encode())


def compiled(data, main):
    """當場編 → (程式物件, 存起來的內容, 資料夾名)。Python 有警告要講就丟 RuntimeError:用編好的那份跑,那些警告不會再出現。"""
    import marshal
    import warnings
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        code = compile(data, main, "exec", dont_inherit=True)
    if said:
        raise RuntimeError("編譯時有警告,共用的話看不到那些警告")
    blob = marshal.dumps(code)
    return code, blob, f"shared-{len(data)}-{_key(data)}-{_digest(blob)}"


def pick(where, data, path):
    """data 就是編好的那份的原始碼 → 程式物件(檔名換成 path);不是、讀不到或被動過都回 None。"""
    import marshal
    import os
    from _imp import _fix_co_filename
    size, key, blob_digest = os.path.basename(where).split("-")[1:]
    if len(data) != int(size) or _key(data) != key:
        return None
    with open(os.path.join(where, "code"), "rb") as f:
        blob = f.read()
    if _digest(blob) != blob_digest:
        return None
    code = marshal.loads(blob)
    _fix_co_filename(code, path)
    return code


class Runpy:
    """直接執行目錄或 zip 時,Python 會匯入 runpy、叫它的 _run_module_as_main 去跑 __main__。接手時放這個替身進 sys.modules 給它叫:
    真的 runpy 會多載入一批模組,蓋掉主程式漏寫的匯入(測試過、使用者那邊當掉)。"""

    def __init__(self, code, path):
        self.code, self.path = code, path

    def _run_module_as_main(self, *_):
        """把環境擺成跟直接執行一樣,再跑主程式。"""
        import os
        from _frozen_importlib_external import SourceFileLoader
        del sys.modules["runpy"]        # 替身不留給主程式
        sys.path_importer_cache[self.path] = None
        if sys.flags.safe_path:
            del sys.path[0]
        else:
            sys.path[0] = os.path.dirname(os.path.realpath(self.path))
        g = vars(sys.modules["__main__"])
        g.update(__file__=self.path, __cached__=None, __loader__=SourceFileLoader("__main__", self.path))
        try:
            exec(self.code, g)
        finally:        # Python 直接執行一個檔時,跑完會先沖出輸出再印例外;叫 runpy 的那條路不會
            for name in ("stderr", "stdout"):
                try:
                    getattr(sys, name).flush()
                except BaseException:       # 跟 Python 一樣什麼都忽略,不然會蓋掉主程式自己的例外
                    pass


def install(where, starting):
    """這支 Python 之後遇到同一份主程式就用編好的:用檔案匯入;starting(Python 正要開始)時再加上直接執行。任何意外都當成沒有這回事。"""
    import os
    from _frozen_importlib_external import PathFinder, SourceLoader
    size = int(os.path.basename(where).split("-")[1])
    compile_it = SourceLoader.source_to_code

    def main_hook(path):
        try:
            sys._getframe(1)        # 上面還有 Python 程式在跑:是 runpy.run_path 或匯入在問,不是 Python 要直接執行這個檔
            raise ImportError(path)
        except ValueError:
            pass
        try:
            if os.path.getsize(path) == size and os.path.isfile(path):
                with open(path, "rb") as f:
                    code = pick(where, f.read(), path)
                if code is not None:
                    sys.path_hooks.remove(main_hook)
                    sys.modules["runpy"] = Runpy(code, path)
                    return sys.modules["runpy"]     # 回什麼都行,不是 None 就代表「這個路徑能直接執行」
        except Exception:
            pass
        raise ImportError(path)

    def source_to_code(self, data, path, *rest, **kw):
        try:
            mine = len(data) == size and kw.get("_optimize", -1) == -1
            code = pick(where, bytes(data), os.fspath(path)) if mine else None
        except Exception:
            code = None
        return compile_it(self, data, path, *rest, **kw) if code is None else code

    # 檔名寫成跟原本那支一樣,Python 印錯誤時才會照平常把匯入系統的那幾行藏起來
    source_to_code.__code__ = source_to_code.__code__.replace(co_filename=compile_it.__code__.co_filename)
    if starting:
        PathFinder.find_spec(HOOK + "_")      # 平常找不到啟動檔時會把每個資料夾找過一遍並記住;照做,不然程式自己匯入時才去列
        sys.path_hooks.insert(0, main_hook)
    SourceLoader.source_to_code = source_to_code


def _build(box, main):
    """編一份,放進 box 底下名字是 shared- 開頭的資料夾。在自己的程序裡跑:編譯吃掉的幾百 MB 要等程序結束才還得掉。"""
    import os
    import shutil
    import site
    if not site.ENABLE_USER_SITE:
        raise RuntimeError("這個 Python 不載入使用者的啟動檔(虛擬環境,或停用了使用者目錄)")
    with open(main, "rb") as f:
        data = f.read()
    _code, blob, name = compiled(data, main)
    where = os.path.join(box, name)
    os.makedirs(site._get_path(where))
    with open(os.path.join(where, "code"), "wb") as f:
        f.write(blob)
    shutil.copyfile(__file__, os.path.join(site._get_path(where), HOOK + ".py"))
    if pick(where, data, main) is None:       # 照之後每支 Python 的讀法讀一次:讀不回來就不能說共用了
        raise RuntimeError("編好的那份讀不回來")


def start(box, main):
    """開一個程序編一份,這個程序與之後開的程序都用它 → (有沒有共用, 一句說明)。做不成就照舊,不影響測試。"""
    import os
    import subprocess
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.abspath(__file__), str(box), str(main)],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=300, check=False)
        if r.returncode:
            return False, "不共用主程式:" + ((r.stderr.strip().splitlines() or ["編譯的程序沒說原因就結束了"])[-1])
        # 看多出哪個資料夾,不讀它印的字:有的 Python 啟動或結束時自己會印東西
        [made] = [name for name in os.listdir(box) if name.startswith("shared-")]
        where = os.path.join(box, made)
        install(where, starting=False)
    except Exception as e:
        return False, f"不共用主程式:{type(e).__name__}: {e}"
    os.environ["PYTHONUSERBASE"] = where      # 最後才設:前面任何一步失敗,之後開的程序都照平常
    return True, "開跑時編好一份主程式給這一輪共用"      # 只講開跑時做了什麼:之後那份要是不見,各程序會自己重編,這句仍是真的


def main(argv):
    try:
        _build(*argv)
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == HOOK:
    try:
        import os
        if sys.version_info >= (3, 14):
            install(os.environ["PYTHONUSERBASE"], starting=True)
    except Exception:
        pass
elif __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
