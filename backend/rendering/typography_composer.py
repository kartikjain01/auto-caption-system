class TypographyComposer:

    def compose(
        self,
        caption: dict
    ) -> dict:

        words = caption.get(
            "words",
            []
        )

        cleaned = [

            w.get(
                "word",
                ""
            ).strip()

            for w in words

            if w.get(
                "word",
                ""
            ).strip()
        ]

        if not cleaned:

            return {

                "top_text": "",

                "focus_word": "",

                "bottom_text": ""
            }

        if len(cleaned) == 1:

            return {

                "top_text": "",

                "focus_word":
                    cleaned[0],

                "bottom_text": ""
            }

        if len(cleaned) == 2:

            return {

                "top_text":
                    cleaned[0],

                "focus_word":
                    cleaned[1],

                "bottom_text": ""
            }

        focus_index = (
            len(cleaned) // 2
        )

        return {

            "top_text":
                " ".join(
                    cleaned[
                        :focus_index
                    ]
                ),

            "focus_word":
                cleaned[
                    focus_index
                ],

            "bottom_text":
                " ".join(
                    cleaned[
                        focus_index + 1:
                    ]
                )
        }
