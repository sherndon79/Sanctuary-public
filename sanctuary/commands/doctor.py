from __future__ import annotations

import importlib
import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from typer import Typer

from sanctuary.cli_state import CliState


def _doctor(*, console: Console) -> None:
    load_dotenv()

    console.print()
    console.print(Panel("[bold cyan]SANCTUARY DOCTOR[/bold cyan]", border_style="cyan"))
    console.print()

    console.print("[bold]API keys[/bold]")
    key_specs = [
        ("ANTHROPIC_API_KEY", "Claude (Hearth)"),
        (("GEMINI_API_KEY", "GOOGLE_API_KEY"), "Gemini (Lintel)"),
        ("OPENAI_API_KEY", "GPT (Mirror)"),
        ("HF_TOKEN", "HuggingFace (optional)"),
    ]
    for key, label in key_specs:
        if isinstance(key, tuple):
            present_key = next((k for k in key if os.getenv(k)), None)
            present = bool(present_key)
            key_display = " or ".join(key)
        else:
            present_key = key if os.getenv(key) else None
            present = bool(present_key)
            key_display = key

        mark = "[green]✓[/green]" if present else "[yellow]·[/yellow]"
        status = "[green]present[/green]" if present else "[yellow]missing[/yellow]"
        suffix = ""
        if present_key and isinstance(key, tuple):
            suffix = f" [dim](using {present_key})[/dim]"
        console.print(f"  {mark} {key_display} — {label} ({status}){suffix}")

    console.print()
    console.print("[bold]Memory persistence[/bold]")
    memory_dir = (Path(__file__).resolve().parent.parent / "memory")
    memory_dir_exists = memory_dir.exists()
    console.print(f"  path: {memory_dir} ({'exists' if memory_dir_exists else 'missing'})")
    writable = memory_dir_exists and os.access(memory_dir, os.W_OK)
    console.print(f"  writable: {'yes' if writable else 'no'}")
    try:
        memory_dir.mkdir(parents=True, exist_ok=True)
        probe = memory_dir / ".write_probe"
        probe.write_text("ok")
        probe.unlink(missing_ok=True)
        console.print("  write probe: [green]ok[/green]")
    except Exception as e:
        console.print(f"  write probe: [red]failed[/red] ({e})")

    console.print()
    console.print("[bold]Optional deps[/bold]")
    deps = [
        ("sentence_transformers", "embeddings"),
        ("umap", "2D reduction"),
        ("drawsvg", "SVG rendering"),
        ("torch", "GPU acceleration"),
    ]
    for module, purpose in deps:
        try:
            importlib.import_module(module)
            console.print(f"  [green]✓[/green] {module} ({purpose})")
        except Exception as e:
            console.print(
                f"  [yellow]·[/yellow] {module} ({purpose}) — missing ({type(e).__name__})"
            )

    console.print()

    console.print("[bold]GPU[/bold]")
    try:
        import torch  # type: ignore

        cuda_ok = bool(getattr(torch, "cuda", None) and torch.cuda.is_available())
        count = torch.cuda.device_count() if cuda_ok else 0
        console.print(f"  torch.cuda.is_available(): {'yes' if cuda_ok else 'no'}")
        console.print(f"  torch.cuda.device_count(): {count}")
        if cuda_ok and count:
            console.print(f"  torch.cuda.get_device_name(0): {torch.cuda.get_device_name(0)}")
        cuda_version = getattr(getattr(torch, "version", None), "cuda", None)
        if cuda_version:
            console.print(f"  torch.version.cuda: {cuda_version}")
    except Exception:
        console.print("  torch: [dim]not available[/dim]")

    try:
        proc = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, timeout=2)
        if proc.returncode == 0 and proc.stdout.strip():
            console.print("  nvidia-smi:")
            for line in proc.stdout.strip().splitlines()[:4]:
                console.print(f"    {line}")
        else:
            console.print("  nvidia-smi: [dim]unavailable[/dim]")
    except Exception:
        console.print("  nvidia-smi: [dim]unavailable[/dim]")

    console.print()


def register(app: Typer, *, console: Console, state: CliState) -> None:
    @app.command()
    def doctor() -> None:
        """Check configuration and dependencies for Sanctuary."""

        _doctor(console=console)
