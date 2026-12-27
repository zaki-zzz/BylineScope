"""Deterministic CI gate for the zaki-zzz 5-layer engineering design contract."""
from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
MAX_DESIGN_LINES = 115

REQUIRED_TOKENS = (
    "--zz-bg-stone",
    "--zz-surface",
    "--zz-surface-muted",
    "--zz-pine",
    "--zz-obsidian",
    "--zz-ink",
    "--zz-ink-muted",
    "--zz-lime",
    "--zz-accent-ink",
    "--zz-border",
    "--zz-focus",
)

BOX_SHADOW_RE = re.compile(r"box-shadow\s*:\s*([^;\}]+)", re.IGNORECASE)
TEXT_SHADOW_RE = re.compile(r"text-shadow\s*:\s*([^;\}]+)", re.IGNORECASE)
FORBIDDEN_GRADIENT_RE = re.compile(
    r"linear-gradient\([^)]*(?:#7c3aed|#8b5cf6|#6366f1|#a855f7|#ec4899|purple|violet|magenta)",
    re.IGNORECASE,
)
RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def _shadow_has_blur(expr: str) -> bool:
    value = expr.strip().lower()
    if value in ("none", "inherit", "initial", "unset"):
        return False
    for layer in value.split(","):
        tokens = [
            tok for tok in layer.strip().split()
            if tok != "inset" and not tok.startswith(("#", "rgb", "hsl", "var("))
        ]
        lengths = [tok for tok in tokens if re.match(r"^-?\d+(?:\.\d+)?(?:px|rem|em)?$", tok)]
        if len(lengths) >= 3:
            blur = float(re.match(r"^(-?\d+(?:\.\d+)?)", lengths[2]).group(1))
            if blur > 0:
                return True
    return False


def check_design_md(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    design = root / "DESIGN.md"
    if not design.is_file():
        return ["Missing DESIGN.md"]
    text = design.read_text(encoding="utf-8")
    lines = text.splitlines()
    if len(lines) > MAX_DESIGN_LINES:
        errors.append(f"DESIGN.md has {len(lines)} lines (limit {MAX_DESIGN_LINES} to prevent LLM truncation)")
    if not (lines and lines[0].strip() == "---" and "---" in [ln.strip() for ln in lines[1:]]):
        errors.append("DESIGN.md missing YAML frontmatter delimiters")
    for required in ("schema:", "tokens:", "omitted:", "--zz-lime:", "APCA", "ISA-101"):
        if required not in text:
            errors.append(f"DESIGN.md missing required contract key: {required}")
    if not (root / "llms.txt").is_file():
        errors.append("Missing llms.txt machine-readable index")
    return errors


def check_stylesheets(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    css_files = sorted(root.glob("*.css"))
    if not css_files:
        return ["No CSS stylesheets found"]

    style_css = (root / "style.css").read_text(encoding="utf-8")
    for token in REQUIRED_TOKENS:
        if token + ":" not in style_css:
            errors.append(f"style.css missing canonical token {token}")
    if "text-autospace" not in style_css:
        errors.append("style.css missing native CJK progressive enhancement (text-autospace)")
    if ":focus-visible" not in style_css:
        errors.append("style.css missing global :focus-visible accessibility outline")

    for path in css_files:
        raw = path.read_text(encoding="utf-8")
        clean = re.sub(r"/\*.*?\*/", "", raw, flags=re.DOTALL)

        for match in BOX_SHADOW_RE.finditer(clean):
            if _shadow_has_blur(match.group(1)):
                errors.append(f"{path.name}: blurred box-shadow forbidden ({match.group(0).strip()})")

        for match in TEXT_SHADOW_RE.finditer(clean):
            val = match.group(1).strip().lower()
            if val not in ("none", "inherit", "initial", "unset"):
                errors.append(f"{path.name}: decorative text-shadow forbidden ({match.group(0).strip()})")

        if FORBIDDEN_GRADIENT_RE.search(clean):
            errors.append(f"{path.name}: forbidden SaaS purple/neon gradient detected")

        for rule in RULE_RE.finditer(clean):
            selector = rule.group(1).strip()
            body = rule.group(2)
            if re.search(r"(?:^|;)\s*color\s*:\s*(?:#d6eb83|var\(--zz-lime\)|var\(--accent\))\b", body, re.I):
                has_dark_bg = bool(
                    re.search(
                        r"background(?:-color)?\s*:\s*(?:#142f2d|#0f1716|#153833|var\(--zz-pine\)|var\(--zz-obsidian\)|var\(--brand\))",
                        body,
                        re.I,
                    )
                )
                if not has_dark_bg and "header" not in selector:
                    errors.append(f"{path.name}: light-surface lime text forbidden in '{selector}'")
            if re.search(r"outline\s*:\s*(?:none|0)\b", body, re.I):
                if "focus" in selector and "box-shadow" not in body and "border-color" not in body:
                    errors.append(f"{path.name}: bare outline:none on focus selector '{selector}'")

    return errors


def run_all(root: Path = ROOT) -> list[str]:
    return check_design_md(root) + check_stylesheets(root)


def main() -> int:
    errors = run_all(ROOT)
    if errors:
        for err in errors:
            print(f"[DESIGN-GATE FAIL] {err}", file=sys.stderr)
        return 1
    print("DESIGN-GATE OK: 5-layer instrument contract verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
