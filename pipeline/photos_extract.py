"""Crop the evidence photos out of the applicant's deck (each slide is one full-page image) into gfx/photos/.
usage: photos_extract.py <deck.pptx>
The crops are not committed: the repository is public and several of them are personal documents."""
import os, sys, zipfile, io, numpy as np, cv2
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gfx', 'photos'); os.makedirs(OUT, exist_ok=True)
CROPS = {  # name: (slide media image number, x0, y0, x1, y1) in slide pixels (1920x1080)
 'podium':    (1, 92, 176, 476, 640),     # applicant speaking at a podium
 'exhibit':   (2, 96, 182, 842, 878),     # 《八尺門的辯護人》 exhibition panels
 'irb':       (3, 98, 190, 326, 508),     # IRB approval certificate
 'awards':    (3, 1006, 190, 1386, 508),  # conference awards (優等・佳作)
 'committee': (3, 98, 592, 306, 928),     # Kaohsiung City appointment
 'lecture':   (10, 90, 178, 478, 438),    # campus lecture audience
 'badge':     (10, 90, 552, 484, 942),    # conference presenter badge
 'ucsb':      (5, 96, 232, 590, 700),     # UCSB host confirmation letter
 'rutgers':   (6, 96, 232, 590, 662),     # Rutgers Law invitation letter
}
with zipfile.ZipFile(sys.argv[1]) as z:
    for name, (k, x0, y0, x1, y1) in CROPS.items():
        im = cv2.imdecode(np.frombuffer(z.read(f'ppt/media/image{k}.png'), np.uint8), cv2.IMREAD_COLOR)
        cv2.imwrite(f'{OUT}/{name}.jpg', im[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 94])
        print(name, x1 - x0, 'x', y1 - y0)
