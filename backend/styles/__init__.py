from styles.capcut import STYLE as capcut_style
from styles.minimal import STYLE as minimal_style
from styles.hormozi import STYLE as hormozi_style
from styles.podcast import STYLE as podcast_style
from styles.cinematic_multilayer import STYLE as cinematic_multilayer_style
from styles.glass import STYLE as glass_style


STYLES = {
    "capcut": capcut_style,
    "minimal": minimal_style,
    "hormozi": hormozi_style,
    "podcast": podcast_style,
    "cinematic_multilayer": cinematic_multilayer_style,
    "glass": glass_style,
}


def get_style(name: str = "capcut") -> dict:
    return STYLES.get(name, STYLES["capcut"])


def list_styles() -> list:
    return list(STYLES.keys())
