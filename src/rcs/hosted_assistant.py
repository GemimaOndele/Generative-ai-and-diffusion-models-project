"""Bounded CPU inference for the authorized Render preview."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
from threading import Lock, Thread
from time import monotonic, sleep
from urllib.request import ProxyHandler, Request, build_opener, urlopen
from uuid import uuid4

from .assistant_llm import NoRedirect


ENGINE = (
    "https://github.com/ggml-org/llama.cpp/releases/download/b13043/llama-b13043-bin-ubuntu-x64.tar.gz",
    23_819_006, "97afa2b9ca26cbec258f5dccd9f1dc05a0d3ec2b498fef13df67a8ab12a16831",
)
WEIGHTS = (
    "https://huggingface.co/LiquidAI/LFM2-350M-GGUF/resolve/8fdc9d526b7ed346b19257551b05816c7912ecc2/LFM2-350M-Q4_0.gguf",
    219_306_944, "8e3ebc1c608dc8683adf8c3b3e6a40e2f4eab22aa33b908bff2ac03a1c16d796",
)
MODEL = "LFM2-350M (CPU)"


def process_cpu_ms(pid):
    """Linux process user+system CPU time, not energy or host-wide usage."""
    try:
        raw = Path(f'/proc/{pid}/stat').read_text(encoding='ascii')
        fields = raw.rsplit(')', 1)[1].split()
        return (int(fields[11]) + int(fields[12])) * 1000 / os.sysconf('SC_CLK_TCK')
    except (OSError, ValueError, TypeError, IndexError, AttributeError):
        return None


def download(spec, destination):
    url, size, expected = spec
    digest = hashlib.sha256()
    remaining = size
    deadline = monotonic() + 180
    request = Request(url, headers={"User-Agent": "RoboCare-Sentinel/1.0"})
    with urlopen(request, timeout=30) as response, destination.open("xb") as output:
        while chunk := response.read(1024 * 1024):
            remaining -= len(chunk)
            if remaining < 0 or monotonic() > deadline:
                raise ValueError("unexpected artifact download")
            digest.update(chunk)
            output.write(chunk)
    if remaining != 0 or digest.hexdigest() != expected:
        raise ValueError("artifact digest mismatch")


class HostedAssistant:
    def __init__(self, directory, port=11435):
        self.directory = Path(directory)
        self.port = port
        self.process = None
        self.state = "starting"
        self._lock = Lock()
        self._jobs = {}
        self._busy = False
        self._closed = False
        self._opener = build_opener(ProxyHandler({}), NoRedirect())

    def start(self):
        Thread(target=self._prepare, name="rcs-model-startup", daemon=True).start()

    def _prepare(self):
        try:
            self.directory.mkdir(mode=0o700)
            archive = self.directory / "llama.tar.gz"
            weights = self.directory / "model.gguf"
            download(ENGINE, archive)
            download(WEIGHTS, weights)
            with tarfile.open(archive, "r:gz") as release:
                release.extractall(self.directory / "runtime", filter="data")
            binary, = (self.directory / "runtime").rglob("llama-server")
            self.launch(binary, weights)
            deadline = monotonic() + 90
            while not self._closed and self.process.poll() is None and monotonic() < deadline:
                try:
                    with self._opener.open(self._url("/health"), timeout=1) as response:
                        if json.loads(response.read(4096)).get("status") == "ok":
                            break
                except (OSError, ValueError):
                    pass
                sleep(1)
            else:
                raise RuntimeError("model startup timed out")
            # The public readiness signal requires an actual generated answer.
            self.generate([{"role": "user", "content": "Reply with a short greeting."}], max_tokens=8)
            self.state = "ready"
            print("RoboCare AI: CPU model generated a startup response.", flush=True)
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError, tarfile.TarError):
            self.state = "unavailable"
            self.close()
            print("RoboCare AI: CPU model startup unsuccessful.", flush=True)

    def launch(self, binary, weights):
        child_env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR") if key in os.environ}
        child_env["LD_LIBRARY_PATH"] = str(binary.parent)
        child_env["MALLOC_ARENA_MAX"] = "2"
        with self._lock:
            if self._closed:
                raise RuntimeError("model stopped")
            self.process = subprocess.Popen(
                [str(binary), "-m", str(weights), "--host", "127.0.0.1", "--port", str(self.port),
                 "-ngl", "0", "-t", "1", "-tb", "1", "-np", "1", "-c", "1024", "-b", "32", "-ub", "32",
                 "--no-webui", "--no-warmup"],
                env=child_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )

    def _url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def generate(self, messages, max_tokens=48):
        data = {"messages": messages, "max_tokens": max_tokens, "temperature": 0.2, "stream": False}
        request = Request(self._url("/v1/chat/completions"), json.dumps(data).encode(),
                          {"Content-Type": "application/json"})
        with self._opener.open(request, timeout=55) as response:
            payload = json.loads(response.read(16385))
        choice = payload["choices"][0]
        answer = choice["message"]["content"]
        if not isinstance(answer, str) or not answer.strip() or payload["usage"]["completion_tokens"] < 1:
            raise ValueError("empty generation")
        answer = answer.strip()[:720]
        if choice.get("finish_reason") == "length" and answer[-1] not in ".!?":
            sentences = re.split(r"(?<=[.!?])\s+", answer)
            if len(sentences) > 1:
                return " ".join(sentences[:-1])
            return answer.rstrip(",;:«") + "…"
        return answer

    def readiness(self):
        if self.state == "ready" and self.process.poll() is not None:
            return "unavailable"
        return self.state

    def submit(self, owner, messages, result):
        state = self.readiness()
        if state != "ready":
            return {**result, "llm_status": state}
        with self._lock:
            now = monotonic()
            self._jobs = {key: job for key, job in self._jobs.items() if now - job[1] < 180}
            if self._busy or len(self._jobs) >= 24:
                return {**result, "llm_status": "busy"}
            self._busy = True
            ident = uuid4().hex
            pending = {"llm_status": "pending", "job_id": ident}
            self._jobs[ident] = (owner, now, pending)
        Thread(target=self._run, args=(ident, owner, messages, result), daemon=True).start()
        return pending

    def _run(self, ident, owner, messages, result):
        started = monotonic()
        pid = getattr(self.process, 'pid', None)
        cpu_before = process_cpu_ms(pid) if pid is not None else None
        try:
            # Keep one recent exchange within the tiny model's context.
            prompt = [messages[0], *messages[1:-1][-2:], messages[-1]]
            answer = self.generate(prompt)
            cpu_after = process_cpu_ms(pid) if pid is not None else None
            cpu_delta = round(cpu_after - cpu_before, 1) if cpu_before is not None and cpu_after is not None and cpu_after >= cpu_before else None
            result = dict(result, llm_status="generated", llm_model=MODEL, text=answer,
                          llm_latency_ms=round((monotonic() - started) * 1000, 1), llm_cpu_ms=cpu_delta)
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            pass
        finally:
            with self._lock:
                self._jobs[ident] = (owner, monotonic(), result)
                self._busy = False

    def poll(self, owner, ident):
        with self._lock:
            job = self._jobs.get(ident)
            if job is None or job[0] != owner or monotonic() - job[1] >= 180:
                return None
            if job[2]["llm_status"] != "pending":
                del self._jobs[ident]
            return job[2]

    def close(self):
        with self._lock:
            self._closed = True
            process = self.process
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
