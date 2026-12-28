import hashlib, json, os, time

# v4.22 接种件片段内嵌类 HardenedWriterV2 的逐字抽出（仅去嵌套 4 空格缩进）。
# v2 本体一字不动；本模块仅供 v4.23 fault_v423 的 module_path 加载。

class HardenedWriterV2:
    def __init__(self, path, logpath, auto_normalize=False, genesis="GENESIS"):
        self.path = path
        self.logpath = logpath
        self.auto_normalize = auto_normalize
        self.genesis = genesis
    def _wlog(self, msg):
        with open(self.logpath, "a", encoding="utf-8") as f:  # 每写开关
            f.write(json.dumps({"t": round(time.time(), 3), "msg": msg},
                               ensure_ascii=False) + "\n")
    @staticmethod
    def _canon(body):
        return json.dumps(body, sort_keys=True, ensure_ascii=False)
    def _sha(self, body):
        return hashlib.sha256(self._canon(body).encode()).hexdigest()
    @staticmethod
    def _find_nonstr(obj, path=""):
        bad = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                if not isinstance(k, str):
                    bad.append(f"{path}.{k!r}")
                bad += HardenedWriterV2._find_nonstr(v, f"{path}.{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                bad += HardenedWriterV2._find_nonstr(v, f"{path}[{i}]")
        return bad
    @staticmethod
    def _normalize(obj):
        if isinstance(obj, dict):
            return {str(k): HardenedWriterV2._normalize(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [HardenedWriterV2._normalize(v) for v in obj]
        return obj
    def verify_chain(self, path=None, genesis=None, halt=True):
        path = path or self.path
        genesis = self.genesis if genesis is None else genesis
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(l) for l in f.readlines() if l.strip()]
        mism = []
        for n, r in enumerate(rows, 1):
            if r["sha"] != self._sha(r["body"]):
                mism.append(n)
            if n > 1 and r["body"].get("prev_sha") != rows[n-2]["sha"]:
                mism.append(n)
        if rows and rows[0]["body"].get("prev_sha") != genesis:
            mism.append(1)
        if mism and halt:
            raise RuntimeError(f"chain mismatch at lines {mism[:5]}")
        return mism  # 空=全绿
    def append(self, body):
        bad = self._find_nonstr(body)
        if bad:
            if not self.auto_normalize:
                self._wlog({"event": "REFUSE", "bad_keys": bad})
                raise ValueError(f"R1 拒写：非字符串键 {bad}")
            body = self._normalize(body)
            self._wlog({"event": "NORMALIZE", "bad_keys": bad})
        prev = self.genesis
        if os.path.exists(self.path) and os.path.getsize(self.path) > 0:
            with open(self.path, encoding="utf-8") as f:
                prev = json.loads(f.readlines()[-1])["sha"]
        body = dict(body, prev_sha=prev)
        sha = self._sha(body)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"body": body, "sha": sha},
                               ensure_ascii=False) + "\n")
        with open(self.path, encoding="utf-8") as f:
            last = json.loads(f.readlines()[-1])
        if last["sha"] != self._sha(last["body"]) or last["sha"] != sha:
            self._wlog({"event": "CHAINFAIL", "sha_expected": sha})
            raise RuntimeError("写后验链失败，停机")
        self._wlog({"event": "APPEND", "sha": sha[:16], "ok": True})
        return sha
