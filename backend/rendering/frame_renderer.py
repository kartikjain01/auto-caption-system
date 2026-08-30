class FrameRenderer:

    def render_cinematic(
        self,
        composition,
        start,
        end,
        style
    ):

        line1 = composition.get("line1", "")
        line2 = composition.get("line2", "")
        script_word = composition.get("script_word", "")

        events = ""

        blue_text = f"{line1}\\N{line2}"

        # MAIN TEXT BIG BLUE GLOW
        events += (
            f"Dialogue: 0,{start},{end},Default,,0,0,0,,"
            "{"
            "\\an5"
            "\\pos(540,910)"
            "\\fnMontserrat ExtraBold"
            "\\fs190"
            f"\\1c{style['primary_color']}"
            f"\\3c{style['outline_color']}"
            "\\bord18"
            "\\blur28"
            "\\shad0"
            "\\alpha&H45&"
            "\\fsp-4"
            "}"
            f"{blue_text}\n"
        )

        # MAIN TEXT CLEAN FRONT LAYER
        events += (
            f"Dialogue: 1,{start},{end},Default,,0,0,0,,"
            "{"
            "\\an5"
            "\\pos(540,910)"
            "\\fnMontserrat ExtraBold"
            "\\fs190"
            f"\\1c{style['primary_color']}"
            "\\bord0"
            "\\blur0.6"
            "\\shad0"
            "\\fsp-4"
            "\\fscx94\\fscy94"
            "\\t(0,180,\\fscx100\\fscy100)"
            "}"
            f"{blue_text}\n"
        )

        # SCRIPT WORD WHITE GLOW
        events += (
            f"Dialogue: 2,{start},{end},Default,,0,0,0,,"
            "{"
            "\\an5"
            "\\pos(540,1110)"
            f"\\fn{style['script_font']}"
            "\\fs185"
            f"\\1c{style['script_color']}"
            f"\\3c{style['script_glow_color']}"
            "\\bord12"
            "\\blur18"
            "\\shad0"
            "\\alpha&H55&"
            "\\fsp-2"
            "}"
            f"{script_word}\n"
        )

        # SCRIPT WORD CLEAN FRONT LAYER
        events += (
            f"Dialogue: 3,{start},{end},Default,,0,0,0,,"
            "{"
            "\\an5"
            "\\pos(540,1110)"
            f"\\fn{style['script_font']}"
            "\\fs185"
            f"\\1c{style['script_color']}"
            "\\bord0"
            "\\blur0.6"
            "\\shad0"
            "\\fsp-2"
            "}"
            f"{script_word}\n"
        )

        return events
