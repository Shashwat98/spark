"""Benchmark local Ollama models on this laptop (P2-01). Standard library only; run manually.

    uv run python scripts/llm_bench.py --llm qwen3.5:4b gemma4:e4b llama3.1:8b \
        --embed nomic-embed-text qwen3-embedding:0.6b --out bench.json

Instruction models: load time, RAM, time to first token, prompt and generation tokens per
second (short and long prompt), and a sniff test of schema-constrained JSON.
Embedding models: dimension, RAM, chunks per second for ~600-token chunks, and a sniff test
of idea → abstract retrieval (top-1 and mean reciprocal rank).

Models run one at a time and are unloaded afterwards (one model in RAM, ARCHITECTURE §5).
These are sniff tests, not evals; the per-task choice comes from P2-24.
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import io
import json
import math
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

NS = 1e9

# --- Fixtures -------------------------------------------------------------------------------

PASSAGE = (
    "Electric propulsion trades thrust for efficiency. A chemical rocket releases the energy "
    "stored in its propellant in a few minutes, reaching exhaust velocities of three to four "
    "kilometres per second. An ion thruster instead uses electrical power, usually from solar "
    "arrays, to accelerate a tiny stream of ionised xenon through charged grids, reaching "
    "exhaust velocities ten times higher. The thrust is minute, roughly the weight of a sheet "
    "of paper, but it can run for years, so the total change in velocity can exceed anything a "
    "chemical stage of the same mass could deliver. Hall-effect thrusters sit between the two: "
    "they trap electrons in a radial magnetic field, and the resulting electric field "
    "accelerates the ions without grids that erode. Their main life limit is erosion of the "
    "discharge channel walls, which magnetic shielding has reduced by orders of magnitude. "
    "Power is the binding constraint. Thrust per kilowatt falls as specific impulse rises, so "
    "a mission designer chooses between arriving sooner with more propellant or later with "
    "less. For outer-planet missions, sunlight is too weak for large arrays, which is why "
    "nuclear electric propulsion keeps returning in studies: a fission reactor of a few hundred "
    "kilowatts would make crewed cargo runs to Mars practical, but the radiator area needed to "
    "reject waste heat dominates the vehicle's mass. Radiators reject heat as the fourth power "
    "of temperature, so hotter radiators are dramatically smaller, and liquid-metal loops or "
    "droplet radiators are the usual proposals. Another line of work replaces xenon, which is "
    "scarce and expensive, with krypton, iodine or even water; iodine stores as a solid and "
    "needs no high-pressure tanks, although it corrodes many materials. Magnetoplasmadynamic "
    "thrusters push the idea further, using the Lorentz force on a current-carrying plasma, "
    "and can handle megawatts, but cathode erosion has kept them in the laboratory. Finally, "
    "solar sails need no propellant at all: photon pressure on a large reflective membrane "
    "gives a continuous push that, given enough time, can carry small probes out of the solar "
    "system, and laser-driven sails have been proposed for gram-scale probes to nearby stars."
)

LONG_PROMPT = (
    "Read the passage three times as context, then summarise it in at most three sentences "
    "for someone who knows physics but not spaceflight.\n\n" + "\n\n".join([PASSAGE] * 3)
)
SHORT_PROMPT = "In two sentences, why do ion thrusters have such low thrust?"

# A casual idea, as the owner might capture it, and the abstract that answers it.
# Written for this test (not real papers); the matching abstract has the same index.
IDEAS = [
    "what if a spaceship used a big mirror and the sun to push it, no fuel at all",
    "could we keep astronauts safe from cosmic rays with a magnet bubble around the ship",
    "maybe you can tell what a planet's atmosphere is made of from the starlight passing it",
    "dark matter might be lots of tiny black holes left over from the big bang",
    "can we hear black holes crashing into each other by watching pulsars tick",
    "growing food on mars in the dirt there, is the soil toxic",
    "use the moon's ice at the poles to make rocket fuel instead of launching it",
    "quantum computers could simulate molecules for better batteries",
]
ABSTRACTS = [
    "We analyse the trajectory performance of solar radiation pressure sails with areal "
    "densities below 5 g/m², showing heliocentric escape velocities above 20 km/s.",
    "Active magnetic shielding using superconducting coils is evaluated for deflecting galactic "
    "cosmic rays; we estimate dose reduction for a crewed transit vehicle.",
    "Transmission spectroscopy of exoplanet atmospheres during transit reveals absorption "
    "features of water and carbon dioxide; we present retrievals from JWST data.",
    "Primordial black holes formed in the early universe are constrained as a dark matter "
    "candidate using microlensing surveys and gravitational wave merger rates.",
    "Pulsar timing arrays detect a stochastic gravitational wave background consistent with "
    "a population of supermassive black hole binaries.",
    "Martian regolith contains perchlorates toxic to plants; we test bioremediation strategies "
    "for in-situ agriculture in simulated regolith.",
    "In-situ resource utilisation of lunar polar water ice for propellant production: "
    "extraction energy, electrolysis and depot architectures.",
    "Variational quantum eigensolvers compute ground-state energies of lithium compounds "
    "relevant to battery cathode design on near-term quantum hardware.",
]

# Recommended prefixes per embedding model (ARCHITECTURE §6 embeds documents and queries).
PREFIXES: dict[str, tuple[str, str]] = {
    "nomic-embed-text": ("search_query: ", "search_document: "),
    "qwen3-embedding": (
        "Instruct: Given a brainstormed idea, retrieve research abstracts that address it\nQuery: ",
        "",
    ),
}

JUDGE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "related": {"type": "boolean"},
        "edge_type": {"type": "string", "enum": ["relates_to", "supports", "contradicts"]},
        "reason": {"type": "string"},
    },
    "required": ["related", "edge_type", "reason"],
}
# (idea, abstract, expected `related`)
JUDGE_CASES = [(IDEAS[i], ABSTRACTS[i], True) for i in range(4)] + [
    (IDEAS[0], ABSTRACTS[5], False),
    (IDEAS[2], ABSTRACTS[7], False),
    (IDEAS[4], ABSTRACTS[6], False),
    (IDEAS[7], ABSTRACTS[1], False),
]
JUDGE_SYSTEM = (
    "You judge whether a research abstract is relevant to a person's idea. Answer in JSON: "
    "related (true/false), edge_type, and a one-line reason."
)

# --- Ollama ---------------------------------------------------------------------------------


class Ollama:
    def __init__(self, host: str, timeout: float) -> None:
        self.host = host.rstrip("/")
        self.timeout = timeout

    def _request(self, path: str, body: dict[str, Any] | None = None) -> urllib.request.Request:
        data = None if body is None else json.dumps(body).encode()
        return urllib.request.Request(
            self.host + path, data=data, headers={"Content-Type": "application/json"}
        )

    def call(self, path: str, body: dict[str, Any] | None = None) -> Any:
        with urllib.request.urlopen(self._request(path, body), timeout=self.timeout) as resp:
            return json.loads(resp.read())

    def stream(self, path: str, body: dict[str, Any]) -> tuple[float | None, dict[str, Any]]:
        """Stream a chat; return seconds to the first content token and the final chunk."""
        start = time.perf_counter()
        first: float | None = None
        final: dict[str, Any] = {}
        with urllib.request.urlopen(self._request(path, body), timeout=self.timeout) as resp:
            for line in resp:
                if not line.strip():
                    continue
                chunk = json.loads(line)
                if first is None and chunk.get("message", {}).get("content"):
                    first = time.perf_counter() - start
                if chunk.get("done"):
                    final = chunk
        return first, final

    def unload(self, model: str, embed: bool) -> None:
        body: dict[str, Any] = {"input": []} if embed else {}
        path = "/api/embed" if embed else "/api/generate"
        try:
            self.call(path, {"model": model, "keep_alive": 0, **body})
        except OSError:
            pass

    def loaded_bytes(self, model: str) -> int | None:
        for m in self.call("/api/ps").get("models", []):
            if m.get("name") == model or m.get("model") == model:
                return int(m.get("size", 0))
        return None


def free_ram_bytes() -> int | None:
    """Free physical memory on Windows (GlobalMemoryStatusEx); None elsewhere."""
    if sys.platform != "win32":
        return None

    class MemoryStatus(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MemoryStatus()
    status.dwLength = ctypes.sizeof(MemoryStatus)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return int(status.ullAvailPhys)


def ollama_rss_bytes() -> int | None:
    """Resident memory of Ollama's server and its model runner (`llama-server`), via tasklist."""
    if sys.platform != "win32":
        return None
    out = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    total = 0
    for row in csv.reader(io.StringIO(out)):
        if len(row) >= 5 and row[0].lower().startswith(("ollama", "llama-server")):
            total += int("".join(ch for ch in row[4] if ch.isdigit())) * 1024
    return total or None


def progress(message: str) -> None:
    print(time.strftime("%H:%M:%S"), message, file=sys.stderr, flush=True)


def gb(n: int | None) -> float | None:
    return None if n is None else round(n / 1024**3, 2)


def rate(count: int, duration_ns: int) -> float:
    return round(count / (duration_ns / NS), 2) if duration_ns else 0.0


# --- Instruction models ---------------------------------------------------------------------


def chat_body(model: str, prompt: str, thinks: bool, **extra: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "options": {"temperature": 0, "seed": 1, "num_ctx": 4096, "num_predict": 160},
        **extra,
    }
    if thinks:
        body["think"] = False  # background tasks run without a thinking phase
    return body


def bench_llm(api: Ollama, model: str, runs: int) -> dict[str, Any]:
    info = api.call("/api/show", {"model": model})
    thinks = "thinking" in info.get("capabilities", [])
    t0 = time.perf_counter()
    api.call("/api/chat", {**chat_body(model, "Say hi.", thinks), "stream": False})
    load_s = time.perf_counter() - t0

    result: dict[str, Any] = {
        "model": model,
        "thinking_capable": thinks,
        "parameters": info.get("details", {}).get("parameter_size"),
        "quantization": info.get("details", {}).get("quantization_level"),
        "load_and_first_reply_s": round(load_s, 1),
        "ollama_loaded_gb": gb(api.loaded_bytes(model)),
        "ollama_rss_gb": gb(ollama_rss_bytes()),
    }

    for name, prompt in (("short", SHORT_PROMPT), ("long", LONG_PROMPT)):
        ttft, prompt_tps, gen_tps, prompt_tokens = [], [], [], 0
        for run in range(runs):
            progress(f"  {model}: {name} prompt, run {run + 1} of {runs}")
            # A different first line each run, so Ollama's prompt cache can't skip the prompt.
            unique = f"(Benchmark run {time.time_ns()}.) {prompt}"
            first, final = api.stream("/api/chat", chat_body(model, unique, thinks, stream=True))
            if first is not None:
                ttft.append(first)
            prompt_tokens = int(final.get("prompt_eval_count", 0))
            prompt_tps.append(rate(prompt_tokens, int(final.get("prompt_eval_duration", 0))))
            gen_tps.append(
                rate(int(final.get("eval_count", 0)), int(final.get("eval_duration", 0)))
            )
        result[name] = {
            "prompt_tokens": prompt_tokens,
            "ttft_s": round(statistics.median(ttft), 2) if ttft else None,
            "prompt_tok_s": statistics.median(prompt_tps),
            "gen_tok_s": statistics.median(gen_tps),
        }

    progress(f"  {model}: judge sniff test")
    valid, agree, judge_s = 0, 0, []
    for idea, abstract, expected in JUDGE_CASES:
        prompt = f"{JUDGE_SYSTEM}\n\nIdea: {idea}\nAbstract: {abstract}"
        t0 = time.perf_counter()
        reply = api.call(
            "/api/chat",
            {**chat_body(model, prompt, thinks, format=JUDGE_SCHEMA), "stream": False},
        )
        judge_s.append(time.perf_counter() - t0)
        try:
            data = json.loads(reply["message"]["content"])
            ok = isinstance(data.get("related"), bool) and data.get("edge_type") in (
                "relates_to",
                "supports",
                "contradicts",
            )
        except (KeyError, ValueError, AttributeError):
            ok, data = False, {}
        valid += ok
        agree += ok and data.get("related") is expected
    result["judge"] = {
        "cases": len(JUDGE_CASES),
        "valid_json": valid,
        "agrees": agree,
        "median_s": round(statistics.median(judge_s), 1),
    }
    api.unload(model, embed=False)
    return result


# --- Embedding models -----------------------------------------------------------------------


def prefixes(model: str) -> tuple[str, str]:
    return PREFIXES.get(model.split(":")[0], ("", ""))


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def bench_embed(api: Ollama, model: str, runs: int, batch: int) -> dict[str, Any]:
    t0 = time.perf_counter()
    probe = api.call("/api/embed", {"model": model, "input": ["warm up"]})
    load_s = time.perf_counter() - t0
    rss = ollama_rss_bytes()

    # ~600-token chunks (~2400 characters at ~4 characters per token, ARCHITECTURE §6).
    text = (PASSAGE + " ") * 2
    chunks = [text[i * 37 : i * 37 + 2400] for i in range(batch)]
    q_prefix, d_prefix = prefixes(model)

    per_s, tokens = [], 0
    for _ in range(runs):
        t0 = time.perf_counter()
        out = api.call("/api/embed", {"model": model, "input": [d_prefix + c for c in chunks]})
        per_s.append(batch / (time.perf_counter() - t0))
        tokens = int(out.get("prompt_eval_count", 0)) // batch

    docs = api.call("/api/embed", {"model": model, "input": [d_prefix + a for a in ABSTRACTS]})
    queries = api.call("/api/embed", {"model": model, "input": [q_prefix + i for i in IDEAS]})
    top1, rr = 0, 0.0
    for i, q in enumerate(queries["embeddings"]):
        ranked = sorted(range(len(ABSTRACTS)), key=lambda j: -cosine(q, docs["embeddings"][j]))
        top1 += ranked[0] == i
        rr += 1 / (ranked.index(i) + 1)

    result = {
        "model": model,
        "dimension": len(probe["embeddings"][0]),
        "load_s": round(load_s, 1),
        "ollama_loaded_gb": gb(api.loaded_bytes(model)),
        "ollama_rss_gb": gb(rss),
        "tokens_per_chunk": tokens,
        "chunks_per_s": round(statistics.median(per_s), 2),
        "retrieval": {"pairs": len(IDEAS), "top1": top1, "mrr": round(rr / len(IDEAS), 2)},
    }
    api.unload(model, embed=True)
    return result


# --- Main -----------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument("--llm", nargs="*", default=[], help="instruction models")
    parser.add_argument("--embed", nargs="*", default=[], help="embedding models")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--batch", type=int, default=16, help="chunks per embedding call")
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--out", type=Path, help="also write the results as JSON")
    args = parser.parse_args()

    api = Ollama(args.host, args.timeout)
    results: dict[str, Any] = {
        "ollama": api.call("/api/version").get("version"),
        "free_ram_gb_at_start": gb(free_ram_bytes()),
        "ollama_rss_gb_idle": gb(ollama_rss_bytes()),
        "llm": [],
        "embed": [],
    }
    for model in args.embed:
        progress(f"embedding: {model}")
        results["embed"].append(bench_embed(api, model, args.runs, args.batch))
    for model in args.llm:
        progress(f"instruction: {model}")
        results["llm"].append(bench_llm(api, model, args.runs))

    text = json.dumps(results, indent=1)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    progress("done")


if __name__ == "__main__":
    main()
