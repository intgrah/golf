class Bold:
    ON = "\x1b[1m"
    RESET = "\x1b[22m"


class Italic:
    ON = "\x1b[3m"
    RESET = "\x1b[23m"


class Underline:
    ON = "\x1b[4m"
    RESET = "\x1b[24m"


class Strike:
    ON = "\x1b[9m"
    RESET = "\x1b[29m"


class Dim:
    ON = "\x1b[2m"
    RESET = "\x1b[22m"


class Reverse:
    ON = "\x1b[7m"
    RESET = "\x1b[27m"


class Hide:
    ON = "\x1b[8m"
    RESET = "\x1b[28m"


class Fg:
    WHITE = "\x1b[38;5;15m"
    LIGHT_GREY = "\x1b[38;5;248m"
    DARK_GREY = "\x1b[38;5;236m"
    DARK_RED = "\x1b[38;5;196m"
    RED = "\x1b[38;5;203m"
    LIGHT_RED = "\x1b[38;5;160m"
    DARK_ORANGE = "\x1b[38;5;208m"
    ORANGE = "\x1b[38;5;214m"
    LIGHT_ORANGE = "\x1b[38;5;215m"
    YELLOW_ORANGE = "\x1b[38;5;220m"
    YELLOW = "\x1b[38;5;226m"
    YELLOW_GREEN = "\x1b[38;5;154m"
    LIGHT_GREEN = "\x1b[38;5;120m"
    GREEN = "\x1b[38;5;46m"
    BLUE = "\x1b[38;5;12m"
    CYAN = "\x1b[38;5;6m"
    MAGENTA = "\x1b[38;5;207m"
    TEAL = "\x1b[38;5;49m"
    VIOLET = "\x1b[38;5;92m"

    RESET = "\x1b[39m"


class Bg:
    WHITE = "\x1b[48;5;15m"
    LIGHT_GREY = "\x1b[48;5;248m"
    DARK_GREY = "\x1b[48;5;236m"
    DARK_RED = "\x1b[48;5;196m"
    RED = "\x1b[48;5;203m"
    LIGHT_RED = "\x1b[48;5;160m"
    DARK_ORANGE = "\x1b[48;5;208m"
    ORANGE = "\x1b[48;5;214m"
    LIGHT_ORANGE = "\x1b[48;5;215m"
    YELLOW_ORANGE = "\x1b[48;5;220m"
    YELLOW = "\x1b[48;5;226m"
    YELLOW_GREEN = "\x1b[48;5;154m"
    LIGHT_GREEN = "\x1b[48;5;120m"
    GREEN = "\x1b[48;5;46m"
    BLUE = "\x1b[48;5;12m"
    CYAN = "\x1b[48;5;6m"
    MAGENTA = "\x1b[48;5;207m"
    TEAL = "\x1b[48;5;49m"
    VIOLET = "\x1b[48;5;92m"

    RESET = "\x1b[49m"


def main():
    print(f"{Bold.ON}Bold{Bold.RESET}")
    print(f"{Italic.ON}Italic{Italic.RESET}")
    print(f"{Underline.ON}Underline{Underline.RESET}")
    print(f"{Strike.ON}Strike{Strike.RESET}")
    print(f"{Dim.ON}Dim{Dim.RESET}")
    print(f"{Reverse.ON}Reverse{Reverse.RESET}")
    print(f"{Hide.ON}Hide{Hide.RESET}")

    colours = [
        Fg.WHITE,
        Fg.LIGHT_GREY,
        Fg.DARK_GREY,
        Fg.DARK_RED,
        Fg.RED,
        Fg.LIGHT_RED,
        Fg.DARK_ORANGE,
        Fg.ORANGE,
        Fg.LIGHT_ORANGE,
        Fg.YELLOW_ORANGE,
        Fg.YELLOW,
        Fg.YELLOW_GREEN,
        Fg.LIGHT_GREEN,
        Fg.GREEN,
        Fg.BLUE,
        Fg.CYAN,
        Fg.MAGENTA,
        Fg.TEAL,
        Fg.VIOLET,
    ]

    text = "[]"

    for colour in colours:
        print(f"{colour}{text}{Fg.RESET}", end=" ")
    print()

    colours = [
        Bg.WHITE,
        Bg.LIGHT_GREY,
        Bg.DARK_GREY,
        Bg.DARK_RED,
        Bg.RED,
        Bg.LIGHT_RED,
        Bg.DARK_ORANGE,
        Bg.ORANGE,
        Bg.LIGHT_ORANGE,
        Bg.YELLOW_ORANGE,
        Bg.YELLOW,
        Bg.YELLOW_GREEN,
        Bg.LIGHT_GREEN,
        Bg.GREEN,
        Bg.BLUE,
        Bg.CYAN,
        Bg.MAGENTA,
        Bg.TEAL,
        Bg.VIOLET,
    ]

    text = "  "

    for colour in colours:
        print(f"{colour}{text}{Bg.RESET}", end=" ")
    print()


if __name__ == "__main__":
    main()
