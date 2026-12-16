"""Download pinned Windows x64 assets and verify each file before use."""
import argparse
import hashlib
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WHISPER = "https://huggingface.co/Systran/faster-whisper-large-v3/resolve/edaa852ec7e145841d8ffdb056a99866b5f0a478/"
QWEN = "https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/3885219b6810b007914f3a7950a8d1b469d598a5/Qwen3.5-9B-Q4_K_M.gguf"
LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b13361/llama-b13361-bin-win-vulkan-x64.zip"
ASSETS = {
    "config.json": "a9306624f5ec14270a014b647e5c316b6e03a662c369758d1b90697a7b0655b9",
    "preprocessor_config.json": "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711",
    "tokenizer.json": "6d8cbd7cd0d8d5815e478dac67b85a26bbe77c1f5e0c6d76d1ce2abc0e5f21ca",
    "vocabulary.json": "c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1",
    "model.bin": "69f74147e3334731bc3a76048724833325d2ec74642fb52620eda87352e3d4f1",
}
QWEN_SHA = "03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8"
LLAMA_SHA = "987b5fc2058fdbefac6cd17eeafb3cc64304ecb3a9a829ea9f1f3b88ed7467e4"


def verified(path, expected):
    if not path.is_file():
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == expected


def fetch(url, target, sha, check_only=False):
    print(f"Checking {target.name}", flush=True)
    if verified(target, sha):
        return
    if check_only:
        raise RuntimeError(f"Missing or damaged file: {target}")
    target.parent.mkdir(exist_ok=True, parents=True)
    tmp = target.with_suffix(target.suffix + ".part")
    subprocess.run([
        "curl.exe", "--fail", "--location", "--progress-bar", "--retry", "3",
        "--proto", "=https", "--proto-redir", "=https", "-o", str(tmp), url
    ], check=True)
    if not verified(tmp, sha):
        raise RuntimeError(f"SHA-256 mismatch: {target.name}. Please retry.")
    tmp.replace(target)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Validate local models and runtime without downloading.")
    args = parser.parse_args()
    for name, sha in ASSETS.items():
        fetch(WHISPER + name, ROOT / "models" / "whisper" / name, sha, args.check)
    fetch(QWEN, ROOT / "models" / "9b.gguf", QWEN_SHA, args.check)
    if not args.check:
        archive = ROOT / "llama-b13361.zip"
        fetch(LLAMA, archive, LLAMA_SHA)
        with zipfile.ZipFile(archive) as z:
            z.extractall(ROOT / "bin")
        archive.unlink()
    subprocess.run([ROOT / "bin" / "llama-server.exe", "--version"], check=True)
    print("Ready.")


if __name__ == "__main__":
    main()
