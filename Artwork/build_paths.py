from pathlib import Path
import json

artwork = Path(__file__).resolve().parent
config = json.loads((artwork / "art-build.json").read_text(encoding="utf-8"))

render_helper = (artwork / config["renderHelper"]).resolve()
prototype = (artwork / config["prototype"]).resolve()
