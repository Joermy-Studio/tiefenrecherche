import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "tiefenrecherche")
TARGET = os.path.join(os.path.expanduser("~"), ".claude", "skills", "tiefenrecherche")


def is_link_to_source():
    return os.path.isdir(TARGET) and os.path.realpath(TARGET).lower() == os.path.realpath(SOURCE).lower()


def main():
    if is_link_to_source():
        print("OK: %s ist mit %s verknuepft" % (TARGET, SOURCE))
        return 0
    if "--pruefen" in sys.argv:
        print("FEHLT: keine Verknuepfung %s -> %s" % (TARGET, SOURCE))
        return 1
    if os.path.exists(TARGET):
        print("ABBRUCH: %s existiert als echter Ordner. Erst zur Seite legen, dann erneut ausfuehren." % TARGET)
        return 2
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    subprocess.run(["cmd", "/c", "mklink", "/J", TARGET, SOURCE], check=True, capture_output=True)
    print("OK: verknuepft %s -> %s" % (TARGET, SOURCE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
