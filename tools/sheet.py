import sys,glob
from PIL import Image
files=sorted(glob.glob(sys.argv[1]))[int(sys.argv[3]):int(sys.argv[4])]
cols=2
ims=[Image.open(f).convert('RGB') for f in files]
w,h=ims[0].size; w2,h2=w//2,h//2
rows=(len(ims)+cols-1)//cols
S=Image.new('RGB',(w2*cols,h2*rows))
for i,im in enumerate(ims): S.paste(im.resize((w2,h2)),((i%cols)*w2,(i//cols)*h2))
S.save(sys.argv[2]); print(files)
