"""Concatenate rendered chunks (stream copy) and mux the final mix -> deliverables.
usage: finalize.py <og|eye> <mix.wav>"""
import os, sys, json, subprocess
SCR = os.environ['SCR']; W = f'{SCR}/work'; R = f'{W}/render'
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = f'{REPO}/deliverables'; os.makedirs(D, exist_ok=True)
which, mix = sys.argv[1], sys.argv[2]
name = {'og': 'Video_Master_OG.mp4', 'eye': 'Video_Master_EyeToLens.mp4'}[which]
import glob
chunks = sorted(glob.glob(f'{R}/{which}_*.mp4'))          # og_a, og_b, og_c1, og_c2 ... in timeline order
print('chunks:', [os.path.basename(c) for c in chunks])
lst = f'{R}/{which}_list.txt'
open(lst, 'w').write(''.join(f"file '{c}'\n" for c in chunks))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', mix,
                '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000',
                '-metadata:s:a:0', 'language=chi', '-metadata', 'title=讓腦科學走進法庭：跨國見學神經法學的理論與實務',
                '-movflags', '+faststart', '-shortest', f'{D}/{name}'], check=True)
print('wrote', f'{D}/{name}', round(os.path.getsize(f'{D}/{name}') / 1e6, 1), 'MB')
