#!/usr/bin/env python3
"""Generate assets/card-<slug>.svg for the "What I've Built" section.

Static cards in the same style as assets/system-card.svg. No external service,
no GitHub About text needed. Edit PROJECTS, run the script, commit the SVGs.

Standard library only.
"""
import os
import textwrap
from xml.sax.saxutils import escape

OUT_DIR = os.environ.get("OUT_DIR", "assets")

PROJECTS = [
    {
        "slug": "sentinel",
        "name": "Sentinel",
        "chip": "SOLO PROJECT",
        "desc": "Distributed Linux monitoring and security platform with anomaly detection.",
        "tech": "Python · Flask · SQLite · Docker",
    },
    {
        "slug": "defender",
        "name": "DEFENDER",
        "chip": "SIH 2026",
        "desc": "LSTM-based network attack forecasting mapped to MITRE ATT&CK stages. NTRO PS SIH26153.",
        "tech": "PyTorch · LSTM · MITRE ATT&CK",
    },
    {
        "slug": "amacos",
        "name": "AMACOS",
        "chip": "AGENTATHON 2025",
        "desc": "Multi-agent campus operating system proof of concept, built in 36 hours.",
        "tech": "Agentic AI · Multi-agent · System design",
    },
    {
        "slug": "ultron",
        "name": "ULTRON AI",
        "chip": "IN DEVELOPMENT",
        "desc": "Voice assistant that turns spoken requests into real tool actions.",
        "tech": "Python · FastAPI · Gemini · ElevenLabs",
    },
]

FONT = ("ui-monospace,'SF Mono','Cascadia Code',Consolas,"
        "'DejaVu Sans Mono','Liberation Mono',monospace")
W, H, PAD = 432, 136, 22
WRAP = 48  # characters per line; 12px monospace is at most 7.2px wide -> 346px of 388px


def card(p):
    lines = textwrap.wrap(p["desc"], WRAP)
    if len(lines) > 2:
        raise SystemExit(f'{p["name"]}: description wraps to {len(lines)} lines (max 2); shorten it')
    chip = escape(p["chip"])
    chip_w = int(len(chip) * 6.8 + 20)  # 10px text + letter-spacing, generous
    o = [
        f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" '
        f'font-family="{FONT}" role="img" aria-label="{escape(p["name"])}: {escape(p["desc"])}">',
        '<defs><linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#A6D6C8"/><stop offset="100%" stop-color="#303947"/>'
        '</linearGradient></defs>',
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="#171A20" stroke="url(#edge)" stroke-width="1.4"/>',
        f'<text x="{PAD}" y="38" fill="#A6D6C8" font-size="17" font-weight="700">{escape(p["name"])}</text>',
        f'<rect x="{W-PAD-chip_w}" y="22" width="{chip_w}" height="22" rx="11" fill="none" stroke="#303947"/>',
        f'<text x="{W-PAD-chip_w/2}" y="37" fill="#8B93A7" font-size="10" letter-spacing="1" '
        f'text-anchor="middle">{chip}</text>',
    ]
    for i, line in enumerate(lines):
        o.append(f'<text x="{PAD}" y="{66 + i*18}" fill="#D9DEDA" font-size="12">{escape(line)}</text>')
    o.append(f'<line x1="{PAD}" y1="104" x2="{W-PAD}" y2="104" stroke="#303947"/>')
    o.append(f'<text x="{PAD}" y="124" fill="#8B93A7" font-size="11">{escape(p["tech"])}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for p in PROJECTS:
        path = os.path.join(OUT_DIR, f"card-{p['slug']}.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(card(p))
        print("wrote", path)


if __name__ == "__main__":
    main()
