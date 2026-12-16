"""assets/simge.ico dosyasını üretir (pencere, görev çubuğu ve .exe simgesi).

    py -m araclar.simge_uret
"""
from pathlib import Path

from kyk_baglan.gorunum import YESIL, simge_resmi

HEDEF = Path(__file__).resolve().parent.parent / "assets" / "simge.ico"


def main() -> None:
    HEDEF.parent.mkdir(exist_ok=True)
    boyutlar = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    simge_resmi(YESIL, boyut=256).save(HEDEF, sizes=boyutlar)
    print(f"Yazıldı: {HEDEF}")


if __name__ == "__main__":
    main()
