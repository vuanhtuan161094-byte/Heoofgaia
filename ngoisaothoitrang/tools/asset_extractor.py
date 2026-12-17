"""Explicit matte application; no pretend semantic segmentation."""
from PIL import Image,ImageChops
def apply_matte(image,matte):
    if matte.mode!='L' or matte.size!=image.size: raise ValueError('matte geometry/mode')
    result=image.convert('RGBA')
    result.putalpha(ImageChops.multiply(result.getchannel('A'),matte))
    return result
def extract_region(image,box,matte):
    # Box uses source coordinates, no automatic centering.
    if len(box)!=4 or not(0<=box[0]<box[2]<=image.width and 0<=box[1]<box[3]<=image.height): raise ValueError('invalid source box')
    return apply_matte(image.crop(box),matte)
