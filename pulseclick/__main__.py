import sys


def main() -> None:
    if sys.platform != "win32":
        sys.exit("PulseClick only runs on Windows.")
    from pulseclick.ui import run

    run()


if __name__ == "__main__":
    main()
