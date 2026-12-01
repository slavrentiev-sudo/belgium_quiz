from pathlib import Path

svg_path = Path("static/fun/11_food_sweet_rivalry.svg")
svg_path.parent.mkdir(parents=True, exist_ok=True)

svg_content = """<svg xmlns="http://w3.org" viewBox="0 0 980 470" width="980" height="470" font-family="Segoe UI, Roboto, Arial, sans-serif">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0c1d38"/>
      <stop offset="100%" stop-color="#071224"/>
    </linearGradient>
    <linearGradient id="goldCrust" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <linearGradient id="liegeCrust" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#f59e0b"/>
      <stop offset="100%" stop-color="#92400e"/>
    </linearGradient>
  </defs>

  <!-- Background -->
  <rect width="980" height="470" rx="18" fill="url(#bgGrad)"/>
  <text x="490" y="44" text-anchor="middle" fill="#f8fafc" font-size="22" font-weight="800">
    Waffle Thickness Comparison: Thinnest (#1) → Thickest (#5)
  </text>
  <text x="490" y="68" text-anchor="middle" fill="#38bdf8" font-size="13" font-weight="600">
    Side cross-section scale (from 2 mm wafer to 3.8 cm Brussels waffle)
  </text>

  <!-- Scale Ruler Lines (Baseline y = 330, 10 mm = 32 px) -->
  <g stroke="#38bdf8" stroke-opacity="0.18" stroke-dasharray="4 4" stroke-width="1">
    <line x1="75" y1="330" x2="940" y2="330"/>
    <line x1="75" y1="298" x2="940" y2="298"/>
    <line x1="75" y1="266" x2="940" y2="266"/>
    <line x1="75" y1="234" x2="940" y2="234"/>
    <line x1="75" y1="202" x2="940" y2="202"/>
  </g>
  <g fill="#94a3b8" font-size="11" text-anchor="end">
    <text x="68" y="334">0 mm</text>
    <text x="68" y="302">10 mm</text>
    <text x="68" y="270">20 mm</text>
    <text x="68" y="238">30 mm</text>
    <text x="68" y="206">40 mm</text>
  </g>

  <!-- #1 Czech Spa Wafer (~2 mm -> 7 px) -->
  <g transform="translate(155, 330)">
    <rect x="-58" y="-7" width="116" height="7" rx="3" fill="#fde68a" stroke="#d97706" stroke-width="1"/>
    <line x1="-50" y1="-3.5" x2="50" y2="-3.5" stroke="#b45309" stroke-width="0.8" stroke-dasharray="3 3"/>
    <text x="0" y="-18" text-anchor="middle" fill="#38bdf8" font-size="13" font-weight="800">~2 mm</text>
    <text x="0" y="32" text-anchor="middle" fill="#f8fafc" font-size="14" font-weight="700">#1 Czech Spa Wafer</text>
    <text x="0" y="50" text-anchor="middle" fill="#cbd5e1" font-size="11.5">Paper-thin crisp disc</text>
    <text x="0" y="66" text-anchor="middle" fill="#94a3b8" font-size="11">(Lázeňská oplatka)</text>
  </g>

  <!-- #2 Dutch Stroopwafel (~6 mm -> 19 px) -->
  <g transform="translate(325, 330)">
    <rect x="-58" y="-19" width="116" height="7" rx="2" fill="#f59e0b"/>
    <rect x="-55" y="-12" width="110" height="5" fill="#78350f"/>
    <rect x="-58" y="-7" width="116" height="7" rx="2" fill="#f59e0b"/>
    <text x="0" y="-30" text-anchor="middle" fill="#38bdf8" font-size="13" font-weight="800">~6 mm</text>
    <text x="0" y="32" text-anchor="middle" fill="#f8fafc" font-size="14" font-weight="700">#2 Dutch Stroopwafel</text>
    <text x="0" y="50" text-anchor="middle" fill="#cbd5e1" font-size="11.5">2 thin layers + caramel</text>
    <text x="0" y="66" text-anchor="middle" fill="#94a3b8" font-size="11">Chewy syrup center</text>
  </g>

  <!-- #3 American Waffle (~18 mm -> 58 px) -->
  <g transform="translate(495, 330)">
    <rect x="-58" y="-58" width="116" height="58" rx="8" fill="url(#goldCrust)" stroke="#b45309" stroke-width="1.5"/>
    <!-- Shallow pockets -->
    <g fill="#92400e" opacity="0.55">
      <rect x="-46" y="-50" width="16" height="10" rx="2"/>
      <rect x="-22" y="-50" width="16" height="10" rx="2"/>
      <rect x="2" y="-50" width="16" height="10" rx="2"/>
      <rect x="26" y="-50" width="16" height="10" rx="2"/>
      <rect x="-46" y="-32" width="16" height="10" rx="2"/>
      <rect x="-22" y="-32" width="16" height="10" rx="2"/>
      <rect x="2" y="-32" width="16" height="10" rx="2"/>
      <rect x="26" y="-32" width="16" height="10" rx="2"/>
    </g>
    <text x="0" y="-70" text-anchor="middle" fill="#38bdf8" font-size="13" font-weight="800">~1.8 cm</text>
    <text x="0" y="32" text-anchor="middle" fill="#f8fafc" font-size="14" font-weight="700">#3 American Waffle</text>
    <text x="0" y="50" text-anchor="middle" fill="#cbd5e1" font-size="11.5">Baking-powder batter</text>
    <text x="0" y="66" text-anchor="middle" fill="#94a3b8" font-size="11">Shallow grid pockets</text>
  </g>

  <!-- #4 Liège Waffle (~28 mm -> 90 px) -->
  <g transform="translate(665, 330)">
    <rect x="-56" y="-90" width="112" height="90" rx="22" fill="url(#liegeCrust)" stroke="#78350f" stroke-width="1.5"/>
    <!-- Caramelized pockets + Pearl Sugar -->
    <g fill="#451a03" opacity="0.55">
      <rect x="-40" y="-74" width="18" height="16" rx="4"/>
      <rect x="-10" y="-74" width="18" height="16" rx="4"/>
      <rect x="20" y="-74" width="18" height="16" rx="4"/>
      <rect x="-40" y="-48" width="18" height="16" rx="4"/>
      <rect x="-10" y="-48" width="18" height="16" rx="4"/>
      <rect x="20" y="-48" width="18" height="16" rx="4"/>
    </g>
    <!-- Pearl sugar crystals -->
    <g fill="#ffffff" opacity="0.9">
      <circle cx="-32" cy="-82" r="3.5"/>
      <circle cx="14" cy="-84" r="4"/>
      <circle cx="38" cy="-60" r="3.5"/>
      <circle cx="-22" cy="-22" r="4"/>
      <circle cx="24" cy="-18" r="3.5"/>
    </g>
    <text x="0" y="-102" text-anchor="middle" fill="#38bdf8" font-size="13" font-weight="800">~2.8 cm</text>
    <text x="0" y="32" text-anchor="middle" fill="#f8fafc" font-size="14" font-weight="700">#4 Liège Waffle 🇧🇪</text>
    <text x="0" y="50" text-anchor="middle" fill="#cbd5e1" font-size="11.5">Dense brioche dough</text>
    <text x="0" y="66" text-anchor="middle" fill="#fdda24" font-size="11">Crunchy pearl sugar</text>
  </g>

  <!-- #5 Brussels Waffle (~38 mm -> 122 px) -->
  <g transform="translate(835, 330)">
    <rect x="-60" y="-122" width="120" height="122" rx="6" fill="url(#goldCrust)" stroke="#b45309" stroke-width="1.5"/>
    <!-- Deep square pockets -->
    <g fill="#78350f" opacity="0.65">
      <rect x="-48" y="-110" width="22" height="24" rx="2"/>
      <rect x="-11" y="-110" width="22" height="24" rx="2"/>
      <rect x="26" y="-110" width="22" height="24" rx="2"/>
      <rect x="-48" y="-74" width="22" height="24" rx="2"/>
      <rect x="-11" y="-74" width="22" height="24" rx="2"/>
      <rect x="26" y="-74" width="22" height="24" rx="2"/>
      <rect x="-48" y="-38" width="22" height="24" rx="2"/>
      <rect x="-11" y="-38" width="22" height="24" rx="2"/>
      <rect x="26" y="-38" width="22" height="24" rx="2"/>
    </g>
    <text x="0" y="-134" text-anchor="middle" fill="#38bdf8" font-size="13" font-weight="800">~3.8 cm</text>
    <text x="0" y="32" text-anchor="middle" fill="#f8fafc" font-size="14" font-weight="700">#5 Brussels Waffle 🇧🇪</text>
    <text x="0" y="50" text-anchor="middle" fill="#cbd5e1" font-size="11.5">Light, airy & rectangular</text>
    <text x="0" y="66" text-anchor="middle" fill="#fdda24" font-size="11">Deepest square pockets</text>
  </g>
</svg>
"""

svg_path.write_text(svg_content, encoding="utf-8")

yaml_path = Path("data/11_food_sweet_rivalry.yaml")
if yaml_path.exists():
    txt = yaml_path.read_text(encoding="utf-8")
    txt = txt.replace("/static/fun/11_food_sweet_rivalry.jpg", "/static/fun/11_food_sweet_rivalry.svg")
    txt = txt.replace("See a caramelized Liège waffle", "🧇 Compare all 5 waffle thicknesses")
    yaml_path.write_text(txt, encoding="utf-8")

print("OK: created", svg_path, "and updated", yaml_path)
