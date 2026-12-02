<p align="center">
  <img src="assets/icon.png" alt="RKspeaky" width="260">
</p>

<h1 align="center">RKspeaky – lokális magyar szövegfelolvasó (TTS)</h1>

<p align="center">
  <b>English summary:</b> RKspeaky is a fully local (offline) Hungarian text-to-speech desktop app for Windows + NVIDIA GPU.<br>
  Multiple voice models (XTTS-v2, Piper, F5-TTS-Hun, VoxCPM2), voice cloning, Hungarian text normalization,<br>
  pronunciation dictionary, SRT export and loudness normalization for video production.
</p>

<p align="center">
  <img src="docs/screenshot.png" alt="RKspeaky képernyőkép" width="900">
</p>

---

Professzionális, teljesen helyi (offline) magyar TTS program, videógyártásra is: hosszú szövegek,
mondatonkénti generálás, **SRT felirat** a hang mellé, hangerő-normalizálás (−16 LUFS), WAV/MP3/FLAC export,
hangklónozás, kiejtési szótár és magyar szövegelőkészítés (számok, dátumok, mértékegységek, rövidítések).

## Gépigény

| | Minimum | Ajánlott |
|---|---|---|
| **Rendszer** | Windows 10/11 (64 bit) | Windows 11 |
| **Videókártya** | NVIDIA, 6 GB VRAM (pl. GTX 1660 / RTX 2060) – XTTS-v2 és Piper | NVIDIA RTX 3060 12 GB vagy erősebb (pl. RTX 3090 24 GB: az összes motor egyszerre betölthető) |
| **Memória (RAM)** | 16 GB | 32 GB |
| **Tárhely** | ~15 GB szabad (PyTorch + XTTS-v2) | 40 GB+ SSD (F5-TTS és VoxCPM2 is, mindegyik ~5 GB) |
| **Processzor** | 4 magos, modern CPU | 8 magos vagy több |
| **Szoftver** | Python 3.10–3.12, naprakész NVIDIA driver | Python 3.11 |
| **Internet** | Telepítéskor és az első modell-letöltéskor kell, utána a program offline fut (kivéve az Edge hangokat) | |

A program RTX 3090-en készült és ott lett tesztelve; a minimum értékek a modellek ismert igényein alapuló becslések.
Videókártya nélkül a Piper CPU-n is használható, az XTTS-v2 viszont ilyenkor nagyon lassú.
Az egyes motorok VRAM-igénye kb.: XTTS-v2 4–6 GB, F5-TTS 3–4 GB, VoxCPM2 ≈ 8 GB, Piper CPU-n fut.
A „VRAM felszabadítása” gomb kiüríti a betöltött modelleket.

## Telepítés
1. Python 3.11 (vagy 3.12) legyen telepítve, NVIDIA driver naprakész.
2. Futtasd az `install.bat`-ot (külön virtuális környezetek az `env\` mappában; a modellek a `models\` mappába töltődnek, semmi nem szóródik szét).
3. Indítás: `start.bat` (hibakereséshez `start_debug.bat`, naplók: `logs\`).

Az első generálásnál az adott modell letöltődik (XTTS ~1,9 GB).

## Motorok (Modell menü)
| Motor | Mire jó | Megjegyzés |
|---|---|---|
| **XTTS-v2** (alap) | Többhangos, hangklónozás, hivatalos magyar támogatás | A kiejtés a referencia-hangtól függ: **magyar anyanyelvi hangmintából klónozva a legjobb** |
| **Piper** (Anna, Berta, Imre) | Villámgyors, tiszta magyar | Egyszerűbb hanglejtés |
| **F5-TTS magyar** (opcionális) | Klónozás, mp3pintyo/F5-TTS-Hun | Kísérleti, hangminta kell |
| **VoxCPM2 magyar alfa** (opcionális) | 2B modell, hangtervezés + klónozás | Az alkotó szerint még nem tökéletes kiejtés |
| **Edge Noémi/Tamás** | Referencia-összehasonlítás | **ONLINE, nem lokális** |

Őszinte sorrend a magyar kiejtés minőségére (a modellek kártyái alapján, nem saját mérés): az online Edge a legkiforrottabb,
lokálisan az XTTS-v2 magyar mintával és a Piper a legstabilabb; az F5-Hun és a VoxCPM2-hun alfa/kísérleti.
Érdemes a saját fülöddel összevetni ugyanazt a szöveget a motorok között.

## Hangklónozás
„+ Hangminta hozzáadása” (vagy másolj `.wav`-ot a `voices\` mappába): 6–15 mp tiszta, zajmentes beszéd.
F5/VoxCPM esetén tegyél mellé azonos nevű `.txt` átiratot. Az install két magyar referencia hangot is generál (Anna/Imre – Piper).

## Videós munkafolyamat
- Hosszú szöveg (200 000 karakterig), mondatonként generálva, a szünetek állíthatók (mondat/bekezdés).
- Mentésnél: **48 kHz**, **−16 LUFS**, és „Felirat (.srt)” → a felirat időzítése pontosan a hanghoz igazodik.
- **Kiejtési szótár** (`pronunciation.txt`): `YouTube=júcsúb` – idegen szavak, nevek javítására.
- Sortörés = új sor/szünet; töredezett sorú szövegnél kapcsold be az „összefűzést”.

## Mappák
`voices\` hangminták · `outputs\` mentések · `models\` modellek · `logs\` naplók · `engines\` motor-kódok
