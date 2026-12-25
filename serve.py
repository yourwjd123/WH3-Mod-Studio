"""Run the workbench on loopback and read the user-selected game install."""
import argparse
import base64
import json
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4
from urllib.parse import parse_qs, urlsplit

from engine import EFFECTS, FIELDS, compile_edits, load_game
import design_catalog
import model_index
from game_data import DATA_EFFECTS
from recruitment import compile_unit, recruitment_status
from rules import ATTRIBUTE_PRESET, PRESET_MULTIPLIERS, RANGED, RANGED_EFFECTS

ROOT = Path(__file__).resolve().parent
catalogs = {}
lock = threading.Lock()


def select_folder():
    result = subprocess.run([sys.executable,"-c", """
import json
import tkinter as tk
from tkinter import filedialog
root = tk.Tk()
root.withdraw()
root.attributes("-topmost", True)
folder = filedialog.askdirectory(title="选择战锤 3 的游戏目录")
root.destroy()
print(json.dumps(folder))
"""],capture_output=True,text=True,timeout=300)
    if result.returncode:
        raise ValueError("系统文件夹选择器不可用，请直接填写游戏目录。")
    return json.loads(result.stdout)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_):
        pass

    def send_bytes(self,status,body,mime="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(body)

    def reply(self,status,body):
        self.send_bytes(status,json.dumps(body,ensure_ascii=False,allow_nan=False).encode())

    def permitted(self):
        authority = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host")==authority and self.headers.get("Origin") in (None,f"http://{authority}")

    def do_GET(self):
        if not self.permitted():
            return self.reply(403,{"error":"请使用工作台启动地址。"})
        url = urlsplit(self.path)
        if url.path == "/api/card":
            try:
                query = parse_qs(url.query,max_num_fields=12)
                with lock:
                    catalog = catalogs.get(query.get("token",[""])[0])
                card = catalog.card(query.get("unit",[""])[0],query.get("faction",[""])[0]) if catalog else None
            except (OSError,ValueError,ImportError):
                card = None
            if card:
                return self.send_bytes(200,*card)
            return self.reply(404,{"error":"未找到原版卡图。"})
        if url.path in ("/design.js", "/design.css", "/vocabulary.js"):
            mime = "text/css" if url.path.endswith(".css") else "text/javascript"
            return self.send_bytes(200, (ROOT/url.path[1:]).read_bytes(), mime+"; charset=utf-8")
        if self.path not in ("/","/wh3_unit_studio.html"):
            return self.reply(404,{"error":"页面不存在。"})
        self.send_bytes(200,(ROOT/"wh3_unit_studio.html").read_bytes(),"text/html; charset=utf-8")

    def do_POST(self):
        if not self.permitted():
            return self.reply(403,{"error":"请使用工作台启动地址。"})
        if self.headers.get_content_type()!="application/json":
            return self.reply(415,{"error":"请求格式无效。"})
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0<size<=1_000_000:
                raise ValueError("请求为空或过大。")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload,dict):
                raise ValueError("请求格式无效。")
            if self.path=="/api/select-folder":
                return self.reply(200,{"folder":select_folder()})
            if self.path=="/api/catalog":
                folder = payload.get("folder")
                language = payload.get("language","zh")
                if not isinstance(folder,str) or not folder.strip() or len(folder)>4096 or language not in ("zh","en"):
                    raise ValueError("请填写有效的游戏目录和语言。")
                catalog = load_game(folder.strip(),language)
                view = catalog.describe()
                regular = [u for u in view["units"] if not u["character"] and not u["lord"]]
                variant_keys = {row["unit"] for row in catalog.rows("unit_variants")}
                for unit in regular:
                    unit["design"] = design_catalog.classify(catalog, unit)
                    unit["design"]["hasVariant"] = unit["id"] in variant_keys or unit["land"] in variant_keys
                view["designReport"] = design_catalog.diagnostics(catalog, regular) + model_index.summary(catalog)
                token = uuid4().hex
                with lock:
                    catalogs[token] = catalog
                    if len(catalogs)>2:
                        catalogs.pop(next(iter(catalogs)))
                return self.reply(200,view | {"recruitment":recruitment_status(catalog),"token":token,"fields":FIELDS,"effects":EFFECTS,
                    "ranged_fields":sorted(RANGED),"ranged_effects":sorted(RANGED_EFFECTS),
                    "data_effects":sorted(DATA_EFFECTS),"preset_fields":ATTRIBUTE_PRESET,"preset_multipliers":PRESET_MULTIPLIERS})
            if self.path == "/api/reference":
                token = payload.get("token")
                with lock:
                    catalog = catalogs.get(token) if isinstance(token, str) else None
                if catalog is None:
                    raise ValueError("原版资源索引已失效，请重新读取游戏目录。")
                unit = next((u for u in catalog.describe()["units"]
                             if u["id"] == payload.get("unit") and "design" in u), None)
                if not unit:
                    raise ValueError("请选择原版普通兵种。")
                return self.reply(200, model_index.describe_unit(catalog, unit))
            if self.path == "/api/compile":
                with lock:
                    catalog = catalogs.get(payload.get("token"))
                if catalog is None:
                    raise ValueError("请重新读取原版单位库后导出。")
                if payload.get("mode") == "clone":
                    files = compile_unit(catalog,payload.get("name"),payload.get("clone"),
                                         payload.get("attributes",{}),payload.get("effects",{}))
                else:
                    files = compile_edits(catalog,payload.get("name"),payload.get("attributes",{}),
                                          payload.get("effects",{}),payload.get("mode","campaign"))
                return self.reply(200,{"files":{name:base64.b64encode(data).decode() for name,data in files.items()}})
            return self.reply(404,{"error":"接口不存在。"})
        except (ValueError,OSError,TypeError,KeyError,subprocess.TimeoutExpired) as error:
            self.reply(400,{"error":str(error)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8793)
    parser.add_argument("--no-browser",action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",args.port),Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url,flush=True)
        if not args.no_browser:
            threading.Timer(.3,webbrowser.open,args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__=="__main__":
    main()
