# BallNet · AGIBOT A2 Table Tennis Vision

BallNet prati ping-pong lopticu kadar po kadar. Ovaj izdvojeni paket sadrži lokalni web demo, dva seta težina, kod za video i A2 kameru, logiku za procenu događaja u razmeni, alate za trening i testove iz hackathon projekta.

## Pokreni demo

Iz korena repozitorijuma, u PowerShell-u sa Python-om 3.11:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

Otvori [lokalni demo](http://127.0.0.1:8000), izaberi MP4 ili WebM koji tvoj pregledač može da pusti i klikni **Prati lopticu**. Narandžasta linija prikazuje skorašnju putanju, zeleni krug je detekcija, a žuti krug je kratka predikcija. Opcija **loptica tamnija od pozadine** pomaže kad se loptica kreće ispred jakog izvora svetla. Video se obrađuje na računaru na kom je pokrenut demo.

Za brzu probu izaberi [sintetički snimak](demo/synthetic-ball.webm) iz foldera `demo/`. Traje tri sekunde i ima kratak prekid putanje.

![Web demo sa detektovanom lopticom i iscrtanom putanjom](demo/dashboard.png)

Demo podrazumevano koristi `ballnet_robot.onnx`. Za NumPy varijantu pokreni `python server.py --ballnet models/ballnet/ballnet_robot.npz`. Za port po izboru dodaj `--port 8080`.

## Od kadra do putanje

```mermaid
flowchart LR
    A["Video kadar"] --> B["OpenCV: kandidati iz razlike kadrova"]
    B --> C["BallNet: skor za svaki isečak 32 × 32"]
    C --> D["MHT: povezivanje kandidata kroz vreme"]
    D --> E["Koordinate loptice i vrsta opažanja"]
    E --> F["Web demo: putanja preko videa"]
    E --> G["A2: kalibracija stola i procena razmene"]
```

1. [Kandidati](table_tennis/vision/candidates.py). OpenCV poredi trenutni kadar sa prethodna dva i izdvaja male oblasti koje su promenile intenzitet. Radna širina je do 960 piksela. Pri pomeranju kamere prethodni kadrovi mogu da se poravnaju pre poređenja.
2. [BallNet](table_tennis/vision/ballnet.py). Mala konvolutivna mreža prima isečke od 32 × 32 piksela. Tri kanala nose BGR boju, četvrti razliku kadrova. Model ima tri konvolutivna bloka i daje jedan skor po kandidatu. Skor govori koliko kandidat liči na lopticu.
3. [Praćenje](table_tennis/vision/mht.py). MHT razmatra više mogućih putanja i povezuje detekcije prema kretanju kroz vreme. Izlaz je `observed` kad je loptica detektovana, `predicted` kad potvrđeni trag premosti kratak prekid ili `missing` kad se trag izgubi. Koordinate se vraćaju u rezoluciji izvornog kadra.
4. [Razmena](table_tennis/vision/point_logic.py). U integraciji sa A2 operater prvo kalibriše četiri ugla i mrežu. Sistem koristi putanju da proceni odskoke i predloži ishod razmene. Potvrda u sistemu za vođenje meča upisuje poen.

## Težine i trening

| Težine | Poreklo | Formati |
| --- | --- | --- |
| `ballnet` / `net_final.pt` | Osnovni model iz hackathon repozitorijuma, treniran na označenim kandidatima sa jednog snimka telefonom | ONNX, NPZ i PyTorch checkpoint |
| `ballnet_robot` | Varijanta iz lokalno sačuvanog web demoa i njegove prateće kopije projekta | ONNX, NPZ i PyTorch checkpoint |

ONNX se izvršava preko OpenCV DNN-a, a NPZ preko NumPy-ja. PyTorch i ONNX paketi su potrebni za trening i izvoz. [Skripte i beleške za trening](training/ballnet/README.md) pokrivaju pripremu kadrova, oznake, evaluaciju i izvoz. [Arhitektura mreže](training/ballnet/net.py) i [alat za doučavanje na snimcima sa robota](training/ballnet/robot_clip.py) čuvaju postupak iz projekta. Za ponovno učenje potrebni su odgovarajući izvorni snimci.

Tim je za osnovni model prijavio 88–96% pronađene loptice u letu na vremenski odvojenim delovima jednog snimka telefonom. Mera se odnosi na taj snimak i taj model. Za ocenu rada na drugoj kameri potrebni su nezavisni označeni snimci. Pokretanje demoa na novom videu daje broj detekcija i predikcija, dok se tačnost određuje poređenjem sa ručnim oznakama.

## Video iz komandne linije

```powershell
.\.venv\Scripts\python.exe check.py "snimak.mp4"
.\.venv\Scripts\python.exe -m table_tennis.vision.run_video "snimak.mp4" --config demo.config.yaml --ballnet models/ballnet/ballnet_robot.onnx --csv putanja.csv --overlay rezultat.mp4
```

`check.py` proverava da je snimak dekodiran i da je model zabeležio bar jednu detekciju. Za testove sa simuliranom kamerom, kalibracijom, praćenjem i predlozima poena instaliraj `pytest` i pokreni `python -m pytest -q tests/table_tennis/vision`.

## Poreklo i integracija sa robotom

Web demo je preuzet iz lokalnog `ballnet_web` izdvajanja. Kod za A2 kameru, obradu snimka i razmene, osnovne težine i testovi potiču iz timskog projekta **AGIBOT A2 Hackathon**. Zadržani su originalni nazivi i struktura paketa. [Izvorni commit na GitHub-u](https://github.com/VukasinLukic/agibot-a2-Hackathon/tree/afb7a1f95ee0a468a2fff44e4519d91a6624c0ae)

Za živi režim koriste se A2 ROS 2 dovod kamere, kalibracija za konkretan položaj stola i backend meča iz matičnog projekta. Primer pokretanja, protokol komandi i postupak provere opisani su u tehničkim beleškama tima. [Vision modul](https://github.com/VukasinLukic/agibot-a2-Hackathon/blob/afb7a1f95ee0a468a2fff44e4519d91a6624c0ae/table_tennis/vision/README.md) · [A2 integracija](https://github.com/VukasinLukic/agibot-a2-Hackathon/blob/afb7a1f95ee0a468a2fff44e4519d91a6624c0ae/docs/ROBOT_VISION_KIT.md)
