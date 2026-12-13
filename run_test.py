import json
import sys

from PIL import Image

from app.inference import Globino

out, result = Globino().predict(Image.open(sys.argv[1]))
out.save("result.png")
print(json.dumps(result, indent=2))
