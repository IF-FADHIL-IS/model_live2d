import glob
import os

import numpy as np
from PIL import Image
from scipy import ndimage

for p in glob.glob("assets/ohto-ai/work/layers3/*.png"):
    a = np.asarray(Image.open(p))
    if a.ndim != 3 or a.shape[2] != 4:
        continue
    reg = a[470:570, 0:110, 3] > 20
    lab, n = ndimage.label(reg)
    if n > 1:
        sizes = sorted((int((lab == i).sum()) for i in range(1, n + 1)), reverse=True)
        print(os.path.basename(p), n, "comps", sizes[:8])
