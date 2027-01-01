from pathlib import Path
import stat
import sys


SVG_DEFS = """<defs>
  <linearGradient id="snake-gradient" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="#ff5a00" />
    <stop offset="55%" stop-color="#ff8a00" />
    <stop offset="100%" stop-color="#ffc04d" />
  </linearGradient>
  <filter id="snake-glow" x="-80%" y="-80%" width="260%" height="260%">
    <feGaussianBlur stdDeviation="1.5" result="blur" />
    <feMerge>
      <feMergeNode in="blur" />
      <feMergeNode in="SourceGraphic" />
    </feMerge>
  </filter>
  <filter id="snake-head-glow" x="-100%" y="-100%" width="300%" height="300%">
    <feGaussianBlur stdDeviation="2" result="blur" />
    <feMerge>
      <feMergeNode in="blur" />
      <feMergeNode in="SourceGraphic" />
    </feMerge>
  </filter>
</defs>"""

SVG_STYLE = """
.s{fill:url(#snake-gradient);filter:url(#snake-glow)}
.s.s0{fill:#ffd166;filter:url(#snake-head-glow)}
"""


def style_svg(path: Path) -> None:
    svg = path.read_text(encoding="utf-8")
    if "</style>" not in svg or "</svg>" not in svg or 'class="s s0"' not in svg:
        raise ValueError(f"{path} does not match the expected Platane/snk SVG structure")

    svg = svg.replace("</style>", f"{SVG_STYLE}</style>", 1)
    svg = svg.replace("</svg>", f"{SVG_DEFS}</svg>", 1)
    path.chmod(path.stat().st_mode | stat.S_IWUSR)
    path.write_text(svg, encoding="utf-8")


if len(sys.argv) < 2:
    raise SystemExit("Pass one or more generated SVG paths.")

for svg_path in sys.argv[1:]:
    style_svg(Path(svg_path))
