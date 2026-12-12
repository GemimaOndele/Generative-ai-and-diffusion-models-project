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
from .long_answer import complete_answer


ENGINE = (
    "https://github.com/ggml-org/llama.cpp/releases/download/b13043/llama-b13043-bin-ubuntu-x64.tar.gz",
    23_819_006, "97afa2b9ca26cbec258f5dccd9f1dc05a0d3ec2b498fef13df67a8ab12a16831",
)
WEIGHTS = (
    "https://huggingface.co/LiquidAI/LFM2-350M-GGUF/resolve/8fdc9d526b7ed346b19257551b05816c7912ecc2/LFM2-350M-Q4_0.gguf",
    219_306_944, "8e3ebc1c608dc8683adf8c3b3e6a40e2f4eab22aa33b908bff2ac03a1c16d796",
)
MODEL = "LFM2-350M (CPU)"
SECONDARY_MODEL = "SmolLM2-135M (CPU)"
SECONDARY_WEIGHTS = (
    "https://huggingface.co/unsloth/SmolLM2-135M-Instruct-GGUF/resolve/9e6855bc4be717fca1ef21360a1db4b29d5c559a/SmolLM2-135M-Instruct-Q4_K_M.gguf",
    105_454_144, "ed5fa30c487b282ec156c29062f1222e5c20875a944ac98289dbd242e947f747",
)

def select_model(messages, result, secondary_ready):
    """Only explicit, narrow English product-introduction prompts use B."""
    if not secondary_ready or result.get("scope") != "role_navigation" or len(messages) != 2:
        return MODEL
    question = messages[-1].get("content","").strip().casefold().rstrip("?.!")
    if "In English." in messages[0].get("content","") and question in {
        "what is robocare ai","tell me about robocare","introduce yourself","who are you"
    }:
        return SECONDARY_MODEL
    return MODEL



def process_cpu_ms(pid):
    """Linux process user+system CPU time, not energy or host-wide usage."""
    try:
        raw = Path(f'/proc/{pid}/stat').read_text(encoding='ascii')
        fields = raw.rsplit(')', 1)[1].split()
        return (int(fields[11]) + int(fields[12])) * 1000 / os.sysconf('SC_CLK_TCK')
    except (OSError, ValueError, TypeError, IndexError, AttributeError):
        return None


def release_cached_file(path):
    """Best-effort eviction of the inactive artifact, never global drop_caches."""
    if path is None or not hasattr(os,"posix_fadvise"):
        return
    try:
        with Path(path).open("rb") as f:
            os.posix_fadvise(f.fileno(),0,0,os.POSIX_FADV_DONTNEED)
    except (OSError,ValueError,AttributeError):
        pass


def cgroup_budget():
    """Only finite Linux cgroup-v2 limits. No invented measurements."""
    try:
        root=Path("/sys/fs/cgroup")
        current=int((root/"memory.current").read_text().strip())
        maximum=int((root/"memory.max").read_text().strip())
        return (current,maximum) if maximum>0 and current>=0 else None
    except (OSError,ValueError):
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
            if hasattr(os,"posix_fadvise") and (size-remaining)%(8*1024*1024)==0:
                output.flush()
                try:
                    os.fdatasync(output.fileno())
                    os.posix_fadvise(output.fileno(),0,0,os.POSIX_FADV_DONTNEED)
                except (OSError,AttributeError):
                    pass
    release_cached_file(destination)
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
        self._binary = None
        self._model_paths = {}
        self._active_model = MODEL
        self.secondary_state = "disabled"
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
            release_cached_file(archive)
            binary, = (self.directory / "runtime").rglob("llama-server")
            self._binary=binary
            self._model_paths[MODEL]=weights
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
            if os.environ.get("RCS_HOSTED_SECONDARY")=="yes":
                self._prepare_secondary()
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError, tarfile.TarError):
            self.state = "unavailable"
            self.close()
            print("RoboCare AI: CPU model startup unsuccessful.", flush=True)

    def _stop_active(self):
        with self._lock:
            process, self.process = self.process, None
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    def _activate(self, model):
        if self._closed:
            raise RuntimeError("model stopped")
        if self._active_model == model and self.process is not None and self.process.poll() is None:
            return
        old=self._model_paths.get(self._active_model)
        self._stop_active()
        release_cached_file(old)
        release_cached_file(self._model_paths[model])
        if model==SECONDARY_MODEL:
            budget=cgroup_budget()
            # Keep at least 220 MiB for the 105 MB weights, runtime and burst.
            if budget is not None and budget[1]-budget[0]<220*1024*1024:
                raise RuntimeError("secondary memory budget insufficient")
        self.launch(self._binary,self._model_paths[model])
        self._active_model=model
        deadline=monotonic()+25
        while not self._closed and self.process is not None and self.process.poll() is None and monotonic()<deadline:
            try:
                with self._opener.open(self._url("/health"),timeout=1) as response:
                    if json.loads(response.read(4096)).get("status")=="ok":
                        return
            except (OSError,ValueError):
                pass
            sleep(.25)
        self._stop_active()
        raise RuntimeError("model switch unsuccessful")

    def _prepare_secondary(self):
        self.secondary_state="starting"
        secondary=self.directory/"secondary.gguf"
        try:
            download(SECONDARY_WEIGHTS,secondary)
        except (OSError,ValueError):
            self.secondary_state="unavailable"
            print("RoboCare AI: optional CPU weights unavailable.",flush=True)
            return
        self._model_paths[SECONDARY_MODEL]=secondary
        deadline=monotonic()+30
        acquired=False
        while not self._closed and monotonic()<deadline:
            with self._lock:
                if not self._busy:
                    self._busy=True
                    acquired=True
                    break
            sleep(.5)
        if not acquired:
            self.secondary_state="unavailable"
            return
        try:
            self._activate(SECONDARY_MODEL)
            self.generate([{"role":"user","content":"Reply with a short greeting."}],max_tokens=8)
            self.secondary_state="ready"
            print("RoboCare AI: second CPU model generated a startup response.",flush=True)
        except (OSError,ValueError,RuntimeError,TypeError,KeyError,IndexError):
            self.secondary_state="unavailable"
            print("RoboCare AI: optional CPU model unavailable.",flush=True)
        finally:
            try:
                self._activate(MODEL)
            except (OSError,ValueError,RuntimeError,TypeError,KeyError,IndexError):
                self.state="unavailable"
                self._stop_active()
            finally:
                with self._lock:
                    self._busy=False

    def launch(self, binary, weights):
        child_env = {key: os.environ[key] for key in ("PATH", "SystemRoot", "WINDIR") if key in os.environ}
        child_env["LD_LIBRARY_PATH"] = str(binary.parent)
        child_env["MALLOC_ARENA_MAX"] = "2"
        with self._lock:
            if self._closed:
                raise RuntimeError("model stopped")
            self.process = subprocess.Popen(
                [str(binary), "-m", str(weights), "--host", "127.0.0.1", "--port", str(self.port),
                 "-ngl", "0", "-t", "1", "-tb", "1", "-np", "1", "-c", "2048", "-b", "32", "-ub", "32",
                 "--no-webui", "--no-warmup"],
                env=child_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )

    def _url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"

    def generate_part(self, messages, max_tokens=160, timeout=55):
        data = {"messages": messages, "max_tokens": max_tokens, "temperature": 0.2, "stream": False}
        request = Request(self._url("/v1/chat/completions"), json.dumps(data).encode(),
                          {"Content-Type": "application/json"})
        with self._opener.open(request, timeout=timeout) as response:
            payload = json.loads(response.read(65537))
        choice = payload["choices"][0]
        answer = choice["message"]["content"]
        if not isinstance(answer, str) or not answer.strip() or payload["usage"]["completion_tokens"] < 1:
            raise ValueError("empty generation")
        return answer.strip(),choice.get("finish_reason","unknown")

    def generate_voice_part(self, messages, on_progress=None):
        """Read actual SSE tokens; retain real partial text if the CPU stalls."""
        data = {"messages":messages,"max_tokens":80,"temperature":0.2,"stream":True}
        request = Request(self._url("/v1/chat/completions"),json.dumps(data).encode(),
                          {"Content-Type":"application/json"})
        parts=[]
        size=0
        reason="unknown"
        started=monotonic()
        last_progress=started
        try:
            with self._opener.open(request,timeout=35) as response:
                while monotonic()-started < 45:
                    raw=response.readline(65537)
                    if not raw:
                        break
                    if len(raw)>65536:
                        raise ValueError("oversized SSE event")
                    if not raw.startswith(b"data:"):
                        continue
                    payload=raw[5:].strip()
                    if payload==b"[DONE]":
                        break
                    obj=json.loads(payload)
                    choice=obj["choices"][0]
                    chunk=choice.get("delta",{}).get("content")
                    if chunk is not None:
                        if not isinstance(chunk,str) or size+len(chunk)>12000:
                            raise ValueError("invalid SSE content")
                        parts.append(chunk)
                        size+=len(chunk)
                        if on_progress and monotonic()-last_progress>=0.25:
                            on_progress("".join(parts))
                            last_progress=monotonic()
                    if choice.get("finish_reason"):
                        reason=choice["finish_reason"]
                        break
        except (OSError,ValueError,RuntimeError,TypeError,KeyError,IndexError):
            if not "".join(parts).strip():
                raise
            reason="stream_interrupted"
        answer="".join(parts).strip()
        if not answer:
            raise ValueError("empty voice generation")
        return answer,reason

    def generate(self,messages,max_tokens=160):
        # Startup probes and standalone smoke recipes keep their string contract.
        return self.generate_part(messages,max_tokens)[0]

    def readiness(self):
        if self._closed:
            return "unavailable"
        if self.state == "ready" and not self._busy and (self.process is None or self.process.poll() is not None):
            return "unavailable"
        return self.state

    def submit(self, owner, messages, result):
        state = self.readiness()
        if state != "ready":
            return {**result, "llm_status": state}
        with self._lock:
            now = monotonic()
            self._jobs = {key: job for key, job in self._jobs.items() if now - job[1] < 420}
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
        model=select_model(messages,result,self.secondary_state=="ready")
        try:
            if model!=self._active_model or self.process is None or self.process.poll() is not None:
                try:
                    self._activate(model)
                except (OSError,ValueError,RuntimeError,TypeError,KeyError,IndexError):
                    if model==MODEL:
                        raise
                    self.secondary_state="unavailable"
                    model=MODEL
                    self._activate(MODEL)
            pid = getattr(self.process, 'pid', None)
            cpu_before = process_cpu_ms(pid) if pid is not None else None
            # Keep the original question intact. Bound only the previous
            # context for the small CPU model, not the displayed answer.
            history=messages[1:-1][-2:] if len(messages[-1]["content"])<1200 else []
            recent=[dict(m,content=m["content"][-700:]) for m in history]
            prompt=[messages[0],*recent,messages[-1]]
            def progress(text):
                with self._lock:
                    if ident in self._jobs:
                        self._jobs[ident]=(owner,monotonic(),{"llm_status":"pending","job_id":ident,"partial_text":text})
            if result.get("voice_turn") is True:
                # Voice exchanges favour short replies and a single bounded generation.
                answer,complete,reason=complete_answer(prompt,lambda m:self.generate_voice_part(m,on_progress=progress),max_parts=1,on_progress=progress)
            else:
                answer,complete,reason=complete_answer(prompt,self.generate_part,on_progress=progress)
            cpu_after = process_cpu_ms(pid) if pid is not None else None
            cpu_delta = round(cpu_after - cpu_before, 1) if cpu_before is not None and cpu_after is not None and cpu_after >= cpu_before else None
            result = dict(result, llm_status="generated", llm_model=model, text=answer,
                          answer_complete=complete,answer_stop_reason=reason,
                          llm_latency_ms=round((monotonic() - started) * 1000, 1), llm_cpu_ms=cpu_delta)
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError) as error:
            # Distinguish a timed-out generation from service readiness; do not log prompts or raw exceptions.
            from urllib.error import URLError
            timed_out = isinstance(error, TimeoutError) or (isinstance(error, URLError) and isinstance(error.reason, TimeoutError))
            result = dict(result,llm_status="timeout" if timed_out else "unavailable",
                          llm_latency_ms=round((monotonic()-started)*1000,1))
            print("RoboCare AI: generation "+("timeout" if timed_out else "failed")+"; category="+type(error).__name__,flush=True)
            if self.process is None or self.process.poll() is not None:
                self.state="unavailable"
        finally:
            with self._lock:
                self._jobs[ident] = (owner, monotonic(), result)
                self._busy = False

    def poll(self, owner, ident):
        with self._lock:
            job = self._jobs.get(ident)
            if job is None or job[0] != owner or monotonic() - job[1] >= 420:
                return None
            if job[2]["llm_status"] != "pending":
                del self._jobs[ident]
            return job[2]

    def close(self):
        with self._lock:
            self._closed=True
        self._stop_active()
